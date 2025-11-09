## AI Class Whisperer Architecture & Code Reference

Date: 2025-11-09

This document provides a full technical walkthrough of the project: file structure, responsibilities, data flow, technology decisions, and annotated source code references. It is intended for reviewers, maintainers, and contributors seeking deep understanding and rationale behind implementation choices.

---

## 1. High-Level Purpose

AI Class Whisperer lets students upload handwritten or scanned lecture notes (PDF/images). The backend performs OCR (Google Cloud Vision with Tesseract.js fallback) then refines the raw text using an LLM (LLaMA via OpenRouter). It stores artifacts (extracted text, refined text, summaries, flashcards) locally for rapid retrieval, and provides an interactive AI tutor ("Whisperer") that answers questions using the note context. Chats and notes are persisted as simple JSON+filesystem assets for a prototype / single-node deployment.

Key UX pillars:

1. Fast local listing (file-based store instead of DB for prototype).
2. Automated pipeline from upload → OCR → refinement → summary → flashcards.
3. Study assistance (tutor, flashcards, MCQs) grounded in the actual extracted content.

---

## 2. Repository Structure Overview

```
ROOT
│  package.json              # Dependencies & scripts
│  tsconfig.json             # TypeScript compiler options
│  tailwind.config.js        # Tailwind theme customization
│  postcss.config.js         # PostCSS plugins
│  noteStore.json            # File-based metadata store for notes
│  PROJECT_NOTES.md          # Prior internal notes & analysis
│  ARCHITECTURE.md           # (THIS DOCUMENT)
│
├─public/uploads/            # Local copies of user uploads
├─notes/<noteId>/             # Derived artifacts per note (extracted, refined, summary, flashcards)
├─chats/                     # Persisted chat sessions as JSON
├─scripts/test_post_notes.js # Simple integration test for note update API
└─src
   ├─app                     # Next.js App Router pages & API routes
   │  ├─globals.css          # Tailwind base imports
   │  ├─layout.tsx           # Root layout, font + Navbar
   │  ├─page.tsx             # Landing page
   │  ├─upload/page.tsx      # Upload UI
   │  ├─library/page.tsx     # Note library + detail view
   │  ├─tutor/page.tsx       # Tutor chat interface
   │  └─api/*/route.ts       # API endpoints (upload, notes, chats, summarize, flashcards, tutor/stream)
   ├─components              # Reusable UI components
   ├─lib                     # OCR/LLM wrappers & note store accessors
   └─utils                   # Lower-level utilities (errors, file upload, offline OCR)
```

---

## 3. Technology Choices & Rationale

| Concern      | Choice                                          | Rationale                                                             | Trade-offs                                                |
| ------------ | ----------------------------------------------- | --------------------------------------------------------------------- | --------------------------------------------------------- |
| Framework    | Next.js (App Router)                            | Seamless server components + API routes co-located, rapid prototyping | App Router evolving, streaming caveats                    |
| Styling      | TailwindCSS                                     | Utility-first speeds iteration; theme extension for brand colors      | Class clutter; requires discipline for semantics          |
| OCR Primary  | Google Cloud Vision (async batch)               | High accuracy for multi-page PDFs & handwriting                       | Requires credentials; latency on large docs               |
| OCR Fallback | Tesseract.js + sharp preprocessing              | Offline resilience if Vision unavailable                              | Lower accuracy & slower                                   |
| LLM          | OpenRouter (LLaMA 3.3 70B instruct)             | Accessible, versatile general instruct model                          | External dependency, cost & rate limits                   |
| Persistence  | Files + JSON (`noteStore.json`, `chats/*.json`) | Simple, transparent, zero infra                                       | Not scalable or concurrent-safe                           |
| File Assets  | Stored in `notes/<id>/` & `public/uploads/`     | Local-first caching for fast UI                                       | Disk growth & manual clean-up                             |
| Streaming    | Manual chunking of full LLM response            | Simulated progressive UX without provider streaming                   | Not true early tokens; delay until full response obtained |

Potential future migrations: adopt Postgres (for concurrency & indexing), integrate native SSE streaming from provider, background worker for long-running OCR+LLM tasks.

---

## 4. Data Model & Artifacts

### Note Entity (stored in `noteStore.json` + files)

```
NoteMeta {
  id: string;                // UUID from upload
  title: string;             // Original file name
  subject: string;           // User-provided subject tag
  topic?: string;            // Optional topic classification
  uploadedBy: string;        // User name
  date: YYYY-MM-DD;          // Upload date
  fileUrl: string;           // Signed GCS URL
  localUrl?: string;         // Local static /uploads path
  extractedText?: string;    // Raw OCR text
  refinedText?: string;      // LLM cleaned version
  summary?: string;          // AI summary
  flashcards?: string;       // Flashcards + MCQs
  *FilePath & History fields for each artifact*
}
```

