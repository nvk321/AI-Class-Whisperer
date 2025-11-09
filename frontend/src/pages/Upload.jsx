import React, { useState } from "react";

export default function Upload() {
  const [file, setFile] = useState(null);
  const [title, setTitle] = useState("");
  const [subject, setSubject] = useState("");
  const [uploader, setUploader] = useState("");
  const [isHandwritten, setIsHandwritten] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (!file || !title) return setError("Title and file required.");
    const formData = new FormData();
    formData.append("file", file);
    formData.append("title", title);
    formData.append("subject", subject);
    formData.append("uploader", uploader);
    formData.append("is_handwritten", isHandwritten ? "true" : "false");
    setLoading(true);
    setResult(null);
    try {
      const resp = await fetch("/api/upload", {
        method: "POST",
        body: formData,
      });
      if (!resp.ok) {
        const j = await resp.json().catch(() => null);
        throw new Error((j && j.detail) || `Upload failed (${resp.status})`);
      }
      const data = await resp.json();
      setResult(data);
    } catch (err) {
      setError(String(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container">
      <div className="card">
        <h2 style={{ marginBottom: 8 }} className="hero-title">
          Upload Notes
        </h2>
        <form onSubmit={handleSubmit}>
          <div className="upload-area">
            <div className="muted">
              Drop a PDF or image here, or choose a file
            </div>
            <input
              className="file-input"
              type="file"
              accept="application/pdf,image/*"
              onChange={(e) => setFile(e.target.files && e.target.files[0])}
            />
          </div>

          <input
            placeholder="Title"
            className="small"
            style={{ width: "100%", padding: 8, marginTop: 10 }}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            required
          />
          <input
            placeholder="Subject (optional)"
            className="small"
            style={{ width: "100%", padding: 8, marginTop: 8 }}
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
          />
          <input
            placeholder="Uploader name (optional)"
            className="small"
            style={{ width: "100%", padding: 8, marginTop: 8 }}
            value={uploader}
            onChange={(e) => setUploader(e.target.value)}
          />

          <label
            style={{ display: "block", marginTop: 8 }}
            className="small muted"
          >
            <input
              type="checkbox"
              checked={isHandwritten}
              onChange={(e) => setIsHandwritten(e.target.checked)}
            />{" "}
            Handwritten — enable LLM refinement
          </label>

          <div style={{ marginTop: 12 }}>
            <button
              className="btn btn-primary"
              type="submit"
              disabled={loading}
            >
              {loading ? "Processing..." : "Upload & Extract"}
            </button>
            <span style={{ marginLeft: 12 }} className="muted small">
              Note: Google Vision may be used if configured.
            </span>
          </div>
        </form>
      </div>

      {error && (
        <div style={{ marginTop: 12 }} className="card">
          <div style={{ color: "#b91c1c" }}>{error}</div>
        </div>
      )}

      {result && (
        <div style={{ marginTop: 12 }} className="card">
          <h3>OCR Result</h3>
          <div className="meta">Method: {result.ocr_method}</div>
          <div style={{ marginTop: 8 }} className="preview">
            {result.refined_text || result.text || "No text"}
          </div>
        </div>
      )}
    </div>
  );
}
