import os
import json
import tempfile
from PIL import Image, ImageEnhance, ImageFilter
import pytesseract
try:
    import cv2
    import numpy as np
    _cv2_available = True
except Exception:
    cv2 = None
    np = None
    _cv2_available = False
try:
    import easyocr
    _easyocr_available = True
except Exception:
    easyocr = None
    _easyocr_available = False

try:
    import openai
    _openai_available = True
except Exception:
    openai = None
    _openai_available = False

try:
    from google.cloud import vision
    from google.cloud import vision_v1
    from google.cloud import storage
except Exception:
    # Libraries may not be installed in minimal environments; we'll handle None checks at runtime
    vision = None
    vision_v1 = None
    storage = None


def _pdf_to_images_pymupdf(pdf_path: str, dpi: int = 300):
    """Render PDF pages to PNG image files using PyMuPDF and return list of file paths."""
    try:
        import fitz  # PyMuPDF
    except Exception as e:
        raise RuntimeError("PyMuPDF (fitz) is required to render PDF pages. Install with `pip install pymupdf`.") from e

    tmpdir = tempfile.mkdtemp(prefix="ocr_pdf_")
    doc = fitz.open(pdf_path)
    out_paths = []
    zoom = dpi / 72.0
    mat = fitz.Matrix(zoom, zoom)
    for i, page in enumerate(doc):
        pix = page.get_pixmap(matrix=mat, alpha=False)
        img_bytes = pix.tobytes("png")
        out_path = os.path.join(tmpdir, f"page_{i+1}.png")
        with open(out_path, "wb") as f:
            f.write(img_bytes)
        out_paths.append(out_path)
    return out_paths


def _preprocess_image(path: str) -> str | None:
    """Preprocess an image to improve OCR accuracy.

    Returns path to a new temporary image file, or None if preprocessing isn't possible.
    Uses OpenCV when available for denoising, CLAHE contrast, optional deskew and resizing.
    Falls back to a mild Pillow-based enhancement otherwise.
    """
    try:
        # create a temp file to hold processed image
        tmpf = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
        tmp_path = tmpf.name
        tmpf.close()

        if _cv2_available:
            img = cv2.imread(path)
            if img is None:
                return None
            h, w = img.shape[:2]
            # upscale small images to improve OCR (rough heuristic)
            max_dim = max(w, h)
            if max_dim < 1200:
                scale = 1200.0 / max_dim
                img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
                h, w = img.shape[:2]

            # convert to gray and denoise
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            gray = cv2.bilateralFilter(gray, 9, 75, 75)

            # Contrast Limited Adaptive Histogram Equalization (CLAHE)
            try:
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                gray = clahe.apply(gray)
            except Exception:
                pass

            # attempt lightweight deskew using minAreaRect on non-white pixels
            try:
                coords = np.column_stack(np.where(gray < 250))
                if coords.shape[0] > 0:
                    rect = cv2.minAreaRect(coords)
                    angle = rect[-1]
                    if angle < -45:
                        angle = -(90 + angle)
                    else:
                        angle = -angle
                    if abs(angle) > 0.1:
                        M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
                        gray = cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            except Exception:
                pass

            # final mild morphological opening to reduce small speckle
            try:
                kernel = np.ones((1, 1), np.uint8)
                gray = cv2.morphologyEx(gray, cv2.MORPH_OPEN, kernel)
            except Exception:
                pass

            # save processed grayscale image
            cv2.imwrite(tmp_path, gray)
            return tmp_path

        # Pillow fallback: mild contrast & sharpen
        im = Image.open(path)
        im = im.convert("L")
        try:
            enhancer = ImageEnhance.Contrast(im)
            im = enhancer.enhance(1.3)
        except Exception:
            pass
        try:
            enhancer = ImageEnhance.Sharpness(im)
            im = enhancer.enhance(1.2)
        except Exception:
            pass
        im = im.filter(ImageFilter.MedianFilter(size=3))
        im.save(tmp_path)
        return tmp_path
    except Exception:
        return None


