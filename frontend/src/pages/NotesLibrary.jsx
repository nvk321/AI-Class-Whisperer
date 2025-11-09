import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";

export default function NotesLibrary() {
  const [notes, setNotes] = useState([]);
  const [query, setQuery] = useState("");
  const [filtered, setFiltered] = useState([]);

  useEffect(() => {
    fetch("/api/notes")
      .then((res) => res.json())
      .then(setNotes);
  }, []);

  useEffect(() => {
    setFiltered(
      notes.filter(
        (n) =>
          n.title.toLowerCase().includes(query.toLowerCase()) ||
          (n.subject &&
            n.subject.toLowerCase().includes(query.toLowerCase())) ||
          (n.uploader && n.uploader.toLowerCase().includes(query.toLowerCase()))
      )
    );
  }, [notes, query]);

  return (
    <section>
      <h2 className="text-2xl font-bold mb-4 text-indigo-700">Notes Library</h2>
      <input
        type="text"
        placeholder="Search by title, subject, or uploader..."
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        className="w-full border p-2 rounded mb-6"
      />
      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
        {filtered.map((note) => (
          <div
            key={note.id}
            className="bg-white rounded shadow p-4 flex flex-col"
          >
            <div className="flex-1">
              <div className="font-bold text-lg text-indigo-700 mb-1">
                {note.title}
              </div>
              <div className="text-sm text-gray-600 mb-2">{note.subject}</div>
              <div className="text-xs text-gray-400 mb-2">
                By {note.uploader || "Anonymous"}
              </div>
            </div>
            <Link
              to={`/summarizer/${note.id}`}
              className="mt-2 bg-violet-500 text-white px-3 py-1 rounded hover:bg-violet-600 text-center"
            >
              Summarize
            </Link>
          </div>
        ))}
      </div>
    </section>
  );
}
