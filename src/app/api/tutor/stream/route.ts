import { NextRequest, NextResponse } from 'next/server';
import { callLlama } from '@/lib/llamaApi';

// This endpoint streams the assistant answer in small chunks so the UI can render progressively.
export async function POST(req: NextRequest) {
  try {
    const { question, context } = await req.json();
    if (!question) {
      return NextResponse.json({ error: 'Missing question' }, { status: 400 });
    }

    const promptParts: string[] = ['You are an AI tutor. Provide a helpful, concise answer.'];
    if (context) {
      promptParts.push('Use ONLY the following note text when relevant:');
      promptParts.push(context);
    }
    promptParts.push(`Question: ${question}`);
    const prompt = promptParts.join('\n\n');

    // Call LLaMA (full response)
    const result = await callLlama([
      { role: 'user', content: prompt }
    ]);

    // Stream the result in small chunks
    const encoder = new TextEncoder();
    const stream = new ReadableStream({
      start(controller) {
        const text = String(result || '');
        const chunkSize = 120; // chars per chunk
        let i = 0;
        function pushNext() {
          if (i >= text.length) {
            controller.close();
            return;
          }
          const chunk = text.slice(i, i + chunkSize);
          controller.enqueue(encoder.encode(chunk));
          i += chunkSize;
          // small delay to allow UI to render progressively
          setTimeout(pushNext, 20);
        }
        pushNext();
      }
    });

    return new NextResponse(stream, {
      headers: { 'Content-Type': 'text/plain; charset=utf-8' }
    });
  } catch (err) {
    console.error('STREAM /api/tutor error', err);
    return NextResponse.json({ error: 'Failed to get tutor response' }, { status: 500 });
  }
}