def ocr_with_google_vision(path: str):
    """Run Google Vision document_text_detection on an image or PDF.

    If `path` is a PDF, render pages to images and call Vision per page.
    Returns combined text on success, or None on failure.
    """
    # If an async GCS-based bucket is configured, prefer the async batch API for PDFs
    bucket_name = os.environ.get("GOOGLE_CLOUD_BUCKET")
    if path.lower().endswith('.pdf') and vision_v1 is not None and storage is not None and bucket_name:
        try:
            res = _google_vision_async_pdf(path, bucket_name)
            return res
        except Exception as e:
            print("Google Vision async PDF processing failed:", e)

    if vision is None:
        print("google-cloud-vision client not available (not installed)")
        return None

    client = vision.ImageAnnotatorClient()

    paths = [path]
    tmpdir = None
    if path.lower().endswith('.pdf'):
        try:
            paths = _pdf_to_images_pymupdf(path)
            if paths:
                tmpdir = os.path.dirname(paths[0])
        except Exception as e:
            print("PDF render failed for Google Vision path:", e)
            return None

    full_text = []
    # Preprocess pages/images where possible to improve handwriting OCR
    preproc_files = []
    try:
        for p in paths:
            proc_path = _preprocess_image(p)
            if proc_path:
                preproc_files.append(proc_path)
                use_path = proc_path
            else:
                use_path = p

            with open(use_path, 'rb') as f:
                content = f.read()
            image = vision.Image(content=content)
            # Hint that the text is English (helps handwriting recognition)
            image_context = {"language_hints": ["en"]}
            resp = client.document_text_detection(image=image, image_context=image_context)
            if getattr(resp, 'error', None) and getattr(resp.error, 'message', None):
                # non-fatal; collect warning and continue
                print(f"Google Vision page error: {resp.error.message}")
            page_text = ""
            if getattr(resp, 'full_text_annotation', None) and resp.full_text_annotation.text:
                page_text = resp.full_text_annotation.text
            else:
                if getattr(resp, 'text_annotations', None) and len(resp.text_annotations) > 0:
                    page_text = resp.text_annotations[0].description
            full_text.append(page_text)
        return "\n\n".join(full_text)
    except Exception as e:
        print(f"Google Vision OCR failed: {e}")
        return None
    finally:
        # cleanup preprocessed files
        for pf in preproc_files:
            try:
                if os.path.exists(pf):
                    os.remove(pf)
            except Exception:
                pass
        if tmpdir and os.path.isdir(tmpdir):
            try:
                for fn in os.listdir(tmpdir):
                    try:
                        os.remove(os.path.join(tmpdir, fn))
                    except Exception:
                        pass
                os.rmdir(tmpdir)
            except Exception:
                pass


def _google_vision_async_pdf(pdf_path: str, bucket_name: str, output_prefix: str = "vision_out/", cleanup: bool = True) -> str:
    """Upload PDF to GCS, call Vision async_batch_annotate_files, and collect text output.

    Returns combined text string on success, raises on failure.
    """
    if vision_v1 is None or storage is None:
        raise RuntimeError("google-cloud-vision or google-cloud-storage not installed")

    gcs = storage.Client()
    bucket = gcs.bucket(bucket_name)
    blob_name = f"uploads/{os.path.basename(pdf_path)}"
    blob = bucket.blob(blob_name)
    blob.upload_from_filename(pdf_path)
    gcs_uri = f"gs://{bucket_name}/{blob_name}"

    client = vision_v1.ImageAnnotatorClient()

    # Configure request for async batch on a PDF
    from google.cloud.vision_v1 import types

    input_config = {
        "gcs_source": {"uri": gcs_uri},
        "mime_type": "application/pdf",
    }
    features = [{"type_": vision_v1.Feature.Type.DOCUMENT_TEXT_DETECTION}]
    output_gcs_uri = f"gs://{bucket_name}/{output_prefix}"
    # Build the request
    request = {
        "requests": [
            {
                "input_config": input_config,
                "features": features,
                "output_config": {"gcs_destination": {"uri": output_gcs_uri}, "batch_size": 2},
            }
        ]
    }

    operation = client.async_batch_annotate_files(request=request)
    result = operation.result(timeout=300)

    # The Vision API writes JSON files to the output GCS prefix. Collect them.
    prefix = output_prefix
    blobs = list(gcs.list_blobs(bucket_name, prefix=prefix))
    if not blobs:
        raise RuntimeError("No output blobs found in GCS for Vision async result")

    combined = []
    for b in blobs:
        data = b.download_as_bytes()
        try:
            j = json.loads(data)
        except Exception:
            # skip non-json
            continue
        # parse responses
        responses = j.get("responses") or []
        for resp in responses:
            full = resp.get("fullTextAnnotation") or {}
            text = full.get("text") if isinstance(full, dict) else None
            if text:
                combined.append(text)

    # Optionally cleanup uploaded files and outputs
    if cleanup:
        try:
            # delete the uploaded source
            src_blob = bucket.blob(blob_name)
            src_blob.delete()
        except Exception:
            pass
        try:
            # delete output blobs under prefix
            for b in blobs:
                try:
                    b.delete()
                except Exception:
                    pass
        except Exception:
            pass

    return "\n\n".join(combined)


