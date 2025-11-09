
import { NextRequest, NextResponse } from 'next/server';
import { getNotes, getNoteById, updateNote } from '@/lib/noteStore';

import { deleteNote } from '@/lib/noteStore';

export async function GET(req: NextRequest) {
  try {
    const { searchParams } = new URL(req.url);
    const query = searchParams.get('q')?.toLowerCase();
    const subject = searchParams.get('subject')?.toLowerCase();
    const id = searchParams.get('id');

    if (id) {
      const note = getNoteById(id);
      if (!note) {
        return NextResponse.json({ error: 'Note not found' }, { status: 404 });
      }
      return NextResponse.json({ note });
    }

    let notes = getNotes();
    if (query) {
      notes = notes.filter(note =>
        note.title.toLowerCase().includes(query) ||
        (note.refinedText?.toLowerCase().includes(query) || note.extractedText?.toLowerCase().includes(query))
      );
    }
    if (subject && subject !== 'all') {
      notes = notes.filter(note => note.subject.toLowerCase() === subject);
    }
    return NextResponse.json({ notes });
  } catch (error) {
    console.error('Error fetching notes:', error);
    return NextResponse.json(
      { error: 'Failed to fetch notes' },
      { status: 500 }
    );
  }
}

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const { id, data } = body || {};
    if (!id || !data) {
      return NextResponse.json({ error: 'Missing id or data' }, { status: 400 });
    }

    // Persist summary file to disk if provided
    try {
      const fs = await import('fs');
      const path = await import('path');
      const noteDir = path.join(process.cwd(), 'notes', id);
      if (!fs.existsSync(noteDir)) fs.mkdirSync(noteDir, { recursive: true });

      // Handle summary updates: write file, set timestamp, append to history
      if (data.summary) {
        const summaryPath = path.join(noteDir, 'summary.txt');
        fs.writeFileSync(summaryPath, data.summary, 'utf-8');
        data.summaryFilePath = summaryPath;
        data.summaryGeneratedAt = new Date().toISOString();

        // append to history
        const existing = getNoteById(id);
        const history = existing?.summaryHistory || [];
        history.push({ text: data.summary, editedBy: data.editedBy || 'web', editedAt: data.summaryGeneratedAt });
        data.summaryHistory = history;
      }

      // Handle flashcards updates similarly
      if (data.flashcards) {
        const fcPath = path.join(noteDir, 'flashcards.txt');
        fs.writeFileSync(fcPath, data.flashcards, 'utf-8');
        data.flashcardsFilePath = fcPath;
        data.flashcardsGeneratedAt = new Date().toISOString();
        const existing = getNoteById(id);
        const fh = existing?.flashcardsHistory || [];
        fh.push({ text: data.flashcards, generatedBy: data.generatedBy || 'web', generatedAt: data.flashcardsGeneratedAt });
        data.flashcardsHistory = fh;
      }
    } catch (err) {
      console.warn('Failed to write note assets to disk', err);
    }

    // Update the note in the store
    updateNote(id, data);
    return NextResponse.json({ success: true });
  } catch (error) {
    console.error('Error updating note:', error);
    return NextResponse.json({ error: 'Failed to update note' }, { status: 500 });
  }
}

export async function DELETE(req: NextRequest) {
  try {
    const { searchParams } = new URL(req.url);
    const id = searchParams.get('id');
    if (!id) return NextResponse.json({ error: 'Missing id' }, { status: 400 });

    // remove files on disk if present
    try {
      const fs = await import('fs');
      const path = await import('path');
      const noteDir = path.join(process.cwd(), 'notes', id);
      if (fs.existsSync(noteDir)) {
        // delete directory recursively
        fs.rmSync(noteDir, { recursive: true, force: true });
      }
      // remove local upload if present
      const store = getNoteById(id);
      if (store?.localPath && fs.existsSync(store.localPath)) {
        fs.unlinkSync(store.localPath);
      }
    } catch (err) {
      console.warn('Failed to remove note files', err);
    }

    // remove from store
    deleteNote(id);
    return NextResponse.json({ success: true });
  } catch (err) {
    console.error('Error deleting note', err);
    return NextResponse.json({ error: 'Failed to delete note' }, { status: 500 });
  }
}