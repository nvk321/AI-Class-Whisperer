"use client";
import { useState } from 'react';
import FileUploadZone from '@/components/FileUploadZone';
import ProcessingStatus from '@/components/ProcessingStatus';

export default function UploadPage() {
  const [isUploading, setIsUploading] = useState(false);
  const [status, setStatus] = useState<'idle' | 'processing' | 'complete' | 'error'>('idle');
  const [processedText, setProcessedText] = useState<string>('');
  const [error, setError] = useState<string>('');

  const [subject, setSubject] = useState('General');
  const [topic, setTopic] = useState('');
  const [uploaderName, setUploaderName] = useState('Anonymous');

  const handleFileUpload = async (file: File) => {
    try {
      setIsUploading(true);
      setStatus('processing');
      setError('');

      const formData = new FormData();
      formData.append('file', file);
      formData.append('subject', subject);
      formData.append('topic', topic);
      formData.append('uploader', uploaderName);

      const response = await fetch('/api/upload', {
        method: 'POST',
        body: formData,
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || 'Failed to process file');
      }

  // If API returned note metadata, poll for extracted/refined text
      const noteId = result.note?.id || result.fileId;
      if (noteId) {
        // Poll the notes API until extractedText or refinedText is available (timeout 60s)
        const start = Date.now();
        const timeout = 60 * 1000;
        let finalText = '';
        while (Date.now() - start < timeout) {
          const sres = await fetch(`/api/notes?id=${noteId}`);
          const sdata = await sres.json();
          const note = sdata.note;
          if (note?.refinedText) {
            finalText = note.refinedText;
            break;
          }
          if (note?.extractedText) {
            finalText = note.extractedText;
            // keep looping to see if refinement appears
          }
          if (finalText) break;
          await new Promise(r => setTimeout(r, 2000));
        }
        if (finalText) {
          setProcessedText(finalText);
          setStatus('complete');
          // redirect to library note detail
          window.location.href = `/library?id=${noteId}`;
          return;
        } else {
          setStatus('error');
          setError('Extraction timed out. Check note later in library.');
          // still redirect to library detail so user can see note and pending status
          window.location.href = `/library?id=${noteId}`;
          return;
        }
      } else {
        setStatus('error');
        setError('Upload succeeded but no note id returned');
      }
    } catch (err) {
      setStatus('error');
      setError(err instanceof Error ? err.message : 'An unexpected error occurred');
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <main className="container mx-auto px-4 py-8">
      <div className="max-w-3xl mx-auto space-y-8">
        <div className="text-center">
          <h1 className="text-3xl font-bold text-gray-900">Upload Notes</h1>
          <p className="mt-2 text-gray-600">
            Upload your handwritten or typed notes for AI-powered text extraction
          </p>
        </div>

        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <input className="border rounded px-3 py-2" placeholder="Subject (e.g. Physics)" value={subject} onChange={e => setSubject(e.target.value)} />
            <input className="border rounded px-3 py-2" placeholder="Topic (e.g. Quantum Mechanics)" value={topic} onChange={e => setTopic(e.target.value)} />
            <input className="border rounded px-3 py-2" placeholder="Uploader name" value={uploaderName} onChange={e => setUploaderName(e.target.value)} />
          </div>

          <FileUploadZone
            onFileSelect={handleFileUpload}
            isUploading={isUploading}
          />
        </div>

        <ProcessingStatus
          status={status}
          text={processedText}
          error={error}
        />
      </div>
    </main>
  );
}