### Chat Entity (`chats/<chatId>.json`)

```
Chat {
  id: string;
  title: string;          // First user question or custom title
  messages: [{ role: 'user'|'assistant'; text: string; time?: ISOString }];
  noteId?: string;        // Bound note context id
  noteTitle?: string;     // Cached note title
  context?: string;       // Snapshot of note text used for tutoring
  updatedAt: ISOString;
}
```

### Processing Pipeline

Upload -> GCS store -> Vision async job -> OCR JSON -> Aggregate text -> LLM refine -> LLM summary -> (Flashcards on demand) -> Tutor queries referencing refined/extracted text.

---

## 5. End-to-End Flow Diagrams

### Upload & Processing

```
User Browser (UploadPage)
   | POST /api/upload (multipart)
   v
Upload Route
   - save file (GCS + local copy)
   - register note metadata (noteStore.json)
   - start Vision async batch
   - wait operation.promise()
   - download OCR result JSON(s)
   - extract aggregate text -> updateNote(extractedText)
   - refineParsedText() via LLM -> refinedText
   - generateSummary() -> summary
   - persist artifacts to notes/<id>/
   - respond with note object
```

### Library Interactions

```
LibraryPage
   | GET /api/notes (list) -> noteStore.json snapshot
   | GET /api/notes?id=... (detail)
   | POST /api/notes { summary/flashcards edits }
   | DELETE /api/notes?id=...
```

### Tutor Streaming

```
TutorPage
   | POST /api/tutor/stream { question, context }
   v
Tutor Stream Route
   - Build prompt (inject context if provided)
   - callLlama() full response
   - chunk 120 chars, emit ReadableStream
Client receives incremental updates
After completion -> POST /api/chats with messages
```

---

## 6. API Routes Detailed

| Route               | Method | Purpose                                         | Key Steps                                                         |
| ------------------- | ------ | ----------------------------------------------- | ----------------------------------------------------------------- |
| `/api/upload`       | POST   | Handle file upload + OCR + refinement + summary | GCS save, Vision async, parse JSON, refine LLM, persist artifacts |
| `/api/notes`        | GET    | List or retrieve note detail                    | Filter by id/query/subject                                        |
| `/api/notes`        | POST   | Update artifacts (summary/flashcards/history)   | Write files, append history, update store                         |
| `/api/notes`        | DELETE | Remove note and disk assets                     | Delete directory, update store                                    |
| `/api/flashcards`   | POST   | Generate flashcards & MCQs                      | Prompt LLM with formatting instructions                           |
| `/api/summarize`    | POST   | On-demand summary generation                    | Prompt LLM with exam-ready style                                  |
| `/api/chats`        | GET    | List or fetch a chat                            | If list=true return metadata                                      |
| `/api/chats`        | POST   | Create/update chat session                      | File write with messages & metadata                               |
| `/api/chats`        | DELETE | Delete chat                                     | Remove JSON file                                                  |
| `/api/tutor`        | POST   | Non-stream tutor answer                         | Compose prompt, call LLM                                          |
| `/api/tutor/stream` | POST   | Streaming answer simulation                     | callLlama then character chunk streaming                          |

Error handling currently relies on try/catch blocks with generic responses; future improvement: centralized error utility (`errors.ts` hints at structured API errors).

---

## 7. Key Library Modules

### `lib/llamaApi.ts`

Responsibility: Single point for calling OpenRouter LLaMA model.
Highlights:

- Sets referer & site title headers.
- Throws explicit error when API key missing.
- Returns just message content, keeping calling code simple.

### `lib/llm.ts`

Provides higher-level domain-specific LLM functions:

- `refineParsedText(text)` – cleans OCR noise.
- `generateSummary(text)` – teacher-style summary with example questions.
- `askTutor(question, context)` – tutor mode referencing context only.
  Design: Thin wrappers to keep prompt crafting localized.

### `lib/noteStore.ts`

File-based persistence abstraction around `noteStore.json`:

- `addNote`, `getNotes`, `getNoteById`, `updateNote`, `deleteNote`.
- Reads/Writes whole array each mutation (acceptable at prototype scale). Potential improvement: partial write or migrate to DB.

### `lib/vision.ts`

Wrapper for Google Cloud Vision text detection (image-level) and offline Tesseract fallback handled indirectly through `utils/offlineOcr.ts`.

---

## 8. Utilities

