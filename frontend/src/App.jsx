import React from "react";
import { BrowserRouter as Router, Routes, Route, Link } from "react-router-dom";
import Home from "./pages/Home";
import Upload from "./pages/Upload";
import NotesLibrary from "./pages/NotesLibrary";
import Summarizer from "./pages/Summarizer";
import TutorChat from "./pages/TutorChat";
import About from "./pages/About";
import "../index.css";

function App() {
  return (
    <Router>
      <div className="min-h-screen bg-gray-50 font-sans">
        <nav className="bg-white shadow p-4 flex justify-between items-center">
          <div className="text-2xl font-bold text-indigo-700">
            AI Class Whisperer
          </div>
          <div className="space-x-4">
            <Link to="/" className="hover:text-indigo-600">
              Home
            </Link>
            <Link to="/upload" className="hover:text-indigo-600">
              Upload
            </Link>
            <Link to="/notes" className="hover:text-indigo-600">
              Notes Library
            </Link>
            <Link to="/tutor" className="hover:text-indigo-600">
              Tutor Chat
            </Link>
            <Link to="/about" className="hover:text-indigo-600">
              About
            </Link>
          </div>
        </nav>
        <main className="p-4 max-w-5xl mx-auto">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/upload" element={<Upload />} />
            <Route path="/notes" element={<NotesLibrary />} />
            <Route path="/summarizer/:id" element={<Summarizer />} />
            <Route path="/tutor" element={<TutorChat />} />
            <Route path="/about" element={<About />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
