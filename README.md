# AI Class Whisperer

A collaborative note-sharing platform for students. Upload handwritten or typed notes, extract text using OCR + AI, and share, browse, and summarize them.

## Tech Stack

- Frontend: React + Tailwind CSS
- Backend: FastAPI (Python)
- OCR: Google Vision API (primary), Tesseract (fallback)
- LLM: OpenAI (ChatGPT), Gemini API, local fallback
- Database: PostgreSQL or SQLite

## Features

- File upload (PDF/image)
- OCR extraction display
- Search/filter notes
- Chatbot section
- Summary generator

## Setup

See `config/.env.example` for environment variables.

---

This is a work in progress. See `/frontend` and `/backend` for code.

---

# AI Class Whisperer

Local demo web app to upload handwritten or typed notes, extract text via OCR, summarize, generate flashcards, and interact with a tutor using RAG (FAISS + sentence-transformers).

Key defaults (safe for local CPU demo):

- OCR: Tesseract + EasyOCR (if available). You must install Tesseract separately.
- Embeddings: sentence-transformers `all-MiniLM-L6-v2` (small, fast).
- Generator/Summarizer: `google/flan-t5-small` (CPU-friendly) when available, else a simple extractive fallback.

## Requirements

- Python 3.10+
- Poppler (for `pdf2image`) and Tesseract must be installed on your machine.

## Quick start (Windows / PowerShell)

1. Create and activate a virtualenv

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. (Optional) Set Tesseract path in `.env` or ensure `tesseract` is on PATH.

3. Initialize DB and seed demo data:

```powershell
python demo_seed.py
```

4. Run the Flask app (recommended):

```powershell
# Activate the venv then run the helper script
. .\.venv\Scripts\Activate.ps1
.\run_dev.ps1
```

Open http://127.0.0.1:5000

Note: This repository runs a Flask backend (`app.py`) and a separate React frontend. Do not attempt to run the Flask app via Streamlit. The recommended way to run the project locally is to use the provided PowerShell helper `run_dev.ps1` (which starts the Flask server on port 5000) or run the backend and frontend independently as described below.

If you installed Streamlit previously in your virtualenv and want to remove it, run:

```powershell
pip uninstall streamlit
```

## Cloud OCR + LLM (optional)

If you want higher-quality extraction (handwritten notes), you can enable Google Vision OCR and an LLM-based text refiner (ChatGPT/OpenAI). These are optional and require credentials and additional packages.

1. Google Vision API

- Create a Google Cloud project with Vision API enabled.
- Create a service account and download the JSON key file.
- Set the environment variable in PowerShell:

```powershell
$env:GOOGLE_APPLICATION_CREDENTIALS = 'C:\path\to\service-account.json'
```

- Enable the pipeline by setting:

```powershell
$env:USE_GOOGLE_VISION = '1'
```

Install the Python client:

```powershell
pip install google-cloud-vision
```

2. OpenAI (ChatGPT) refiner (optional)

- Set your OpenAI API key:

```powershell
$env:OPENAI_API_KEY = 'sk-...'
$env:USE_OPENAI_REFINER = '1'
```

Install the library:

```powershell
pip install openai
```

How it works

- When `USE_GOOGLE_VISION=1` uploads will use Google Vision's document_text_detection to extract text from each PDF page.
- If `USE_OPENAI_REFINER=1` the OCR output will be sent to the LLM for cleanup and correction.

Notes

- These cloud features may incur costs. Disable them if you don't want cloud usage.
- If you don't want to use Google Vision, keep the default local OCR pipeline and use "Force OCR" on upload to rasterize pages and OCR locally.

```
 
## Pushing this project to GitHub as a dedicated legacy branch

If you want to push the current repository snapshot into a new branch called `legacy-branch` (recommended name: `legacy-branch`) on your GitHub remote, follow these steps. This keeps the snapshot separate from your main development branch.

Assumptions:
- Branch name used below: `legacy-branch`. Change the name if you prefer a different convention (e.g. `legacy` or `legacy_branch`).
- You have `git` installed and a working remote (for example `origin`).

Quick commands (PowerShell):

```powershell
# optionally set origin if not set:
# git remote add origin https://github.com/<your-user>/<your-repo>.git

# create the legacy branch locally and switch to it
git checkout -b legacy-branch

# stage everything (respecting .gitignore), commit and push
git add -A
git commit -m "chore: add project snapshot as legacy branch"
git push -u origin legacy-branch
```

Notes and tips:
- If you have large files (databases, vector stores, pickles) that you don't want in the repo, check `.gitignore` before committing. This repository adds a `.gitignore` that excludes local DBs, caches, large vector files and temporary folders.
- If your push fails due to large files, consider using Git LFS for those assets or remove them from the working tree before committing.
- If `origin` is not pointing to your GitHub URL, run `git remote add origin <url>` first (or update with `git remote set-url origin <url>`).

Automated helper (optional): see `scripts/push_legacy_branch.ps1` for a PowerShell helper to create and push the branch. Run it from the repository root:

```powershell
# optionally pass remote url: .\scripts\push_legacy_branch.ps1 -Remote "https://github.com/you/your-repo.git"
.\scripts\push_legacy_branch.ps1
```

Security: do not commit secrets or credential files (for example, `.env` files with API keys). Keep those out of the repo and set them in your GitHub Actions or environment variables instead.

What’s included
----------------
- `app.py` — Flask app with upload, browse, note view, summarizer, flashcards, chat (RAG) and admin reindex.
- `modules/` — core modules:
  - `db.py` — SQLite helpers (notes, flashcards, mcqs)
  - `ocr.py` — EasyOCR + pytesseract adapter
  - `pdf_utils.py` — PDF -> images
  - `summarizer.py` — flan-t5 pipeline + fallback
  - `flashcards.py` — deterministic generator
  - `tutor_agent.py` — FAISS + sentence-transformers local RAG
- `templates/` — simple Bootstrap UI (index, upload, notes, note detail, chat)

How to swap models / APIs
-------------------------
- OCR: add Google Vision adapter in `modules/ocr.py` and set `GOOGLE_APPLICATION_CREDENTIALS`.
- Summarizer / generator: change model name in `modules/summarizer.py` and `modules/tutor_agent.py`.
- Embeddings: change the model in `modules/tutor_agent.py` (SentenceTransformer model string).

Next steps & enhancements
-------------------------
- Improve OCR (page-level corrections) and provide inline text editing.
- Better chunking and longer-document summarizers (LongT5) for very large notes.
- A richer chat UI with message history, streaming, and citation links.

License & privacy
-----------------
Keep uploads local. Do not commit `uploads/` or `data/` to public repos.
```
