# FastAPI backend entry point for AI Class Whisperer

from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import shutil
import os
import glob
import json
from .database import SessionLocal, Base, engine, Note
from .schemas import NoteCreate, NoteOut, NoteOutWithOCR
from .ocr import extract_text_with_meta
from fastapi.responses import Response
import tempfile

# Load environment variables from a local .env file if present to avoid
# repeatedly exporting keys manually. See .env.example in repo root.
try:
    from dotenv import load_dotenv
    # load .env silently if exists
    load_dotenv()
except Exception:
    pass

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = FastAPI(title="AI Class Whisperer")

# Allow CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create tables if not exist
Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def root():
    return {"message": "AI Class Whisperer backend is running."}


@app.get("/status")
def status():
    """Return availability of key services (google vision, openai, local OCR).

    Useful for the frontend to decide whether to call cloud APIs or fallback
    to local options.
    """
    status = {}
    # Google Vision client availability
    try:
        from google.cloud import vision  # type: ignore
        status['google_vision'] = True
    except Exception:
        status['google_vision'] = False

    # OpenAI availability (checks for package and API key)
    try:
        import openai  # type: ignore
        openai_key = os.environ.get('OPENAI_API_KEY')
        status['openai_package'] = True
        status['openai_key_set'] = bool(openai_key)
    except Exception:
        status['openai_package'] = False
        status['openai_key_set'] = False

    # Tesseract and EasyOCR
    try:
        import pytesseract  # type: ignore
        status['tesseract'] = True
    except Exception:
        status['tesseract'] = False
    try:
        import easyocr  # type: ignore
        status['easyocr'] = True
    except Exception:
        status['easyocr'] = False

    # Remote refiner endpoint envs
    status['remote_refiner_url'] = bool(os.environ.get('REMOTE_REFINER_URL'))
    status['remote_refiner_key'] = bool(os.environ.get('REMOTE_REFINER_KEY'))

    return status


@app.post('/process_goal')
def process_goal(db: Session = Depends(get_db)):
    """Process all PDFs in the `goal/` folder: run OCR + optional refiner
    and save per-file results to `data/goal_results.json`.

    This is a convenience admin endpoint for one-off runs.
    """
    GOAL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), '..', 'goal')
    GOAL_DIR = os.path.abspath(GOAL_DIR)
    pattern = os.path.join(GOAL_DIR, '*.pdf')
    files = glob.glob(pattern)
    results = []
    os.makedirs(os.path.join(os.path.dirname(__file__), '..', 'data'), exist_ok=True)
    out_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'goal_results.json')

    for f in files:
        try:
            text, method, details = extract_text_with_meta(f, prefer_vision=True)
        except Exception as e:
            text = ''
            method = 'error'
            details = {'error': str(e)}

        entry = {
            'file': os.path.basename(f),
            'method': method,
            'details': details,
            'refined_text': text,
        }
        results.append(entry)

    try:
        with open(out_path, 'w', encoding='utf-8') as fh:
            json.dump(results, fh, ensure_ascii=False, indent=2)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Failed to write results: {e}')

    return {'processed': len(results), 'out_path': out_path, 'results_preview': results[:5]}