def ocr_with_tesseract(path: str):
    """Run pytesseract OCR on an image or PDF (PDF will be rendered to images first)."""
    paths = [path]
    tmpdir = None
    if path.lower().endswith('.pdf'):
        try:
            paths = _pdf_to_images_pymupdf(path)
            if paths:
                tmpdir = os.path.dirname(paths[0])
        except Exception as e:
            print("PDF render failed for Tesseract path:", e)
            return None

    texts = []
    preproc_files = []
    try:
        for p in paths:
            try:
                proc_path = _preprocess_image(p)
                if proc_path:
                    preproc_files.append(proc_path)
                    im = Image.open(proc_path)
                else:
                    im = Image.open(p)
                # Improve contrast/sharpness a bit for better OCR
                try:
                    enhancer = ImageEnhance.Sharpness(im)
                    im = enhancer.enhance(1.2)
                except Exception:
                    pass
                # Use LSTM OCR engine and a page segmentation mode that works well for blocks of text
                t = pytesseract.image_to_string(im, config='--oem 1 --psm 6')
                texts.append(t)
            except Exception as e:
                print(f"Tesseract OCR failed on {p}: {e}")
        return "\n\n".join(texts) if texts else None
    finally:
        # cleanup rendered images if any
        if tmpdir and os.path.isdir(tmpdir):
            try:
                for fn in os.listdir(tmpdir):
                    try:
                        os.remove(os.path.join(tmpdir, fn))
                    except Exception:
                        pass
                os.rmdir(tmpdir)
            except Exception:
                pass
        # remove any preprocessed files we created
        for pf in preproc_files:
            try:
                if os.path.exists(pf):
                    os.remove(pf)
            except Exception:
                pass


def ocr_with_easyocr(path: str):
    """Run EasyOCR on an image or PDF and return combined text or None.
    Requires `easyocr` package and its models (downloaded automatically on first run).
    """
    if not _easyocr_available:
        return None

    paths = [path]
    tmpdir = None
    if path.lower().endswith('.pdf'):
        try:
            paths = _pdf_to_images_pymupdf(path)
            if paths:
                tmpdir = os.path.dirname(paths[0])
        except Exception as e:
            print("PDF render failed for EasyOCR path:", e)
            return None

    reader = None
    try:
        # create reader lazily (CPU-only English)
        reader = easyocr.Reader(['en'], gpu=False)
    except Exception as e:
        print("EasyOCR reader init failed:", e)
        return None

    texts = []
    try:
        for p in paths:
            try:
                res = reader.readtext(p, detail=0)
                if res:
                    texts.append('\n'.join(res))
            except Exception as e:
                print(f"EasyOCR failed on {p}: {e}")
        return "\n\n".join(texts) if texts else None
    finally:
        if tmpdir and os.path.isdir(tmpdir):
            try:
                for fn in os.listdir(tmpdir):
                    try:
                        os.remove(os.path.join(tmpdir, fn))
                    except Exception:
                        pass
                os.rmdir(tmpdir)
            except Exception:
                pass


