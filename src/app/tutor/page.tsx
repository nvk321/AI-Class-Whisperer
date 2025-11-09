'use client';

import { useState, useEffect } from 'react';

export default function TutorPage() {
  const [question, setQuestion] = useState('');
  const [context, setContext] = useState(''); // Will be loaded from selected note if provided
  const [answer, setAnswer] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [notesList, setNotesList] = useState<any[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [sideNote, setSideNote] = useState<any | null>(null);
  const [showSidePanel, setShowSidePanel] = useState(false);
  const [messages, setMessages] = useState<Array<{role: string; text: string; time?: string}>>([]);
  const [chatId, setChatId] = useState<string | null>(null);
  const [chatList, setChatList] = useState<any[]>([]);
  const [useContext, setUseContext] = useState<boolean>(true);

  useEffect(() => {
    // If noteId provided in URL, load note and prefill context
    try {
      const params = new URLSearchParams(window.location.search);
      const noteId = params.get('noteId') || params.get('id');
      if (noteId) {
        (async () => {
          const res = await fetch(`/api/notes?id=${noteId}`);
          const data = await res.json();
          if (data?.note) {
            const note = data.note;
            setContext(note.refinedText || note.extractedText || '');
            // set a small current note panel
            setCurrentNote({ id: note.id, title: note.title });
          }
        })();
      } else {
        // load available notes for selection
        (async () => {
          try {
            const res = await fetch('/api/notes');
            const data = await res.json();
            setNotesList(data.notes || []);
          } catch (err) {
            // ignore
          }
        })();
      }
    } catch (err) {
      // ignore
    }
    // load chats list for sidebar
    fetchChatsList();
  }, []);

  const [currentNote, setCurrentNote] = useState<{ id: string; title: string } | null>(null);

  const handleAsk = async () => {
    setLoading(true);
    setError('');
    setAnswer('');
    try {
      // add user message
      const userMsg = { role: 'user', text: question, time: new Date().toISOString() };
      const updated = [...messages, userMsg];
      // add assistant placeholder
      const assistantPlaceholder = { role: 'assistant', text: '', time: new Date().toISOString() };
      const updatedWithPlaceholder = [...updated, assistantPlaceholder];
      setMessages(updatedWithPlaceholder);

      // call streaming tutor endpoint
      const streamRes = await fetch('/api/tutor/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question, context: useContext ? context : undefined }),
      });
      if (!streamRes.ok) {
        const err = await streamRes.json().catch(() => ({}));
        throw new Error(err?.error || 'Failed to get answer');
      }

      const reader = streamRes.body?.getReader();
      if (!reader) throw new Error('No stream available');

      const decoder = new TextDecoder();
      let done = false;
      let assistantText = '';
      const assistantIndex = updatedWithPlaceholder.length - 1;

      while (!done) {
        const { value, done: rDone } = await reader.read();
        if (value) {
          assistantText += decoder.decode(value);
          // progressively update the last assistant message
          setMessages(prev => {
            const copy = prev.slice();
            if (copy[assistantIndex]) copy[assistantIndex] = { ...copy[assistantIndex], text: assistantText };
            return copy;
          });
          setAnswer(assistantText);
        }
        done = rDone;
      }

      // persist chat once complete
      try {
        const fullMessages = [...updated, { role: 'assistant', text: assistantText, time: new Date().toISOString() }];
        const firstUser = fullMessages.find(m => m.role === 'user')?.text || new Date().toISOString();
        const rawTitle = String(firstUser || new Date().toISOString());
        const title = rawTitle.length > 60 ? rawTitle.slice(0, 57) + '...' : rawTitle;
        const payload: any = { chatId, messages: fullMessages, title };
        if (useContext) {
          payload.context = context;
          payload.noteId = currentNote?.id || null;
          payload.noteTitle = currentNote?.title || null;
        }
        const saveRes = await fetch('/api/chats', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });
        const saveData = await saveRes.json();
        if (saveData?.chatId) setChatId(saveData.chatId);
        fetchChatsList();
      } catch (saveErr) {
        console.warn('Failed to save chat', saveErr);
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const fetchChatsList = async () => {
    try {
      const res = await fetch('/api/chats?list=true');
      const data = await res.json();
      // normalize title for display: if title is ISO date, format it; otherwise show truncated title
      const list = (data.chats || []).map((c: any) => {
        let displayTitle = c.title || '';
        const isoRe = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}/;
        if (!displayTitle) displayTitle = new Date(c.updatedAt).toLocaleString();
        else if (isoRe.test(displayTitle)) displayTitle = new Date(displayTitle).toLocaleString();
        else if (displayTitle.length > 50) displayTitle = displayTitle.slice(0, 47) + '...';
        return { ...c, displayTitle };
      });
      setChatList(list);
    } catch (err) {
      // ignore
    }
  };

  const loadChat = async (id: string) => {
    try {
      const res = await fetch(`/api/chats?chatId=${id}`);
      const data = await res.json();
      if (data?.chat) {
        setChatId(id);
        setMessages(data.chat.messages || []);
        // set useContext depending on whether the saved chat had context/note
        setUseContext(Boolean(data.chat.noteId || data.chat.context));
        // If chat was saved with a noteId, try to load that note as context
        if (data.chat.noteId) {
          try {
            const nr = await fetch(`/api/notes?id=${data.chat.noteId}`);
            const nd = await nr.json();
            if (nd?.note) {
              setContext(nd.note.refinedText || nd.note.extractedText || '');
              setCurrentNote({ id: nd.note.id, title: nd.note.title });
            }
          } catch (e) {
            // fallback to stored context if present
            if (data.chat.context) setContext(data.chat.context);
          }
        } else if (data.chat.context) {
          setContext(data.chat.context);
        }
      }
    } catch (err) {
      console.error('Failed to load chat', err);
    }
  };

  const deleteChat = async (id: string) => {
    try {
      const res = await fetch(`/api/chats?chatId=${id}`, { method: 'DELETE' });
      const data = await res.json();
      if (data?.success) {
        setChatList(prev => prev.filter(c => c.id !== id));
        if (chatId === id) {
          setChatId(null);
          setMessages([]);
        }
      }
    } catch (err) {
      console.error('Failed to delete chat', err);
    }
  };

    const renameChatPrompt = async (id: string) => {
      try {
        const res = await fetch(`/api/chats?chatId=${id}`);
        const data = await res.json();
        if (!data?.chat) return;
        const current = data.chat.title || '';
        const newTitle = window.prompt('Rename chat', current) || '';
        if (!newTitle) return;
        // save by re-posting messages with same chatId and new title
        const payload: any = { chatId: id, messages: data.chat.messages || [], title: newTitle };
        if (data.chat.noteId) payload.noteId = data.chat.noteId;
        if (data.chat.context) payload.context = data.chat.context;
        if (data.chat.noteTitle) payload.noteTitle = data.chat.noteTitle;
        await fetch('/api/chats', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
        fetchChatsList();
      } catch (err) {
        console.error('Rename failed', err);
      }
    };

    const saveAsNew = async (id: string) => {
      try {
        const res = await fetch(`/api/chats?chatId=${id}`);
        const data = await res.json();
        if (!data?.chat) return;
        const payload: any = { messages: data.chat.messages || [], title: (data.chat.title || '') + ' (copy)' };
        if (data.chat.noteId) payload.noteId = data.chat.noteId;
        if (data.chat.context) payload.context = data.chat.context;
        if (data.chat.noteTitle) payload.noteTitle = data.chat.noteTitle;
        const saveRes = await fetch('/api/chats', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
        const saveData = await saveRes.json();
        if (saveData?.chatId) {
          fetchChatsList();
        }
      } catch (err) {
        console.error('Save as new failed', err);
      }
    };

  const toggleSelect = (id: string) => {
    setSelectedIds(prev => prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]);
  };

  const useSelectedNotes = async () => {
    if (selectedIds.length === 0) return;
    // build context from selected notes
    const selected = notesList.filter(n => selectedIds.includes(n.id));
    const combined = selected.map(n => `--- ${n.title} ---\n${n.refinedText || n.extractedText || ''}`).join('\n\n');
    setContext(combined);
    // set header to show multiple notes
    setCurrentNote(null);
    setShowSidePanel(false);
  };

  const openSideNote = async (id: string) => {
    try {
      const res = await fetch(`/api/notes?id=${id}`);
      const data = await res.json();
      setSideNote(data.note);
      setShowSidePanel(true);
    } catch (err) {
      console.error('Failed to load note', err);
    }
  };

  return (
    <main className="container mx-auto px-4 py-8">
      <div className="max-w-2xl mx-auto space-y-8">
        <div className="text-center">
          <h1 className="text-3xl font-bold text-gray-900">Whisperer</h1>
          <p className="mt-2 text-gray-600">
            Ask questions about the selected note and get AI-powered answers with links to the note.
          </p>
          {/* show selected notes when multiple chosen */}
          {selectedIds.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-2 justify-center">
              {selectedIds.map(id => {
                const n = notesList.find(x => x.id === id);
                return (
                  <span key={id} className="px-2 py-1 bg-gray-100 rounded text-sm border">{n ? n.title : id}</span>
                );
              })}
            </div>
          )}
        </div>
        <div className="space-y-4">
          {/* If no single note selected, show note selector */}
          {!currentNote && notesList.length > 0 && (
            <div className="bg-white border rounded p-4">
              <h3 className="font-semibold mb-2">Select notes to use as context</h3>
              <div className="max-h-48 overflow-auto space-y-2 mb-3">
                {notesList.map(n => (
                  <div key={n.id} className="flex items-center justify-between">
                    <label className="flex items-center gap-2">
                      <input type="checkbox" checked={selectedIds.includes(n.id)} onChange={() => toggleSelect(n.id)} />
                      <span className="text-sm">{n.title} <span className="text-gray-400 text-xs">({n.subject})</span></span>
                    </label>
                    <div className="flex items-center gap-2">
                      <button className="text-sm text-primary underline" onClick={() => openSideNote(n.id)}>View</button>
                    </div>
                  </div>
                ))}
              </div>
              <div className="flex gap-2">
                <button className="px-3 py-1 bg-primary text-white rounded" onClick={useSelectedNotes}>Use selected notes</button>
                <button className="px-3 py-1 border rounded" onClick={() => { setSelectedIds([]); }}>Clear</button>
              </div>
            </div>
          )}
          {currentNote && (
            <div className="p-3 bg-gray-50 rounded border text-sm">
              <strong>Using note:</strong> <a className="text-primary hover:underline" href={`/library?id=${currentNote.id}`}>{currentNote.title}</a>
            </div>
          )}
          <div className="flex gap-4">
            <div className="flex-1">
              <textarea
            className="w-full border rounded-lg p-3 focus:outline-none focus:ring-2 focus:ring-primary/50"
            rows={6}
            placeholder="Note context (auto-filled if you opened Whisperer from a note)..."
            value={context}
            onChange={e => setContext(e.target.value)}
          />
            </div>
            <div className="w-80">
              <div className="bg-white border rounded p-3 mb-3">
                <div className="flex items-center justify-between">
                  <h4 className="text-sm font-semibold">Chats</h4>
                  <button className="text-sm text-primary" onClick={fetchChatsList}>Refresh</button>
                </div>
                <div className="mt-2 max-h-96 overflow-auto space-y-2">
                  {chatList.map(c => (
                    <div key={c.id} className="flex flex-col gap-1 p-2 bg-white rounded border">
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex-1 min-w-0 pr-2">
                          <button type="button" className="block w-full text-left text-sm font-medium truncate overflow-hidden" onClick={() => loadChat(c.id)}>{c.displayTitle || c.id}</button>
                          {c.noteTitle ? (
                            <div className="text-xs text-gray-500 truncate">{c.noteTitle}</div>
                          ) : c.noteId ? (
                            <div className="text-xs text-gray-500">(note)</div>
                          ) : null}
                        </div>
                        <div className="flex items-center gap-2 whitespace-nowrap">
                          <div className="text-xs text-gray-400">{c.updatedAt ? new Date(c.updatedAt).toLocaleString() : ''}</div>
                          <button type="button" className="text-xs text-blue-600" onClick={async (e) => { e.stopPropagation(); await renameChatPrompt(c.id); }}>Rename</button>
                          <button type="button" className="text-xs text-green-600" onClick={async (e) => { e.stopPropagation(); await saveAsNew(c.id); }}>Save as new</button>
                          <button type="button" className="text-xs text-red-500" onClick={async (e) => { e.stopPropagation(); if (confirm('Delete chat?')) await deleteChat(c.id); }}>Del</button>
                        </div>
                      </div>
                      {c.preview && (
                        <div className="text-xs text-gray-600 mt-1 max-h-12 overflow-hidden text-ellipsis">
                          {c.preview}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
                <div className="mt-2">
                  <button className="px-2 py-1 bg-primary text-white rounded text-sm" onClick={() => { setMessages([]); setChatId(null); }}>New Chat</button>
                </div>
              </div>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <label className="inline-flex items-center gap-2 text-sm">
              <input type="checkbox" checked={useContext} onChange={e => setUseContext(e.target.checked)} />
              <span>Use note context</span>
            </label>
            <input
              className="flex-1 border rounded-lg p-3 focus:outline-none focus:ring-2 focus:ring-primary/50"
              type="text"
              placeholder={useContext ? 'Ask a question about the note...' : 'Ask a standalone question (no note context)'}
              value={question}
              onChange={e => setQuestion(e.target.value)}
              onKeyDown={e => { if (e.key === 'Enter') handleAsk(); }}
            />
          </div>
          <button
            className="px-4 py-2 bg-primary text-white rounded hover:bg-primary-dark w-full"
            onClick={handleAsk}
            disabled={loading || !question}
          >
            {loading ? 'Thinking...' : 'Ask Whisperer'}
          </button>
        </div>
        {answer && (
          <div className="bg-gray-50 p-4 rounded-lg shadow-sm mt-4">
            <h3 className="font-semibold mb-2">Whisperer Answer:</h3>
            <div className="prose max-w-none whitespace-pre-wrap">{answer}</div>
          </div>
        )}
        {messages.length > 0 && (
          <div className="mt-4 space-y-3">
            <h4 className="text-sm font-semibold">Conversation</h4>
            <div className="space-y-2">
              {messages.map((m, idx) => (
                <div key={idx} className={`p-3 rounded-lg max-w-[90%] ${m.role === 'user' ? 'bg-primary/10 self-end ml-auto' : 'bg-gray-100'}`}>
                  <div className="text-sm whitespace-pre-wrap">{m.text}</div>
                  <div className="text-xs text-gray-400 mt-1">{m.time ? new Date(m.time).toLocaleString() : ''}</div>
                </div>
              ))}
            </div>
          </div>
        )}
        {error && (
          <div className="text-red-500 mt-2">{error}</div>
        )}
        {showSidePanel && sideNote && (
          <div className="fixed right-0 top-0 h-full w-96 bg-white shadow-lg border-l p-4 z-50">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="font-semibold">{sideNote.title}</h3>
                <div className="text-sm text-gray-500">{sideNote.subject} • {sideNote.uploadedBy} • {sideNote.date}</div>
              </div>
              <div>
                <button className="text-sm text-gray-500" onClick={() => setShowSidePanel(false)}>Close</button>
              </div>
            </div>
            <div className="mt-3 prose max-w-none whitespace-pre-wrap overflow-auto h-[70vh]">
              {sideNote.refinedText || sideNote.extractedText || 'No text available.'}
            </div>
            <div className="mt-3">
              <a className="text-primary underline text-sm" href={`/library?id=${sideNote.id}`}>Open in Library</a>
            </div>
          </div>
        )}
      </div>
    </main>
  );
}
