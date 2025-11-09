import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";

export default function Summarizer() {
  const { id } = useParams();
  const [summary, setSummary] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    setLoading(true);
    fetch(`/api/summarize/${id}`)
      .then((res) => {
        if (!res.ok) throw new Error("Failed to summarize");
        return res.json();
      })
      .then((data) => setSummary(data.summary))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [id]);

  return (
    <section className="max-w-2xl mx-auto bg-white p-8 rounded shadow">
      <h2 className="text-2xl font-bold mb-4 text-violet-700">
        Exam-Ready Summary
      </h2>
      {loading && <div>Summarizing...</div>}
      {error && <div className="text-red-600">{error}</div>}
      {summary && (
        <pre className="bg-gray-100 p-4 rounded text-sm whitespace-pre-wrap">
          {summary}
        </pre>
      )}
    </section>
  );
}