def ocr_ensemble(path: str):
    """Run multiple OCR engines (Vision, EasyOCR, Tesseract) and merge results.
    Returns merged text and a details dict with each engine output and lengths.
    """
    outputs: dict = {}
    # Vision
    try:
        v = None
        if vision is not None:
            v = ocr_with_google_vision(path)
        outputs['vision'] = v
    except Exception as e:
        outputs['vision'] = None
        outputs['vision_error'] = str(e)
    # Run local OCR first (Tesseract and optional EasyOCR) to avoid long network calls.
    # EasyOCR is optional and controlled by ENABLE_EASYOCR=1
    outputs_local: dict = {}
    try:
        t = ocr_with_tesseract(path)
        outputs_local['tesseract'] = t
    except Exception as e:
        outputs_local['tesseract'] = None
        outputs_local['tesseract_error'] = str(e)

    try:
        eocr = None
        enable_easy = os.environ.get('ENABLE_EASYOCR', '0') == '1'
        if _easyocr_available and enable_easy:
            eocr = ocr_with_easyocr(path)
        outputs_local['easyocr'] = eocr
    except Exception as e:
        outputs_local['easyocr'] = None
        outputs_local['easyocr_error'] = str(e)

    # Merge local outputs first
    texts = {k: (v or '').splitlines() for k, v in outputs_local.items() if k in ('easyocr', 'tesseract')}
    max_lines = max((len(x) for x in texts.values()), default=0)
    merged_lines = []
    from collections import Counter
    for i in range(max_lines):
        candidates = []
        for key in ('easyocr', 'tesseract'):
            arr = texts.get(key, [])
            if i < len(arr):
                s = arr[i].strip()
                if s:
                    candidates.append(s)
        if not candidates:
            merged_lines.append('')
            continue
        counter = Counter(candidates)
        chosen = counter.most_common(1)[0][0]
        merged_lines.append(chosen)

    merged = '\n'.join(merged_lines).strip()
    details = {k: (len((v or '').strip()) if isinstance(v, str) else 0) for k, v in outputs_local.items() if k in ('easyocr', 'tesseract')}
    details.update({k: v for k, v in outputs_local.items() if k.endswith('_error')})
    details['methods_run'] = [k for k in ('easyocr', 'tesseract') if details.get(k, 0) > 0]

    # If the local merged output looks reasonably long, return it without calling Vision.
    # This avoids network/timeouts for large PDFs when local OCR is sufficient.
    min_len_for_local_ok = int(os.environ.get('MIN_LOCAL_OCR_LEN', '300'))
    if len(merged) >= min_len_for_local_ok and os.environ.get('FORCE_VISION', '0') != '1':
        return merged, details

    # Otherwise, attempt Vision (async or per-page), then merge all three
    outputs = {'vision': None, 'easyocr': outputs_local.get('easyocr'), 'tesseract': outputs_local.get('tesseract')}
    try:
        if vision is not None:
            v = ocr_with_google_vision(path)
            outputs['vision'] = v
    except Exception as e:
        outputs['vision'] = None
        outputs['vision_error'] = str(e)

    # Normalize outputs to lines
    texts = {k: (v or '').splitlines() for k, v in outputs.items() if k in ('vision', 'easyocr', 'tesseract')}
    max_lines = max((len(x) for x in texts.values()), default=0)
    merged_lines = []
    from collections import Counter
    for i in range(max_lines):
        candidates = []
        for key in ('vision', 'easyocr', 'tesseract'):
            arr = texts.get(key, [])
            if i < len(arr):
                s = arr[i].strip()
                if s:
                    candidates.append(s)
        if not candidates:
            merged_lines.append('')
            continue
        counter = Counter(candidates)
        chosen = counter.most_common(1)[0][0]
        merged_lines.append(chosen)

    merged = '\n'.join(merged_lines).strip()
    details = {k: (len((v or '').strip()) if isinstance(v, str) else 0) for k, v in outputs.items() if k in ('vision', 'easyocr', 'tesseract')}
    details.update({k: v for k, v in outputs.items() if k.endswith('_error')})
    details['methods_run'] = [k for k in ('vision', 'easyocr', 'tesseract') if details.get(k, 0) > 0]
    return merged, details


