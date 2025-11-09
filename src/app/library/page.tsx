'use client';

import { useState, useEffect } from 'react';
import NoteCard from '@/components/NoteCard';
import SearchFilters from '@/components/SearchFilters';


export default function LibraryPage() {
  const [notes, setNotes] = useState<any[]>([]);
  const [filteredNotes, setFilteredNotes] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [subjects, setSubjects] = useState<string[]>([]);
  const [selectedNote, setSelectedNote] = useState<any>(null);
  const [showDetail, setShowDetail] = useState(false);
  const [summarizeOpen, setSummarizeOpen] = useState(false);
  const [flashcardOpen, setFlashcardOpen] = useState(false);
  const [summaryLoading, setSummaryLoading] = useState(false);
  const [editingSummary, setEditingSummary] = useState(false);
  const [editedSummary, setEditedSummary] = useState('');
  const [flashcardsLoading, setFlashcardsLoading] = useState(false);
  const [showFlashcards, setShowFlashcards] = useState(false);

  useEffect(() => {
    fetchNotes();
  }, []);

  // If a note id is present in the query params, open it on load
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const id = params.get('id');
    if (id) {
      handleNoteClick(id);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function fetchNotes() {
    setIsLoading(true);
    const res = await fetch('/api/notes');
    const data = await res.json();
    setNotes(data.notes || []);
    setFilteredNotes(data.notes || []);
    // Collect unique subjects
    setSubjects(Array.from(new Set((data.notes || []).map((n: any) => n.subject || 'General'))));
    setIsLoading(false);
  }


  const handleSearch = async (query: string) => {
    if (!query) {
      setFilteredNotes(notes);
    } else {
      setFilteredNotes(notes.filter(note =>
        note.title.toLowerCase().includes(query.toLowerCase()) ||
        (note.refinedText?.toLowerCase().includes(query.toLowerCase()) || note.extractedText?.toLowerCase().includes(query.toLowerCase()))
      ));
    }
  };

  const handleFilter = (subject: string) => {
    if (!subject) {
      setFilteredNotes(notes);
    } else {
      setFilteredNotes(notes.filter(note => note.subject === subject));
    }
  };

  const handleNoteClick = async (noteId: string, autoSummarize = false) => {
    setIsLoading(true);
    const res = await fetch(`/api/notes?id=${noteId}`);
    const data = await res.json();
    setSelectedNote(data.note);
    setShowDetail(true);
    setIsLoading(false);

    // If note has no summary, auto-generate and persist it (no confirm)
    if (!data.note?.summary) {
      await runSummarize(data.note, { confirmIfExists: false });
    } else if (autoSummarize && data?.note) {
      // allow forcing summarize if requested (user-initiated)
      await runSummarize(data.note, { confirmIfExists: true });
    }

    // Show flashcards immediately if they exist
    if (data.note?.flashcards) {
      setShowFlashcards(true);
    }
  };

  const handleSummarize = async (noteId: string) => {
    // Open the detail view and auto-run summarize
    await handleNoteClick(noteId, false);
  };

  const deleteNote = async (noteId: string) => {
    const ok = window.confirm('Delete this note and all local files?');
    if (!ok) return;
    try {
      const res = await fetch(`/api/notes?id=${noteId}`, { method: 'DELETE' });
      const data = await res.json();
      if (data?.success) {
        // remove from lists
        setNotes(prev => prev.filter(n => n.id !== noteId));
        setFilteredNotes(prev => prev.filter(n => n.id !== noteId));
        if (selectedNote?.id === noteId) {
          setSelectedNote(null);
          setShowDetail(false);
        }
      }
    } catch (err) {
      console.error('Failed to delete note', err);
    }
  };

  type SummarizeOptions = { confirmIfExists?: boolean };
  const runSummarize = async (note: any, options: SummarizeOptions = { confirmIfExists: true }) => {
    try {
      setSummaryLoading(true);
      const noteText = note.refinedText || note.extractedText || '';
      if (note.summary && options.confirmIfExists) {
        const ok = window.confirm('A summary already exists. Overwrite it?');
        if (!ok) return;
      }

      const res = await fetch('/api/summarize', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: noteText }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Failed to summarize');

      const summary = data.summary;
      // persist summary to store (server will also write file)
      await fetch('/api/notes', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: note.id, data: { summary, editedBy: 'web' } }),
      });

      // update local selected note and timestamp
      setSelectedNote((prev: any) => ({ ...prev, summary, summaryGeneratedAt: new Date().toISOString() }));
    } catch (err) {
      console.error('Summarize failed', err);
    } finally {
      setSummaryLoading(false);
    }
  };

  const runFlashcards = async (note: any) => {
    try {
      setFlashcardsLoading(true);
      if (note.flashcards) {
        const ok = window.confirm('Flashcards/MCQs already exist for this note. Overwrite?');
        if (!ok) return;
      }
      const noteText = note.refinedText || note.extractedText || '';
      const res = await fetch('/api/flashcards', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: noteText }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Failed to generate flashcards');
      const flashcards = data.flashcards || data.text || '';
      // persist flashcards
      await fetch('/api/notes', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: note.id, data: { flashcards, generatedBy: 'web' } }),
      });
      setSelectedNote((prev: any) => ({ ...prev, flashcards }));
      setShowFlashcards(true);
    } catch (err) {
      console.error('Flashcards failed', err);
    } finally {
      setFlashcardsLoading(false);
    }
  };

  const saveEditedSummary = async (noteId: string) => {
    try {
      setSummaryLoading(true);
      await fetch('/api/notes', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: noteId, data: { summary: editedSummary } }),
      });
      setSelectedNote((prev: any) => ({ ...prev, summary: editedSummary, summaryGeneratedAt: new Date().toISOString() }));
      setEditingSummary(false);
    } catch (err) {
      console.error('Failed to save summary', err);
    } finally {
      setSummaryLoading(false);
    }
  };

  return (
    <main className="container mx-auto px-4 py-8">
      <div className="max-w-7xl mx-auto space-y-8">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Notes Library</h1>
          <p className="mt-2 text-gray-600">
            Browse and search through shared notes
          </p>
        </div>

        <SearchFilters
          onSearch={handleSearch}
          onFilter={handleFilter}
          subjects={subjects}
        />

        {isLoading ? (
          <div className="flex justify-center py-12">
            <div className="w-12 h-12 border-4 border-primary border-t-transparent rounded-full animate-spin" />
          </div>
        ) : showDetail && selectedNote ? (
          <div className="max-w-2xl mx-auto bg-white rounded-lg shadow p-6">
            <div className="flex items-center justify-between mb-4">
              <button className="text-primary hover:underline" onClick={() => setShowDetail(false)}>&larr; Back to Library</button>
              <a className="px-3 py-1 bg-gray-50 border rounded text-sm" href={selectedNote.fileUrl} target="_blank" rel="noreferrer">View Original</a>
            </div>
            <h2 className="text-2xl font-bold mb-2">{selectedNote.title}</h2>
            <div className="mb-2 text-sm text-gray-500">Subject: {selectedNote.subject} | Uploaded by: {selectedNote.uploadedBy} | Date: {selectedNote.date}</div>
            <div className="mb-4">
              <img src={selectedNote.localUrl || selectedNote.fileUrl} alt={selectedNote.title} className="max-h-48 rounded border mb-2" />
            </div>
            <div className="mb-4">
              <h3 className="font-semibold mb-1">Extracted/Refined Text:</h3>
              <div className="prose bg-gray-50 p-3 rounded max-w-none whitespace-pre-wrap">
                {selectedNote.refinedText || selectedNote.extractedText || <span className="text-gray-400">Text not available yet. Please check back later.</span>}
              </div>
              {/* Inline summary (generated in-place) */}
              <div className="mt-4">
                <h4 className="font-semibold mb-2">AI Summary</h4>
                {summaryLoading ? (
                  <div className="text-gray-500">Generating summary...</div>
                ) : (
                  <div>
                    {selectedNote.summary ? (
                      <div className="space-y-2">
                        <div className="prose bg-white p-3 rounded max-w-none whitespace-pre-wrap border">{selectedNote.summary}</div>
                        <div className="flex items-center gap-3 text-sm text-gray-500">
                          <span>Summary generated: {selectedNote.summaryGeneratedAt ? new Date(selectedNote.summaryGeneratedAt).toLocaleString() : '—'}</span>
                          <button
                            className="text-primary underline"
                            onClick={() => {
                              // open edit UI
                              setEditingSummary(true);
                              setEditedSummary(selectedNote.summary || '');
                            }}
                          >
                            Edit
                          </button>
                        </div>
                        {selectedNote.summaryHistory && selectedNote.summaryHistory.length > 0 && (
                          <div className="mt-2 text-sm text-gray-600">
                            <details>
                              <summary className="cursor-pointer">Edit history ({selectedNote.summaryHistory.length})</summary>
                              <ul className="mt-2 space-y-2 list-disc list-inside">
                                {selectedNote.summaryHistory.map((h: any, idx: number) => (
                                  <li key={idx} className="text-sm text-gray-700">
                                    <div className="font-medium">{h.editedBy || 'unknown'}</div>
                                    <div className="text-xs text-gray-500">{h.editedAt ? new Date(h.editedAt).toLocaleString() : ''}</div>
                                    <div className="mt-1 whitespace-pre-wrap">{h.text}</div>
                                  </li>
                                ))}
                              </ul>
                            </details>
                          </div>
                        )}
                      </div>
                    ) : (
                      <div>
                        <button
                          className="px-3 py-1 bg-primary text-white rounded"
                          onClick={() => runSummarize(selectedNote)}
                        >
                          Generate Summary
                        </button>
                      </div>
                    )}
                    {editingSummary && (
                      <div className="mt-3">
                        <textarea className="w-full border rounded p-2" rows={6} value={editedSummary} onChange={(e) => setEditedSummary(e.target.value)} />
                        <div className="flex gap-2 mt-2">
                          <button className="px-3 py-1 bg-primary text-white rounded" onClick={() => saveEditedSummary(selectedNote.id)}>Save</button>
                          <button className="px-3 py-1 border rounded" onClick={() => setEditingSummary(false)}>Cancel</button>
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
            <div className="flex gap-4 mt-4">
              
              <button className="px-4 py-2 bg-secondary text-white rounded hover:bg-secondary-dark" onClick={() => runSummarize(selectedNote)}>Summarize</button>
              <button className="px-4 py-2 bg-primary text-white rounded hover:bg-primary-dark" onClick={() => window.location.href = `/tutor?noteId=${selectedNote.id}`}>Ask Tutor</button>
              <button className="px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700" onClick={() => runFlashcards(selectedNote)}>{flashcardsLoading ? 'Generating...' : 'Flashcards/MCQ'}</button>
            </div>
            {/* Inline flashcards display */}
            {showFlashcards && selectedNote.flashcards && (
              <div className="mt-4">
                <h4 className="font-semibold mb-2">Flashcards / MCQs</h4>
                <div className="prose bg-white p-3 rounded max-w-none whitespace-pre-wrap border">{selectedNote.flashcards}</div>
              </div>
            )}
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredNotes.map((note) => (
              <NoteCard
                key={note.id}
                {...note}
                onSummarize={() => handleNoteClick(note.id, false)}
                onDelete={() => deleteNote(note.id)}
              />
            ))}
          </div>
        )}

        {!isLoading && !showDetail && filteredNotes.length === 0 && (
          <div className="text-center py-12">
            <p className="text-gray-500">No notes found</p>
          </div>
        )}
      </div>
    </main>
  );
}