import { NextRequest, NextResponse } from 'next/server';
import { callLlama } from '@/lib/llamaApi';

export async function POST(req: NextRequest) {
  try {
    const { question, context } = await req.json();
    if (!question || !context) {
      return NextResponse.json({ error: 'Missing question or context' }, { status: 400 });
    }
  const prompt = `You are an AI tutor. Use ONLY the following note text to answer the user's question. If the answer is present, provide a direct quote and a link to the relevant section (e.g., '#section' or highlight the phrase).\n\nNote Text:\n${context}\n\nQuestion: ${question}`;
    const result = await callLlama([
      { role: 'user', content: prompt }
    ]);
    return NextResponse.json({ answer: result });
  } catch (error) {
    return NextResponse.json({ error: 'Failed to get tutor response' }, { status: 500 });
  }
}
