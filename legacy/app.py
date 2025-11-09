from flask import Flask, render_template, request, redirect, url_for, send_from_directory, jsonify
import os
from datetime import datetime
from modules import db as dbmod
from modules import ocr as ocrmod
import os

# Cloud integration toggles (set to '1' to enable)
USE_GOOGLE_VISION = os.environ.get("USE_GOOGLE_VISION") == "1"
USE_OPENAI_REFINER = os.environ.get("USE_OPENAI_REFINER") == "1"
from modules import summarizer as summod
from modules import flashcards as fcmod
from modules import tutor_agent as tmod

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["GET", "POST"])
def upload():
    if request.method == "POST":
        f = request.files.get("file")
        subject = request.form.get("subject") or "General"
        topic = request.form.get("topic") or "Misc"
        uploader = request.form.get("uploader") or "anonymous"
        if not f:
            return "No file", 400
        ts = datetime.utcnow().isoformat()
        filename = f"{int(datetime.utcnow().timestamp())}_{f.filename}"
        save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        f.save(save_path)

        # OCR / extraction (runs synchronously for demo)
        force_ocr = True if request.form.get("force_ocr") == "on" else False

        # If cloud OCR is enabled, prefer Google Vision for document OCR
        if USE_GOOGLE_VISION:
            try:
                from modules.gcloud_vision import extract_text_from_pdf_with_google
                text, images = extract_text_from_pdf_with_google(save_path, dest_dir=app.config["UPLOAD_FOLDER"])
            except Exception as e:
                # show helpful error on upload page
                return render_template("upload.html", error=f"Google Vision OCR failed: {e}"), 400
            # optionally refine with OpenAI
            if USE_OPENAI_REFINER:
                try:
                    from modules.llm import refine_text_with_openai
                    text = refine_text_with_openai(text)
                except Exception as e:
                    # show warning but continue
                    print("OpenAI refiner failed:", e)
        else:
            try:
                text, images = ocrmod.extract_text_and_images(save_path, dest_dir=app.config["UPLOAD_FOLDER"], force_ocr=force_ocr)
            except Exception as e:
                # Catch extraction errors and show a friendly message on the upload page
                err = str(e)
                return render_template("upload.html", error=err), 400

        note_id = dbmod.insert_note(
            uploader=uploader,
            subject=subject,
            topic=topic,
            orig_filename=f.filename,
            file_path=save_path,
            extracted_text=text,
            images_json=images,
        )

        return redirect(url_for("note_detail", note_id=note_id))
    return render_template("upload.html")


@app.route("/notes")
def notes():
    q = request.args.get("q")
    subject = request.args.get("subject")
    notes = dbmod.search_notes(q=q, subject=subject)
    return render_template("notes.html", notes=notes)


@app.route("/note/<int:note_id>")
def note_detail(note_id):
    note = dbmod.get_note(note_id)
    if not note:
        return "Not found", 404
    return render_template("note_detail.html", note=note)


@app.route('/note/<int:note_id>/delete', methods=['POST'])
def delete_note(note_id):
    note = dbmod.get_note(note_id)
    if not note:
        return jsonify({'error': 'Note not found'}), 404
    # attempt to delete stored files
    try:
        file_path = note.get('file_path')
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
        for img in note.get('images_json') or []:
            p = os.path.join(app.config['UPLOAD_FOLDER'], img.get('path'))
            if os.path.exists(p):
                os.remove(p)
    except Exception as e:
        # log but continue to delete db entry
        print('Error deleting files for note', note_id, e)

    dbmod.delete_note(note_id)
    return redirect(url_for('notes'))


@app.route("/static_uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


@app.route("/note/<int:note_id>/summarize", methods=["POST"])
def summarize_note(note_id):
    note = dbmod.get_note(note_id)
    if not note:
        return jsonify({"error": "Note not found"}), 404
    full = note.get("extracted_text") or ""
    summary = summod.summarize_text(full)
    dbmod.update_note_summary(note_id, summary_quick=summary.get("quick"), summary_full=summary.get("full"))
    return jsonify(summary)


@app.route("/note/<int:note_id>/flashcards", methods=["POST"])
def note_flashcards(note_id):
    note = dbmod.get_note(note_id)
    if not note:
        return jsonify({"error": "Note not found"}), 404
    cards = fcmod.generate_flashcards(note.get("extracted_text") or "")
    dbmod.insert_flashcards(note_id, cards)
    return jsonify({"cards": cards})


@app.route("/note/<int:note_id>/index", methods=["POST"])
def index_note(note_id):
    note = dbmod.get_note(note_id)
    if not note:
        return jsonify({"error": "Note not found"}), 404
    tmod.add_document(note_id, note.get("extracted_text") or "")
    return jsonify({"status": "indexed"})


@app.route("/chat", methods=["GET", "POST"])
def chat():
    if request.method == "POST":
        q = request.json.get("question")
        topk = int(request.json.get("topk", 3))
        result = tmod.ask(q, topk=topk)
        return jsonify(result)
    return render_template("chat.html")


@app.route("/admin/reindex")
def admin_reindex():
    tmod.reindex_all()
    return redirect(url_for("index"))


if __name__ == "__main__":
    dbmod.init_db()
    # Use port 5000 to avoid conflicting with Streamlit's default 8501
    # Allow disabling the Flask reloader via env var DISABLE_FLASK_RELOADER=1
    use_reloader = not (os.environ.get("DISABLE_FLASK_RELOADER") == "1")
    app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=use_reloader)