| File                  | Purpose                                              | Notes                                                                         |
| --------------------- | ---------------------------------------------------- | ----------------------------------------------------------------------------- |
| `utils/fileUpload.ts` | Save uploads to GCS & local disk; produce signed URL | Handles uniform bucket access by generating signed URL not ACL changes        |
| `utils/offlineOcr.ts` | Preprocess & OCR via Tesseract.js                    | Image enhancement pipeline (grayscale, normalize, sharpen) before recognition |
| `utils/errors.ts`     | APIError class + handler                             | Currently unused in routes; candidate for refactor                            |

---

## 9. Frontend Components & Pages

| Component / Page                            | Type        | Responsibility                                                    | Notable Implementation Points                                            |
| ------------------------------------------- | ----------- | ----------------------------------------------------------------- | ------------------------------------------------------------------------ |
| `layout.tsx`                                | Root layout | Applies font, Navbar globally                                     | Server component wrapping client children                                |
| `page.tsx`                                  | Landing     | Navigation entry to upload/library/tutor                          | Simple CTA buttons                                                       |
| `upload/page.tsx`                           | Client page | Collect metadata, perform upload, poll note readiness             | Poll loop up to 60s for refined/extracted text                           |
| `library/page.tsx`                          | Client page | Search/filter notes, view detail inline, run summarize/flashcards | Inline editing & history of summary, flashcards overwriting confirmation |
| `tutor/page.tsx`                            | Client page | Multi-note context selection, streaming Q&A, chat persistence     | Chunked stream consumption, chat rename/copy, context toggle             |
| `FileUploadZone.tsx`                        | Component   | Drag & drop + manual file selection                               | Visual state for drag active vs uploading                                |
| `ProcessingStatus.tsx`                      | Component   | Reflect processing state & show extracted text                    | Color-coded status blocks                                                |
| `NoteCard.tsx`                              | Component   | Grid card for note listing                                        | Click-to-open plus Delete action, design tokens                          |
| `SearchFilters.tsx`                         | Component   | Search input + subject filter                                     | Controlled form with immediate filtering                                 |
| `FlashcardModal.tsx` / `SummarizeModal.tsx` | Component   | Modal generation flows (currently alternative to inline flows)    | Provide spinner + error states                                           |
| `Navbar.tsx`                                | Component   | Top navigation                                                    | Basic accessible links                                                   |

State management intentionally kept local (React `useState`) because dataset sizes are small and complexity low.

---

## 10. Security & Privacy Considerations

| Area             | Current Approach                                             | Notes / Risks                                                     |
| ---------------- | ------------------------------------------------------------ | ----------------------------------------------------------------- |
| Auth             | None (anonymous uploads)                                     | Add authentication before multi-user production                   |
| Secrets          | Relies on environment variables for GCP & OpenRouter         | Ensure `.env.local` excluded from repo; rotate keys regularly     |
| File Access      | Signed URLs (1h expiry) for GCS; local copy served publicly  | Consider restricting public/uploads behind auth for private notes |
| Prompt Injection | Tutor prompts restrict to given context, but no sanitization | Could add regex sanitation / length caps                          |
| Rate Limiting    | None on LLM endpoints                                        | Introduce per-user quota & caching                                |

---

## 11. Performance & Scalability Notes

Current synchronous wait for Vision `operation.promise()` blocks upload request; for large volumes this will degrade throughput. Preferred architecture:

- Immediate 202 Accepted response with note placeholder.
- Background worker or queue (e.g., BullMQ / Cloud Tasks) processes OCR & LLM.
- Client polls or receives websocket/webhook for completion.

File-based store risks race conditions under concurrent writes. Migration path: relational DB with row-level locking or lightweight KV store (SQLite + WAL).

LLM calls are sequential; caching (hash of OCR text → refinedText/summary) can reduce cost for re-uploads of identical documents.

---

## 12. Edge Cases & Error Handling

Edge cases considered / partially handled:

1. Unsupported file type → early rejection in `saveUploadedFile`.
2. Missing OCR output (empty Vision responses) → returns success with message but no text.
3. Refinement failure → fall back to extracted text only.
4. Summary generation failure → still returns refined text.
5. Flashcards overwrite confirmation to prevent accidental data loss.
6. Streaming endpoint with no body reader (older runtime) → explicit check.

Improvements:

- Centralize errors with `APIError` for consistent status codes.
- Add input length limits to tutor & summarize endpoints.
- Implement retry/backoff on Vision file downloads.

---

## 13. Testing Strategy

Current testing is minimal: `scripts/test_post_notes.js` performs an integration-like test verifying summary persistence flow.

