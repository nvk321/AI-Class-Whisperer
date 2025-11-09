# AI Class Whisperer

> AI-Class-Whisperer transforms class PDFs into structured notes, summaries, flashcards, and an interactive tutoring chat, enabling rapid study, semantic search, and iterative refinement with multimodal LLM and vision integration for students.

## Features
- PDF upload with OCR (Tesseract + Google Vision fallback)
- Automated text cleaning & refinement via LLM
- Note summarization (exam-style concise output)
- Flashcard generation
- Interactive tutor chat grounded in selected notes
- Semantic search & filtering across processed documents
- Streaming responses for tutoring
- Extraction, refinement, summary & flashcard artifact storage

## Tech Stack
- **Framework:** Next.js 14 (App Router, TypeScript)
- **UI:** React 18, Tailwind CSS, Heroicons
- **AI / LLM:** OpenRouter (LLaMA 3.3 Instruct) wrapper (`src/lib/llamaApi.ts`)
- **OCR / Vision:** Tesseract.js, Google Cloud Vision API
- **Storage:** Google Cloud Storage bucket for uploads & OCR outputs
- **Parsing:** `pdf-parse`, custom refinement pipeline

## Project Structure (High-Level)
```
src/
  app/                # Next.js routes & API endpoints
    api/              # Serverless functions: upload, summarize, tutor, notes, flashcards
  components/         # UI components (Uploader, Modals, Cards, Navbar)
  lib/                # LLM and vision integration wrappers
  utils/              # File upload helpers, OCR utilities, error helpers
notes/                # Generated note artifacts per noteId
public/uploads/       # Original uploaded PDFs
```

## Key Scripts
| Script | Purpose |
|--------|---------|
| `npm run dev` | Start Next.js dev server |
| `npm run build` | Production build |
| `npm start` | Run production server |
| `npm run lint` | Lint codebase |
| `npm run test:api` | Simple API test script for notes endpoint |

## Required Environment Variables
Define these in `.env.local` (never commit real secrets):
```
OPENROUTER_API_KEY=your_openrouter_key
SITE_URL=https://yourdomain.example (optional)
SITE_TITLE="AI Class Whisperer" (optional)
GOOGLE_APPLICATION_CREDENTIALS=absolute\path\to\gcp-service-account.json
GOOGLE_CLOUD_BUCKET=your-gcs-bucket-name
```

## Quick Start
```powershell
# Install dependencies
npm install

# Add your .env.local with required keys before starting

# Run dev server
npm run dev
```
Visit: http://localhost:3000

## Basic Workflow
1. Upload a PDF in the Upload page.
2. System runs OCR (Tesseract → optional Vision fallback) and stores raw extracted text.
3. LLM refinement produces cleaned text.
4. Summarization & flashcards can be generated on demand.
5. Tutor chat uses selected note context for grounded answers.

## API Endpoints (App Router)
- `POST /api/upload` – Handle PDF upload & start OCR pipeline.
- `GET /api/notes` – List notes & artifacts.
- `POST /api/summarize` – Generate summary for a note.
- `POST /api/flashcards` – Generate flashcards.
- `POST /api/tutor` – Non-stream tutor Q&A.
- `POST /api/tutor/stream` – Streaming tutor responses.
- `GET /api/chats` – Retrieve stored chats.

## Roadmap / Ideas
- Vector similarity search (embedding index)
- User auth & private note sets
- Multi-file batch processing & merge
- Export formats (Anki, Markdown bundles)
- Improved error telemetry & retries

## Contributing
See `CONTRIBUTING.md` for guidelines (issues, branching, PRs).

## License
MIT – see `LICENSE`.

## Disclaimer
This tool may produce imperfect OCR / LLM outputs; always verify critical study material.