@app.post("/ocr/preview")
async def ocr_preview(file: UploadFile = File(...)):
    """Dev endpoint: upload an image or a PDF and get back the preprocessed first-page image.

    This helps visually inspect deskew/denoise/CLAHE effects when debugging OCR quality.
    """
    tmpdir = tempfile.mkdtemp(prefix="ocr_preview_")
    try:
        input_path = os.path.join(tmpdir, file.filename)
        with open(input_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        # If PDF, render first page to image
        proc_img = None
        try:
            if input_path.lower().endswith('.pdf'):
                from .ocr import _pdf_to_images_pymupdf, _preprocess_image
                imgs = _pdf_to_images_pymupdf(input_path, dpi=300)
                if imgs:
                    proc_img = _preprocess_image(imgs[0])
            else:
                from .ocr import _preprocess_image
                proc_img = _preprocess_image(input_path)
        except Exception as e:
            # preprocessing/render failed; return original file bytes as fallback
            try:
                with open(input_path, 'rb') as f:
                    data = f.read()
                return Response(content=data, media_type="application/octet-stream")
            except Exception:
                raise HTTPException(status_code=500, detail=str(e))

        if not proc_img or not os.path.exists(proc_img):
            # fallback: return original image bytes
            with open(input_path, 'rb') as f:
                data = f.read()
            return Response(content=data, media_type="application/octet-stream")

        # return processed image bytes (PNG)
        with open(proc_img, 'rb') as f:
            data = f.read()
        return Response(content=data, media_type="image/png")
    finally:
        # remove temp dir and contents
        try:
            shutil.rmtree(tmpdir)
        except Exception:
            pass

@app.post("/upload", response_model=NoteOutWithOCR)
async def upload_note(
    file: UploadFile = File(...),
    title: str = Form(...),
    subject: str = Form(None),
    uploader: str = Form(None),
    is_handwritten: bool = Form(False, description="Mark this upload as handwritten to enable LLM-based refinement."),
    db: Session = Depends(get_db),
    force_vision: bool = Query(False, description="Force Google Vision async PDF processing when available (set GOOGLE_CLOUD_BUCKET)."),
):
    try:
        # Save file
        file_location = os.path.join(UPLOAD_DIR, file.filename)
        with open(file_location, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Create DB entry immediately and process OCR in background so the request
        # returns quickly instead of blocking for long OCR/LLM calls.
        note = Note(
            title=title,
            subject=subject,
            uploader=uploader,
            filename=file.filename,
            text=None,
            refined_text=None,
            is_handwritten=bool(is_handwritten),
        )
        db.add(note)
        db.commit()
        db.refresh(note)

        # schedule background processing
        def _process_and_update(note_id: int, path: str, enable_refiner: bool, prefer_vision_flag: bool):
            db2 = SessionLocal()
            try:
                try:
                    res = extract_text_with_meta(path, prefer_vision=prefer_vision_flag, enable_refiner=enable_refiner)
                    if isinstance(res, (tuple, list)) and len(res) == 3:
                        text_out, ocr_method, ocr_details = res
                    else:
                        text_out = res
                        ocr_method = 'unknown'
                        ocr_details = {}
                    raw_text = ocr_details.get('raw_text') if isinstance(ocr_details, dict) else None
                    refined_text = None
                    if isinstance(ocr_details, dict) and ocr_details.get('refiner'):
                        refined_text = text_out
                    if raw_text is None and refined_text is None:
                        raw_text = text_out

                    n = db2.query(Note).filter(Note.id == note_id).first()
                    if n:
                        n.text = raw_text
                        n.refined_text = refined_text
                        db2.add(n)
                        db2.commit()
                except Exception as e:
                    print('Background OCR processing failed for', path, e)
            finally:
                db2.close()

        # Use FastAPI BackgroundTasks to run the processing without blocking
        # Note: fastapi.BackgroundTasks will be provided by the framework when
        # this function is called via the API. To keep the signature stable we
        # add a dummy here; the actual BackgroundTasks param is optional.
        try:
            # If BackgroundTasks object provided by FastAPI, it will be in scope
            background_tasks.add_task(_process_and_update, note.id, file_location, bool(is_handwritten), force_vision)
        except Exception:
            # If not available (e.g., called programmatically), run in a thread
            import threading
            t = threading.Thread(target=_process_and_update, args=(note.id, file_location, bool(is_handwritten), force_vision))
            t.daemon = True
            t.start()

        note_out = NoteOut.from_orm(note).dict()
        note_out["ocr_method"] = "processing"
        note_out["ocr_details"] = {"status": "processing"}
        return note_out
    except Exception as exc:
        import traceback
        tb = traceback.format_exc()
        # Log the traceback to the server stdout for debugging
        print("Upload handler exception:\n", tb)
        # Return an HTTPException with message for easier debugging in dev
        raise HTTPException(status_code=500, detail=str(exc))


@app.post('/api/upload', response_model=NoteOutWithOCR)
async def api_upload(file: UploadFile = File(...),
                     title: str = Form(...),
                     subject: str = Form(None),
                     uploader: str = Form(None),
                     is_handwritten: bool = Form(False),
                     db: Session = Depends(get_db),
                     force_vision: bool = Query(False)):
    """Compatibility endpoint for the frontend which posts to /api/upload."""
    # Reuse the same logic as upload_note
    return await upload_note(file=file, title=title, subject=subject, uploader=uploader,
                             is_handwritten=is_handwritten, db=db, force_vision=force_vision)

@app.get("/notes", response_model=list[NoteOut])
def list_notes(db: Session = Depends(get_db)):
    return db.query(Note).order_by(Note.created_at.desc()).all()


@app.get('/api/notes', response_model=list[NoteOut])
def api_list_notes(db: Session = Depends(get_db)):
    return list_notes(db=db)


@app.get('/api/summarize/{note_id}')
def api_summarize(note_id: int, db: Session = Depends(get_db)):
    """Generate an exam-ready summary for a stored note.

    Attempt remote refiner (REMOTE_REFINER_URL), then OpenAI, then local generator.
    """
    # load note
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail='Note not found')

    text = (note.refined_text or note.text or '')
    if not text:
        raise HTTPException(status_code=400, detail='No text available to summarize')

    # prefer remote refiner
    remote_url = os.environ.get('REMOTE_REFINER_URL')
    remote_key = os.environ.get('REMOTE_REFINER_KEY')
    model = os.environ.get('OPENAI_MODEL', 'gpt-3.5-turbo')

    system = 'You are an assistant that produces concise, exam-ready summaries. Produce bullet points and key facts.'
    user_prompt = f"Summarize the following note for exam revision, focusing on key concepts and short bullet points:\n\n{text}"

    # 1) remote HTTP refiner
    if remote_url and remote_key:
        try:
            import requests
            headers = {'Authorization': f'Bearer {remote_key}', 'Content-Type': 'application/json'}
            payload = {'model': os.environ.get('REMOTE_REFINER_MODEL', model), 'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user_prompt}], 'max_tokens': 800}
            r = requests.post(remote_url, headers=headers, json=payload, timeout=120)
            r.raise_for_status()
            j = r.json()
            # parse response similarly to other handlers
            content = None
            if isinstance(j, dict) and 'choices' in j and len(j['choices']) > 0:
                c0 = j['choices'][0]
                msg = c0.get('message') or {}
                content = (msg.get('content') if isinstance(msg, dict) else None) or c0.get('text')
            if content:
                return {'summary': content}
        except Exception as e:
            print('Remote refiner error:', e)

    # 2) OpenAI client (new or fallback HTTP)
    try:
        try:
            from importlib.metadata import version as _version
        except Exception:
            from importlib_metadata import version as _version
        pkg_ver = _version('openai')
        major = int(pkg_ver.split('.')[0])
    except Exception:
        major = None

    try:
        import openai
        api_key = os.environ.get('OPENAI_API_KEY')
        if not api_key:
            raise RuntimeError('OPENAI_API_KEY not set')

        if major is None or major >= 1:
            # new client
            from openai import OpenAI
            client = OpenAI()
            resp = client.chat.completions.create(model=model, messages=[{'role': 'system', 'content': system}, {'role': 'user', 'content': user_prompt}], max_tokens=800)
            out = resp.choices[0].message.content
            return {'summary': out}
        else:
            openai.api_key = api_key
            resp = openai.ChatCompletion.create(model=model, messages=[{'role': 'system', 'content': system}, {'role': 'user', 'content': user_prompt}], max_tokens=800)
            out = resp.choices[0].message.content
            return {'summary': out}
    except Exception as e:
        print('OpenAI summarize error:', e)

    # 3) Local generator fallback
    try:
        from modules.tutor_agent import get_generator
        gen = get_generator()
        if gen:
            prompt = f"Summarize the following for exam revision:\n\n{text}"
            out = gen(prompt, max_length=256, do_sample=False)
            ans = out[0].get('generated_text') if isinstance(out, list) and out else str(out)
            return {'summary': ans}
    except Exception as e:
        print('Local generator error:', e)

    # final fallback: simple extractive summary (first 10 lines)
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    summary = '\n'.join(lines[:10])
    return {'summary': summary}


@app.post('/api/tutor')
def api_tutor(payload: dict, db: Session = Depends(get_db)):
    question = payload.get('question') if isinstance(payload, dict) else None
    if not question:
        raise HTTPException(status_code=400, detail='Missing question')
    try:
        from modules.tutor_agent import ask
        res = ask(question)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
