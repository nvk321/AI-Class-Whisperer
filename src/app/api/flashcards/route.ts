import { NextRequest, NextResponse } from 'next/server';
import { callLlama } from '@/lib/llamaApi';

export async function POST(req: NextRequest) {
  try {
    const { text } = await req.json();
    if (!text) {
      return NextResponse.json({ error: 'No text provided' }, { status: 400 });
    }
    const prompt = `Generate 5 flashcards and 5 multiple-choice questions (with 4 options each, mark the correct answer) from the following notes. Format flashcards as Q: ...\nA: ... and MCQs as Q: ...\nA) ...\nB) ...\nC) ...\nD) ...\nAnswer: ...\n\nNotes:\n${text}`;
    const result = await callLlama([
      { role: 'user', content: prompt }
    ]);
    return NextResponse.json({ flashcards: result });
  } catch (error) {
    return NextResponse.json({ error: 'Failed to generate flashcards/MCQs' }, { status: 500 });
  }
}
