# AI Class Whisperer — Project Notes

Date: 2025-11-04

This document is an internal technical explanation and a review-preparation guide for the AI Class Whisperer project. It summarizes architecture, key features, important implementation details, challenges, and suggested improvements.

---

## 1. Project Overview

AI Class Whisperer is a collaborative note-sharing and tutoring web application that allows users to upload lecture notes (PDFs / images), extracts text via OCR, refines and summarizes content using an LLM, and provides an interactive tutoring interface ("Whisperer") that answers questions using note context. The app stores artifacts locally so the UI remains responsive and supports fallbacks for offline OCR.

Main goals / problem solved

- Make scanned or photographed lecture notes searchable and immediately useful.
- Automate extraction, clean-up and summarization of notes using an LLM (refinement + summarization).
- Provide an AI tutor that can answer student questions using that note context.
- Provide small utility features (flashcards/MCQs, persistent chat history, local persistence) to support study workflows.

Why this problem was worth solving

- Students often have unstructured notes or scanned slides that are hard to search and synthesize.
- Combining OCR + LLM refinement + tutoring helps convert raw uploads into studyable artifacts quickly.
- Local persistence ensures a good UX even when external APIs are rate limited / slow.

---

## 2. Major Features

1. Upload (images / PDF)

   - Allows file uploads via the UI and persists a local copy to `public/uploads/` as well as uploading to Google Cloud Storage (GCS).
   - Server-side route: `src/app/api/upload/route.ts` — handles receiving FormData, storing file, submitting OCR jobs, and starting post-processing.

   Example (high-level):

   ```ts
   // pseudo-flow inside upload route
   const { localUrl, cloudKey } = await saveFileToStorage(file);
   const visionJob = await submitVisionAsync(cloudKey);
   // later read OCR JSON from GCS and process
   const extractedText = parseVisionResult(visionJson);
   const refinedText = await refineParsedText(extractedText);
   saveArtifacts(noteId, { extractedText, refinedText, localUrl });
   ```

2. OCR pipeline

   - Primary: Google Cloud Vision (asyncBatchAnnotateFiles) for more accurate OCR on multi-page PDFs and large images.
   - Offline fallback: Tesseract.js + image pre-processing (via `sharp`) when Vision credentials are not available.
   - Key code (wrapper): `src/lib/vision.ts` and orchestration in `src/app/api/upload/route.ts`.

3. LLM-based refinement and summarization

   - `src/lib/llamaApi.ts` contains the wrapper `callLlama()` which calls the OpenRouter-style API to run prompts on a LLaMA model.
   - Refinement pipeline: `refineParsedText()` (in `src/lib/llm.ts`) takes raw OCR blocks and asks the LLM to (a) fix OCR errors, (b) group paragraphs, and (c) produce a clean refined text.
   - Summarization: `generateSummary()` (called from upload flow or from the Library UI) that persists `notes/<noteId>/summary.txt` and updates `noteStore.json`.

   Example (call wrapper from repo):

   ```ts
   // src/lib/llamaApi.ts
   export async function callLlama(messages, extraBody = {}) {
     const response = await axios.post(
       `${OPENROUTER_BASE_URL}/chat/completions`,
       {
         model: LLAMA_MODEL,
         messages,
         ...extraBody,
       },
       { headers: { Authorization: `Bearer ${OPENROUTER_API_KEY}` } }
     );
     return response.data.choices[0].message.content;
   }
   ```

4. Library and Note Detail

   - UI pages under `src/app/library/page.tsx` show a grid of `NoteCard` components and a detail view.
   - Persisted artifacts live under `notes/<noteId>/` (extracted/refined/summary/flashcards). `noteStore.json` holds metadata for fast listing.
   - Actions: Summarize, Generate Flashcards/MCQ, Ask Tutor (open `src/app/tutor/page.tsx` with ?noteId=...)

5. Tutor (Whisperer) — interactive chat

   - Main UI: `src/app/tutor/page.tsx` — multi-note selection, current-note panel, chat history sidebar, and a message pane.
   - Chats persisted as files under `chats/<chatId>.json` via `src/app/api/chats/route.ts`.
   - Streaming assistant output endpoint: `src/app/api/tutor/stream/route.ts` streams assistant text back incrementally to the client for a more agentic UI.

6. Chat persistence and features

   - Save / Load / Delete chat sessions (filesystem-based). Stored chat metadata includes `title`, `noteId`, `noteTitle`, `context`, `messages`, `updatedAt`.
   - Sidebar supports renaming and "Save as new" to branch a chat.

7. Local-first persistence
   - Uploaded files and generated artifacts are saved locally so the library and tutor can work quickly and without repeated remote fetches.
   - `public/uploads/` stores user-uploaded files (local copy), `notes/` stores derived artifacts, and `chats/` stores chat sessions.

