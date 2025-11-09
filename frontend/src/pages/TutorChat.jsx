import React, { useState } from "react";

export default function TutorChat() {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);

  const sendMessage = async (e) => {
    e.preventDefault();
    if (!question.trim()) return;
    setLoading(true);
    setMessages((msgs) => [...msgs, { role: "user", content: question }]);
    try {
      const res = await fetch("/api/tutor", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      if (!res.ok) throw new Error("Failed to get answer");
      const data = await res.json();
      setMessages((msgs) => [
        ...msgs,
        { role: "assistant", content: data.answer },
      ]);
    } catch (err) {
      setMessages((msgs) => [
        ...msgs,
        { role: "assistant", content: "Error: " + err.message },
      ]);
    } finally {
      setLoading(false);
      setQuestion("");
    }
  };

  return (
    <section className="max-w-2xl mx-auto bg-white p-8 rounded shadow">
      <h2 className="text-2xl font-bold mb-4 text-indigo-700">Tutor Chat</h2>
      <form onSubmit={sendMessage} className="flex mb-4">
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask a question about your notes..."
          className="flex-1 border p-2 rounded-l"
          disabled={loading}
        />
        <button
          type="submit"
          className="bg-indigo-600 text-white px-4 py-2 rounded-r hover:bg-indigo-700"
          disabled={loading}
        >
          {loading ? "Asking..." : "Ask"}
        </button>
      </form>
      <div className="space-y-2">
        {messages.map((msg, i) => (
          <div
            key={i}
            className={msg.role === "user" ? "text-right" : "text-left"}
          >
            <span
              className={
                msg.role === "user"
                  ? "bg-indigo-100 text-indigo-700 px-3 py-1 rounded inline-block"
                  : "bg-violet-100 text-violet-700 px-3 py-1 rounded inline-block"
              }
            >
              {msg.content}
            </span>
          </div>
        ))}
      </div>
    </section>
  );
}