def local_ensemble(path: str):
    """Run only local OCR engines (Tesseract and optional EasyOCR) and merge results.
    Returns merged text and a details dict.
    """
    outputs_local: dict = {}
    try:
        t = ocr_with_tesseract(path)
        outputs_local['tesseract'] = t
    except Exception as e:
        outputs_local['tesseract'] = None
        outputs_local['tesseract_error'] = str(e)

    try:
        eocr = None
        enable_easy = os.environ.get('ENABLE_EASYOCR', '0') == '1'
        if _easyocr_available and enable_easy:
            eocr = ocr_with_easyocr(path)
        outputs_local['easyocr'] = eocr
    except Exception as e:
        outputs_local['easyocr'] = None
        outputs_local['easyocr_error'] = str(e)

    texts = {k: (v or '').splitlines() for k, v in outputs_local.items() if k in ('easyocr', 'tesseract')}
    max_lines = max((len(x) for x in texts.values()), default=0)
    merged_lines = []
    from collections import Counter
    for i in range(max_lines):
        candidates = []
        for key in ('easyocr', 'tesseract'):
            arr = texts.get(key, [])
            if i < len(arr):
                s = arr[i].strip()
                if s:
                    candidates.append(s)
        if not candidates:
            merged_lines.append('')
            continue
        counter = Counter(candidates)
        chosen = counter.most_common(1)[0][0]
        merged_lines.append(chosen)

    merged = '\n'.join(merged_lines).strip()
    details = {k: (len((v or '').strip()) if isinstance(v, str) else 0) for k, v in outputs_local.items() if k in ('easyocr', 'tesseract')}
    details.update({k: v for k, v in outputs_local.items() if k.endswith('_error')})
    details['methods_run'] = [k for k in ('easyocr', 'tesseract') if details.get(k, 0) > 0]
    return merged, details


def _maybe_refine_with_openai(text: str) -> tuple[str, dict]:
    """Refine OCR text using OpenAI ChatCompletion (if available and configured).

    Returns (refined_text, details).
    If OpenAI is not available or not configured, returns original text and details indicating no-op.
    """
    details: dict = {'openai_used': False}
    if not text:
        return text, details

    # Allow using a remote refiner API first (e.g., openrouter.ai or other provider).
    remote_url = os.environ.get('REMOTE_REFINER_URL')
    remote_key = os.environ.get('REMOTE_REFINER_KEY')
    model = os.environ.get('OPENAI_MODEL', 'gpt-3.5-turbo')
    max_tokens = int(os.environ.get('OPENAI_MAX_TOKENS', '1024'))
    temperature = float(os.environ.get('OPENAI_TEMPERATURE', '0.0'))

    system = (
        "You are an assistant that improves OCR-extracted text.\n"
        "Fix common OCR errors, normalize punctuation and spacing, join broken lines into paragraphs, and correct obvious character confusions (e.g., O vs 0, l vs 1) while preserving the original meaning.\n"
        "Do NOT add new facts or invent missing content; prefer to leave unclear words as-is but mark uncertain phrases with brackets if needed."
    )
    prompt_user = (
        "Refine the following OCR-extracted text. Keep the content but improve readability, punctuation, and remove artifacts produced by OCR.\n\n" + text
    )

    # 1) Remote HTTP refiner (user-provided endpoint)
    if remote_url and remote_key:
        try:
            import requests
            headers = {"Authorization": f"Bearer {remote_key}", "Content-Type": "application/json"}
            remote_model = os.environ.get('REMOTE_REFINER_MODEL', model)
            payload = {
                "model": remote_model,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt_user}],
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            resp = requests.post(remote_url, headers=headers, json=payload, timeout=120)
            j = resp.json()
            content = None
            if isinstance(j, dict):
                if 'choices' in j and len(j['choices']) > 0:
                    c0 = j['choices'][0]
                    if isinstance(c0, dict):
                        msg = c0.get('message') or {}
                        if isinstance(msg, dict):
                            content = msg.get('content')
                        if not content:
                            content = c0.get('text') or c0.get('output') or c0.get('content')
                elif 'output' in j:
                    out = j['output']
                    if isinstance(out, list) and len(out) > 0:
                        first = out[0]
                        if isinstance(first, dict):
                            content = first.get('content') or first.get('text')
                        else:
                            content = str(first)
                    else:
                        content = str(out)
            if content:
                details['remote_used'] = True
                details['remote_model'] = remote_model
                return str(content).strip(), details
        except Exception as e:
            details['remote_error'] = str(e)

    # 2) Fall back to OpenAI client if available
    if not _openai_available:
        details['openai_error'] = 'openai package not installed and no remote refiner configured'
        return text, details

    api_key = os.environ.get('OPENAI_API_KEY')
    if not api_key:
        details['openai_error'] = 'OPENAI_API_KEY not set (and no working remote refiner)'
        return text, details

    try:
        # Support both new and old openai-python SDKs
        if hasattr(openai, 'OpenAI'):
            openai.api_key = api_key
            client = openai.OpenAI()
            resp = client.chat.completions.create(
                model=model,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt_user}],
                temperature=temperature,
                max_tokens=max_tokens,
            )
        else:
            openai.api_key = api_key
            resp = openai.ChatCompletion.create(
                model=model,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt_user}],
                temperature=temperature,
                max_tokens=max_tokens,
            )

        # Normalize response shapes
        content = None
        if isinstance(resp, dict):
            choices = resp.get('choices')
        else:
            choices = getattr(resp, 'choices', None)

        if choices and len(choices) > 0:
            first = choices[0]
            if isinstance(first, dict):
                msg = first.get('message') or {}
                content = (msg.get('content') if isinstance(msg, dict) else None) or first.get('text')
            else:
                msg = getattr(first, 'message', None)
                if msg:
                    content = getattr(msg, 'content', None) or (msg.get('content') if isinstance(msg, dict) else None)
                else:
                    content = getattr(first, 'text', None)

        if not content:
            details['openai_error'] = 'empty_response'
            return text, details
        details['openai_used'] = True
        details['openai_model'] = model
        return content.strip(), details
    except Exception as e:
        details['openai_error'] = str(e)
        return text, details