---

## 3. Tech Stack & Tools

- Next.js (App Router) + TypeScript

  - Choice: Modern React server/client hybrid rendering, file-based routing, easy API routes with server-side code.
  - Trade-offs: App Router requires careful handling of server/client contexts; dev server occasionally showed ReadableStream errors in this environment — easy to restart.

- TailwindCSS

  - Choice: Rapid UI styling without CSS files; good for prototypes.

- Google Cloud Vision (primary OCR)

  - Choice: Most accurate OCR for multi-page PDFs, handwriting and mixed layouts. Using async batch API for large files.
  - Trade-off: Requires credentials and network/API quotas.

- Google Cloud Storage (GCS)

  - Store uploads and Vision outputs temporarily. Signed URLs are generated for read access instead of making objects public.

- LLaMA model via OpenRouter-like API (Axios calls)

  - Choice: LLaMA-style instruct models for refinement and summarization.
  - Trade-off: External API dependency and cost/rate limits.

- Tesseract.js + sharp (offline fallback)

  - Choice: Works offline in-browser or server-side for basic OCR if Vision is unavailable.
  - Trade-off: Lower accuracy and slower for bulky PDFs.

- File-based persistence (JSON + filesystem)

  - Files: `noteStore.json`, `chats/*.json`, `notes/<noteId>/*`, `public/uploads/*`.
  - Choice: Simple for demo and single-server setups, avoids DB setup.
  - Trade-off: Not suited for concurrent multi-user production; migrating to a DB (SQLite / Postgres) recommended for scale.

- Node / axios / uuid / fs
  - Utilities for server code and HTTP requests.

---

## 4. Techniques, Methods & Algorithms

1. OCR orchestration

   - Use Vision async batch to submit long/large files. Poll or read the output JSON from GCS once complete.
   - For smaller files or offline fallbacks, use Tesseract.js with preprocessing via `sharp` (resize, threshold, deskew if implemented).

2. LLM prompt engineering for refinement

   - The pipeline sends a structured prompt that asks the model to correct OCR errors, remove artifacts, and output a cleaned-up text.
   - Example prompt pattern (pseudo):

   ```text
   You are a text-refiner. Clean OCR noise, fix linebreaks, group paragraphs, and return only the cleaned text.
   OCR output: <raw blocks>
   ```

3. Streaming simulated for UX

   - The server-side `stream` endpoint currently queries the LLM synchronously and then streams the returned text in small chunks to the client to simulate streaming (this improves perceived responsiveness).
   - If your LLM provider supports SSE/true streaming, that would remove this intermediate buffering and reduce latency.

4. Local caching / file persistence

   - For UX correctness, we save uploaded files and processed outputs locally. This prevents repeated remote fetches and allows fast listing.
   - All metadata is stored in `noteStore.json` (root) for quick listing and index-like access.

5. Simple branching & copy-on-write for chats

   - "Save as new" duplicates the existing chat JSON and writes a new file with a new uuid.
   - Rename re-saves the chat with an updated `title` field.

6. Concurrency and locking notes
   - Current simple implementation uses direct `fs.writeFileSync` for chat/note writes. This is acceptable for prototype but not safe under concurrent multi-process access — consider a DB or advisory locks for production.

Comparison to simpler methods

- Simpler: Use only Tesseract client-side — poor accuracy and inconsistent results for PDFs.
- Simpler: Use immediate (blocking) single-threaded pipeline — blocks upload response and is poor UX.
- Chosen approach mixes an async Vision pipeline (for heavy files) and local persistence for speed.

---

## 5. Architecture & Data Flow

Overview (high level)

- Frontend (Next.js client components)

  - Upload page → POST /api/upload
  - Library page → GET /api/notes
  - Tutor page → POST /api/tutor or /api/tutor/stream, GET /api/chats

- Backend (Next.js API route handlers)
  - `src/app/api/upload/route.ts` — handles storing uploaded file and orchestrating OCR + refinement + summary generation.
  - `src/app/api/notes/route.ts` — CRUD operations for notes metadata and persistence of summary/flashcards.
  - `src/app/api/chats/route.ts` — save/load/list/delete chats (file-based).
  - `src/app/api/tutor/stream/route.ts` — streaming tutor responses.

Data flow ASCII diagram

```
User Browser
   |  (upload file) POST /api/upload
   v
Next.js Server (upload route)
   - save local copy -> public/uploads/<file>
   - upload to GCS -> gcs://bucket/key
   - submit Vision async job
   - read Vision JSON from GCS
   - refine with LLM -> refinedText
   - save notes/<noteId>/extracted.txt, refined.txt, summary.txt
   - update noteStore.json
   |
   v
Library / Tutor UI  <--- GET /api/notes, /api/chats
   |                      (reads local files or signed URLs)
   v
User asks question -> POST /api/tutor/stream -> server calls LLM -> streams back -> client displays progressively
   |
   v
Backend persists chat: chats/<id>.json
```

