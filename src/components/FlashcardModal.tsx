import { useState } from 'react';

interface FlashcardModalProps {
  open: boolean;
  onClose: () => void;
  noteText: string;
}

export default function FlashcardModal({ open, onClose, noteText }: FlashcardModalProps) {
  const [flashcards, setFlashcards] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleGenerate = async () => {
    setLoading(true);
    setError('');
    setFlashcards('');
    try {
      const res = await fetch('/api/flashcards', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: noteText }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Failed to generate flashcards/MCQs');
      setFlashcards(data.flashcards);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30">
      <div className="bg-white rounded-lg shadow-lg max-w-lg w-full p-6 relative">
        <button
          className="absolute top-2 right-2 text-gray-400 hover:text-gray-600"
          onClick={onClose}
        >
          ×
        </button>
        <h2 className="text-xl font-bold mb-4">Flashcards & MCQs</h2>
        {loading ? (
          <div className="flex items-center justify-center py-8">
            <div className="w-8 h-8 border-4 border-primary border-t-transparent rounded-full animate-spin" />
            <span className="ml-4 text-gray-500">Generating...</span>
          </div>
        ) : flashcards ? (
          <div className="prose max-w-none whitespace-pre-wrap bg-gray-50 p-4 rounded">
            {flashcards}
          </div>
        ) : error ? (
          <div className="text-red-500">{error}</div>
        ) : (
          <button
            className="px-4 py-2 bg-primary text-white rounded hover:bg-primary-dark"
            onClick={handleGenerate}
          >
            Generate Flashcards & MCQs
          </button>
        )}
      </div>
    </div>
  );
}