Recommended additions:

- Unit tests for `noteStore.ts` (add/update/delete semantics).
- Mocked LLM tests ensuring prompt formatting.
- OCR parsing tests with fixture Vision JSON.
- React component snapshot tests for main pages.

---

## 14. Future Roadmap (Concrete Items)

Short Term:

- Introduce central logging & metrics wrapper.
- Inline editing for chat titles (remove prompt dialog).
- Debounce search queries in library.

Medium Term:

- Database migration (SQLite -> Postgres) with Prisma.
- Worker queue for OCR & LLM pipeline.
- True streaming via provider SSE.

Long Term:

- Multi-user auth + sharing permissions.
- Full-text search index (Postgres tsvector or Meilisearch).
- Annotation layer for note text (highlight & tag sections referenced by tutor answers).

---

## 15. Annotated Code References

Below are concise annotated excerpts (refer to original files for full content).

### Upload Route (`src/app/api/upload/route.ts`)

Key orchestration controlling pipeline.

```ts
// 1. Parse FormData
const formData = await req.formData();
const file = formData.get("file") as File;
// 2. saveUploadedFile -> GCS + local copy
// 3. Register note metadata addNote(noteMeta)
// 4. asyncBatchAnnotateFiles -> Vision
await operation.promise(); // (blocking: improve later)
// 5. Aggregate OCR JSON text -> updateNote(extractedText)
// 6. refineParsedText(extractedText) -> refinedText
// 7. generateSummary(refinedText) -> summary
// 8. Persist artifacts to disk (extracted/refined/summary)
```

### Tutor Streaming (`src/app/api/tutor/stream/route.ts`)

Manual chunk streaming.

```ts
const result = await callLlama([...]);
const stream = new ReadableStream({
  start(controller) {
    const chunkSize = 120;
    let i = 0;
    function pushNext() {
      if (i >= text.length) return controller.close();
      controller.enqueue(encoder.encode(text.slice(i, i+chunkSize)));
      i += chunkSize; setTimeout(pushNext, 20);
    }
    pushNext();
  }
});
```

### Note Storage Abstraction (`src/lib/noteStore.ts`)

```ts
export function updateNote(id: string, data: Partial<NoteMeta>) {
  const notes = readStore();
  const idx = notes.findIndex((n) => n.id === id);
  if (idx !== -1) {
    notes[idx] = { ...notes[idx], ...data };
    writeStore(notes);
  }
}
```

### LLM Refinement (`src/lib/llm.ts`)

```ts
const prompt = `You are an AI assistant that cleans and refines OCR output...`;
const messages = [
  { role: "system", content: "You are a helpful assistant..." },
  { role: "user", content: `${prompt}\n\nOCR_TEXT:\n${text}` },
];
const result = await callLlama(messages);
```

### File Upload Utility (`src/utils/fileUpload.ts`)

```ts
const [signedUrl] = await gcsFile.getSignedUrl({
  action: "read",
  expires: Date.now() + 3600000,
});
// Local copy
fs.writeFileSync(localPath, buffer);
```

---

## 16. Quality & Maintainability Review

Strengths:

- Clear separation: API routes vs lib wrappers vs UI components.
- Minimal external dependencies—easier audits.
- Explicit artifact persistence for transparency.

Weaknesses / Risks:

- Synchronous long-running upload route.
- Lack of centralized error & validation handling.
- File-based storage fragility under concurrency.
- No tests around OCR parsing & LLM prompts.

Immediate low-risk improvements:

1. Implement `APIError` usage in all routes.
2. Add length guards on POST bodies (question, text).
3. Small unit tests for `noteStore` functions.

---

## 17. Glossary

| Term       | Definition                                                              |
| ---------- | ----------------------------------------------------------------------- |
| OCR        | Optical Character Recognition: converting images/PDF pages to text.     |
| Refinement | LLM step cleaning OCR noise and formatting text for readability.        |
| Summary    | Condensed teacher-style explanation with key points/questions.          |
| Flashcards | LLM-generated Q/A pairs plus MCQs for study reinforcement.              |
| Tutor      | Interactive Q&A agent grounded in note context.                         |
| Artifact   | Any derived file from an upload (extracted/refined/summary/flashcards). |

---

## 18. Final Notes

This architecture intentionally favors clarity and rapid iteration over production scaling. The codebase is a solid foundation for demonstrating end-to-end AI augmentation of study materials. The roadmap items outline a clear path to evolve into a multi-user, robust platform.

For any enhancement PRs, please append rationale sections to this file and increment a CHANGELOG block (to be added) for traceability.

---

End of ARCHITECTURE.md
