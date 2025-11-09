import React from "react";

export default function Home() {
  return (
    <div className="container">
      <div className="hero">
        <div className="hero-left">
          <h1 className="hero-title">AI Class Whisperer</h1>
          <p className="hero-sub">Upload. Learn. Share. Smarter.</p>
          <div className="cta">
            <a href="/upload" className="btn btn-primary">
              Upload Notes
            </a>
            <a href="/tutor" className="btn btn-ghost">
              Try the Tutor
            </a>
          </div>
        </div>
        <div className="hero-right">
          <img
            src="/note-illustration.svg"
            alt="notes"
            style={{ maxWidth: 360, borderRadius: 12 }}
          />
        </div>
      </div>

      <section style={{ marginTop: 18 }}>
        <h2 style={{ marginBottom: 12, color: "#374151" }}>How it works</h2>
        <div className="grid">
          <div className="card">
            <h3>Upload</h3>
            <div className="meta">PDF or image - handwritten or typed</div>
          </div>
          <div className="card">
            <h3>Extract</h3>
            <div className="meta">
              OCR with Google Vision (cloud) or local fallback
            </div>
          </div>
          <div className="card">
            <h3>Summarize & Tutor</h3>
            <div className="meta">
              One-click summaries and interactive tutor across notes
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