Design patterns and choices

- File-based persistence (Repository pattern simplified) — `noteStore.ts` abstracts reads/writes to `noteStore.json`.
- Separation of concerns: `lib/` contains LLM and vision wrappers, `app/api/` contains request handlers, `app/` contains UI.

---

## 6. Challenges & Solutions

1. Long-running OCR jobs and synchronous routes

   - Challenge: Vision async jobs can be slow; awaiting them inside the upload route blocks response and risks timeouts.
   - Solution implemented: For this prototype the upload route waits for the async job for convenience; recommended production change: background worker or a webhook (Vision job callback) to perform post-processing out-of-band.

2. GCS access & ACL issues

   - Challenge: Buckets with uniform access forced object-level ACL calls to fail.
   - Solution: Generate signed URLs for read access instead of changing object ACLs.

3. Dev-server ReadableStream error (environmental)

   - Observed intermittent: "ReadableStream is already closed" in dev environment. Restarting the dev server typically clears it. This appears environment-specific (Node/Next dev edge case) rather than code logic.

4. Concurrency on file writes

   - Challenge: Using `fs.writeFileSync` is fine in single-process development but risks race conditions across multiple requests/instances.
   - Solution: For now, keep file-based approach for simplicity. For production, migrate to a DB (Postgres/SQLite) or add file locks.

5. LLM streaming
   - Challenge: Not all LLM providers or the chosen wrapper support native streaming. To produce a streaming UX we buffered the full LLM response and then server-chunked it to the client.
   - Solution: This is a workable UX improvement; if you have a provider that streams, replace the buffer+chunk code with provider streaming.

---

## 7. Future Improvements

Short-term

- Replace prompt-based rename (window.prompt) with inline editable inputs in the chat sidebar UI.
- Improve the chat list visualization (selected highlight, keyboard navigation, aria roles).
- Implement a small worker (background job queue) to process Vision results and LLM calls instead of blocking upload route.

Mid-term

- Move persistence from file-based JSON to a simple DB (SQLite -> Postgres) and implement proper migrations.
- Add user accounts / authentication so `editedBy` / `uploadedBy` fields are meaningful and access-controlled.
- Add an admin interface to re-run refinement or to reindex notes.

Long-term

- Replace the simple LLM wrapper with a robust connector supporting streaming (SSE / WebSocket) and rate controls.
- Add full-text search index (e.g., Elastic/Lucene or Postgres full-text) for fast searching over notes.
- Add collaborative editing + sharing permissions.

---

## 8. Summary for Viva / Review

Key talking points

- What makes this project unique

  - End-to-end pipeline: Upload → OCR → LLM refinement → Summary & Flashcards → Tutor chat, all integrated with local-first artifacts for fast UX.
  - Mixed-mode OCR with cloud-grade Vision and offline fallback (Tesseract) balances accuracy and availability.

- Key technical insights

  - Using an LLM to refine OCR output yields much higher-quality textual artifacts than raw OCR alone (fixes linebreaks, OCR noise, and formatting).
  - Local persistence of artifacts simplifies UI access patterns and makes the system resilient to temporary external API failures.
  - Streaming UX (simulated or real) significantly improves perceived responsiveness when waiting for LLM replies.

- What I personally learned
  - Practicalities of combining traditional document processing (OCR) with modern LLM flows and the UX trade-offs involved.
  - The importance of separating fast, user-facing operations from long-running background work (webhooks or workers) for production readiness.
  - File-based persistence is great for prototypes; migrating to a DB is necessary for production concurrency and durability.

Quick notes for demo

- Start dev server: `npm run dev` (Next.js App Router).
- Upload sample files from the Upload page, open Library, and run the Tutor flows.
- Check `noteStore.json`, `notes/`, and `chats/` for persisted artifacts.

---

Appendix: Important files & locations

- UI / pages: `src/app/upload`, `src/app/library/page.tsx`, `src/app/tutor/page.tsx`
- APIs: `src/app/api/upload/route.ts`, `src/app/api/notes/route.ts`, `src/app/api/chats/route.ts`, `src/app/api/tutor/stream/route.ts`
- LLM wrapper: `src/lib/llamaApi.ts` and higher-level `src/lib/llm.ts`
- Storage helpers: `src/utils/fileUpload.ts`, `src/lib/vision.ts`
- Persistence: `noteStore.json` (root), `notes/<noteId>/`, `chats/<chatId>.json`, `public/uploads/`

If you'd like, I can also:

- Add a small architecture diagram (SVG or Mermaid) and include it in the repo README.
- Create an executive summary slide (one-page) for an exam/viva.

---

End of PROJECT_NOTES.md
