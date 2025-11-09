import React from "react";

export default function About() {
  return (
    <section className="max-w-2xl mx-auto bg-white p-8 rounded shadow">
      <h2 className="text-2xl font-bold mb-4 text-indigo-700">
        About AI Class Whisperer
      </h2>
      <p className="mb-4">
        AI Class Whisperer is a collaborative note-sharing platform for
        students. Upload handwritten or typed notes, extract text using OCR +
        AI, and share, browse, and summarize them. Built with FastAPI, React,
        and the latest AI tools.
      </p>
      <h3 className="text-lg font-semibold mb-2">Contact & Feedback</h3>
      <form className="space-y-2">
        <input
          type="email"
          placeholder="Your email (optional)"
          className="w-full border p-2 rounded"
        />
        <textarea
          placeholder="Your feedback..."
          className="w-full border p-2 rounded"
          rows={4}
        ></textarea>
        <button
          type="submit"
          className="bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700"
        >
          Send Feedback
        </button>
      </form>
    </section>
  );
}
