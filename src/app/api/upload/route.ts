import { NextRequest, NextResponse } from 'next/server';

import { saveUploadedFile } from '@/utils/fileUpload';
import { v4 as uuidv4 } from 'uuid';
import { refineParsedText } from '@/lib/llm';
import { generateSummary } from '@/lib/llm';
import { addNote, updateNote } from '@/lib/noteStore';
import { ImageAnnotatorClient } from '@google-cloud/vision';
import { Storage } from '@google-cloud/storage';
import fs from 'fs';
import path from 'path';

export const config = {
  api: {
    bodyParser: false,
  },
};

export async function POST(req: NextRequest) {
  try {
    const formData = await req.formData();
  const file = formData.get('file') as File;
  const subject = (formData.get('subject') as string) || 'General';
  const topic = (formData.get('topic') as string) || '';
  const uploader = (formData.get('uploader') as string) || 'Anonymous';

    if (!file) {
      return NextResponse.json(
        { error: 'No file provided' },
        { status: 400 }
      );
    }


    // Save the uploaded file to GCS
    const saveResult = await saveUploadedFile(file);
    if (!saveResult.success || !saveResult.fileId || !saveResult.publicUrl) {
      return NextResponse.json(
        { error: saveResult.error || 'Failed to save file' },
        { status: 500 }
      );
    }

    // Add note metadata to in-memory store
    const noteId = saveResult.fileId;
    const noteMeta = {
      id: noteId,
      title: file.name,
      subject: subject || 'General',
      topic: topic || undefined,
      uploadedBy: uploader || 'Anonymous',
      date: new Date().toISOString().slice(0, 10),
      fileUrl: saveResult.publicUrl,
      localUrl: (saveResult as any).localUrl,
      localPath: (saveResult as any).localPath,
    };
    addNote(noteMeta);

    // Start Google Vision async batch annotation
    const visionClient = new ImageAnnotatorClient();
    const [operation] = await visionClient.asyncBatchAnnotateFiles({
      requests: [
        {
          inputConfig: {
            gcsSource: { uri: `gs://${process.env.GOOGLE_CLOUD_BUCKET}/${saveResult.filePath}` },
            mimeType: file.type,
          },
          features: [{ type: 'DOCUMENT_TEXT_DETECTION' }],
          outputConfig: {
            gcsDestination: { uri: `gs://${process.env.GOOGLE_CLOUD_BUCKET}/ocr-results/${noteId}/` },
          },
        },
      ],
    });

    // Wait for operation to complete (in production consider webhooks or background workers)
    await operation.promise();

    // Read OCR output files from GCS and extract text
    try {
      const storage = new Storage({ keyFilename: process.env.GOOGLE_APPLICATION_CREDENTIALS });
      const bucket = storage.bucket(process.env.GOOGLE_CLOUD_BUCKET || '');
      const prefix = `ocr-results/${noteId}/`;
      const [files] = await bucket.getFiles({ prefix });

      let extractedText = '';
      for (const f of files) {
        const [contents] = await f.download();
        try {
          const json = JSON.parse(contents.toString('utf-8'));
          const responses = json.responses || [];
          for (const r of responses) {
            if (r.fullTextAnnotation && r.fullTextAnnotation.text) {
              extractedText += r.fullTextAnnotation.text + '\n';
            } else if (r.textAnnotations && r.textAnnotations[0] && r.textAnnotations[0].description) {
              extractedText += r.textAnnotations[0].description + '\n';
            }
          }
        } catch (err) {
          console.error('Failed to parse OCR JSON file', f.name, err);
        }
      }

      if (extractedText) {
        // Save extracted text to persistent store
        updateNote(noteId, { extractedText });

        // also persist extracted text to disk under notes/<id>/
        try {
          const noteDir = path.join(process.cwd(), 'notes', noteId);
          if (!fs.existsSync(noteDir)) fs.mkdirSync(noteDir, { recursive: true });
          const extractedPath = path.join(noteDir, 'extracted.txt');
          fs.writeFileSync(extractedPath, extractedText, 'utf-8');
          updateNote(noteId, { extractedFilePath: extractedPath });
        } catch (diskErr) {
          console.warn('Failed to write extracted text to disk', diskErr);
        }

        // Refine using LLaMA
        try {
          const refined = await refineParsedText(extractedText);
          if (refined && refined.text) {
            updateNote(noteId, { refinedText: refined.text });

            // persist refined text to disk
            try {
              const noteDir = path.join(process.cwd(), 'notes', noteId);
              if (!fs.existsSync(noteDir)) fs.mkdirSync(noteDir, { recursive: true });
              const refinedPath = path.join(noteDir, 'refined.txt');
              fs.writeFileSync(refinedPath, refined.text, 'utf-8');
              updateNote(noteId, { refinedFilePath: refinedPath });
            } catch (diskErr) {
              console.warn('Failed to write refined text to disk', diskErr);
            }
                // generate and persist summary as well
                try {
                  const summaryResult = await generateSummary(refined.text);
                  const summaryText = summaryResult?.text || '';
                  updateNote(noteId, { summary: summaryText });
                  try {
                    const noteDir2 = path.join(process.cwd(), 'notes', noteId);
                    const summaryPath = path.join(noteDir2, 'summary.txt');
                    fs.writeFileSync(summaryPath, summaryText, 'utf-8');
                    updateNote(noteId, { summaryFilePath: summaryPath, summaryGeneratedAt: new Date().toISOString() });
                  } catch (wErr) {
                    console.warn('Failed to write summary to disk', wErr);
                    updateNote(noteId, { summaryGeneratedAt: new Date().toISOString() });
                  }
                  const updatedNote = { ...noteMeta, extractedText, refinedText: refined.text, summary: summaryText, summaryGeneratedAt: new Date().toISOString() };
                  return NextResponse.json({ success: true, note: updatedNote });
                } catch (sumErr) {
                  console.warn('Summary generation failed', sumErr);
                  const updatedNote = { ...noteMeta, extractedText, refinedText: refined.text };
                  return NextResponse.json({ success: true, note: updatedNote });
                }
          }
        } catch (refineErr) {
          console.error('Refinement failed', refineErr);
        }
        const updatedNote = { ...noteMeta, extractedText };
        return NextResponse.json({ success: true, note: updatedNote });
      }
    } catch (gcsErr) {
      console.error('Error reading OCR output from GCS', gcsErr);
    }

    // If we couldn't read results, respond saying processing finished but no text available
    return NextResponse.json({ success: true, note: noteMeta, message: 'OCR completed but no text extracted yet.' });

  } catch (error) {
    console.error('Upload processing error:', error);
    return NextResponse.json(
      { error: 'Failed to process upload' },
      { status: 500 }
    );
  }
}