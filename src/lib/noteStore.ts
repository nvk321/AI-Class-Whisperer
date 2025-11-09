import fs from 'fs';
import path from 'path';

export interface NoteMeta {
  id: string;
  title: string;
  subject: string;
  topic?: string;
  uploadedBy: string;
  date: string;
  fileUrl: string;
  extractedText?: string;
  refinedText?: string;
  localUrl?: string;
  localPath?: string;
  extractedFilePath?: string;
  refinedFilePath?: string;
  summary?: string;
  summaryFilePath?: string;
  summaryGeneratedAt?: string;
  summaryHistory?: Array<{ text: string; editedBy?: string; editedAt: string }>;
  flashcards?: string;
  flashcardsFilePath?: string;
  flashcardsGeneratedAt?: string;
  flashcardsHistory?: Array<{ text: string; generatedBy?: string; generatedAt: string }>;
}

const STORE_PATH = path.join(process.cwd(), 'noteStore.json');

function readStore(): NoteMeta[] {
  try {
    if (!fs.existsSync(STORE_PATH)) return [];
    const data = fs.readFileSync(STORE_PATH, 'utf-8');
    return JSON.parse(data);
  } catch {
    return [];
  }
}

function writeStore(notes: NoteMeta[]) {
  fs.writeFileSync(STORE_PATH, JSON.stringify(notes, null, 2), 'utf-8');
}

export function addNote(note: NoteMeta) {
  const notes = readStore();
  notes.push(note);
  writeStore(notes);
}

export function getNotes() {
  return readStore();
}

export function getNoteById(id: string) {
  return readStore().find(n => n.id === id);
}

export function updateNote(id: string, data: Partial<NoteMeta>) {
  const notes = readStore();
  const idx = notes.findIndex(n => n.id === id);
  if (idx !== -1) {
    notes[idx] = { ...notes[idx], ...data };
    writeStore(notes);
  }
}

export function deleteNote(id: string) {
  const notes = readStore();
  const idx = notes.findIndex(n => n.id === id);
  if (idx !== -1) {
    notes.splice(idx, 1);
    writeStore(notes);
  }
}