def refine_text_basic(text: str) -> str:
    """Apply lightweight rule-based cleanup to OCR text.

    - Remove obvious scan stamps (timestamps, 'Scanned with' lines, urls)
    - Remove repeated adjacent duplicate lines
    - Normalize whitespace and fix common punctuation spacing
    """
    if not text:
        return text
    import re

    lines = text.splitlines()
    out_lines = []
    last = None
    for ln in lines:
        s = ln.strip()
        # drop empty lines
        if not s:
            continue
        # drop scan footers/headers and urls
        if re.search(r'scanned with', s, re.I):
            continue
        if re.search(r'https?://', s):
            continue
        # drop timestamp-like lines (e.g., 5/30/25, 10:19 AM)
        if re.match(r'^\d{1,2}/\d{1,2}/\d{2,4}', s) or re.match(r'^[0-9]{1,2}:\d{2}\s*(AM|PM)?', s, re.I):
            continue
        # remove lines that are single non-word chars
        if re.match(r'^[^A-Za-z0-9]{1,}$', s):
            continue
        # collapse repeated adjacent lines
        if last and s.lower() == last.lower():
            continue
        # normalize spaces and punctuation
        s = re.sub(r'\s+', ' ', s)
        s = re.sub(r'\s+([,.;:?!])', r'\1', s)
        out_lines.append(s)
        last = s

    # join with double-newline for paragraph spacing
    return '\n\n'.join(out_lines)


