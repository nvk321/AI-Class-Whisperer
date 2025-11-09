import { NextRequest, NextResponse } from 'next/server';
import { callLlama } from '@/lib/llamaApi';

export async function POST(req: NextRequest) {
  try {
    const { text } = await req.json();
    if (!text) {
      return NextResponse.json({ error: 'No text provided' }, { status: 400 });
    }
    const prompt = `Summarize the following notes in a teacher-style, exam-ready summary:\n\n${text}`;
    const result = await callLlama([
      { role: 'user', content: prompt }
    ]);
    return NextResponse.json({ summary: result });
  } catch (error) {
    return NextResponse.json({ error: 'Failed to summarize notes' }, { status: 500 });
  }
}