def extract_text_with_meta(path: str, prefer_vision: bool = False, cleanup_vision_outputs: bool | None = None, enable_refiner: bool | None = None):
    """High-level extractor: try Google Vision first (async for PDFs when configured),
    then fall back to local OCR (Tesseract). Returns (text, method, details).

    Args:
        path: path to image or PDF
        prefer_vision: legacy flag, currently ignored — Vision is attempted first when available
        cleanup_vision_outputs: if True/False overrides env var; if None default to env var GOOGLE_VISION_CLEANUP (default '1')
    """
    text = None
    method = "unknown"
    details: dict = {}

    # determine cleanup flag
    if cleanup_vision_outputs is None:
        cleanup_env = os.environ.get("GOOGLE_VISION_CLEANUP", "1")
        cleanup = cleanup_env != "0"
    else:
        cleanup = bool(cleanup_vision_outputs)

    bucket_name = os.environ.get("GOOGLE_CLOUD_BUCKET")

    # determine refiner enable flag: default to env REFINER_ENABLED (1) if not specified
    if enable_refiner is None:
        ref_env = os.environ.get('REFINER_ENABLED', '1')
        enable_refiner = ref_env != '0'

    # 1) If PDF + GCS bucket + Vision async available, try async flow first
    if path.lower().endswith('.pdf') and vision_v1 is not None and storage is not None and bucket_name:
        try:
            text = _google_vision_async_pdf(path, bucket_name, cleanup=cleanup)
            if text:
                method = 'vision_async'
                details['gcs_bucket'] = bucket_name
                details['note'] = 'async_batch_annotate_files'
                # lightweight cleanup
                cleaned = refine_text_basic(text) if cleanup else text
                # always record the raw cleaned OCR for storage/inspection
                details['raw_text'] = cleaned
                # try remote/OpenAI refinement if configured and enabled
                if enable_refiner:
                    refined, openai_details = _maybe_refine_with_openai(cleaned)
                    if openai_details.get('remote_used') or openai_details.get('openai_used'):
                        # record refinement details and return refined text
                        details['refiner'] = openai_details
                        method = method + ('+remote' if openai_details.get('remote_used') else '+openai')
                        return refined, method, details
                return cleaned, method, details
        except Exception as e:
            # capture the error but continue to per-page Vision and local fallback
            details['vision_async_error'] = str(e)

    # 2) Try Vision per-page (if client installed). Prefer Vision first; if it returns usable text, use it.
    try:
        if vision is not None:
            vtext = ocr_with_google_vision(path)
            if vtext:
                method = 'vision'
                details['vision_length'] = len(vtext)
                # lightweight cleanup
                cleaned = refine_text_basic(vtext) if cleanup else vtext
                # record the cleaned OCR as raw_text for storage/inspection
                details['raw_text'] = cleaned
                # optionally refine using OpenAI if available
                refined, openai_details = _maybe_refine_with_openai(cleaned)
                if openai_details.get('openai_used') or openai_details.get('remote_used'):
                    # record refinement details and return refined text
                    details['refiner'] = openai_details
                    method = 'vision+' + ('remote' if openai_details.get('remote_used') else 'openai')
                    return refined, method, details
                return cleaned, method, details
    except Exception as e:
        details['vision_error'] = str(e)

    # 3) Local-only ensemble fallback (Tesseract +/- EasyOCR)
    try:
        local_text, local_details = local_ensemble(path)
        if local_text:
            method = 'local_ensemble'
            details['local'] = local_details
            cleaned = refine_text_basic(local_text)
            # record the cleaned OCR as raw_text for storage/inspection
            details['raw_text'] = cleaned
            refined, openai_details = _maybe_refine_with_openai(cleaned)
            if openai_details.get('openai_used') or openai_details.get('remote_used'):
                details['refiner'] = openai_details
                method = 'local_ensemble+' + ('remote' if openai_details.get('remote_used') else 'openai')
                return refined, method, details
            return cleaned, method, details
    except Exception as e:
        details['local_ensemble_error'] = str(e)

    # 4) final fallback: direct Tesseract
    try:
        text = ocr_with_tesseract(path)
        if text:
            method = 'tesseract'
            cleaned = refine_text_basic(text)
            # record the cleaned OCR as raw_text for storage/inspection
            details['raw_text'] = cleaned
            refined, openai_details = _maybe_refine_with_openai(cleaned)
            if openai_details.get('openai_used') or openai_details.get('remote_used'):
                details['refiner'] = openai_details
                method = 'tesseract+' + ('remote' if openai_details.get('remote_used') else 'openai')
                return refined, method, details
            return cleaned, method, details
    except Exception as e:
        details['tesseract_error'] = str(e)

    # final fallback: empty string
    return "", method, details


def extract_text(path: str, prefer_vision: bool = False, cleanup_vision_outputs: bool | None = None):
    """Backward-compatible wrapper that returns only the extracted text string.

    Use `extract_text_with_meta` when you also want method and details metadata.
    """
    text, method, details = extract_text_with_meta(path, prefer_vision=prefer_vision, cleanup_vision_outputs=cleanup_vision_outputs)
    return text
