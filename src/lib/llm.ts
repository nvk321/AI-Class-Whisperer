import { callLlama } from './llamaApi';

interface LLMResponse {
  text: string;
  error?: string;
}

export async function refineParsedText(text: string): Promise<LLMResponse> {
  try {
    const prompt = `You are an AI assistant that cleans and refines OCR output. Fix OCR errors, correct punctuation, expand obvious abbreviations, preserve meaning, keep lists and headers, and output a clean, readable version of the text. Return only the cleaned text.`;
    const messages = [
      { role: 'system', content: 'You are a helpful assistant that refines OCR text.' },
      { role: 'user', content: `${prompt}\n\nOCR_TEXT:\n${text}` },
    ];
    const result = await callLlama(messages);
    return { text: result };
  } catch (error: any) {
    console.error('refineParsedText error', error);
    return { text, error: 'Failed to refine text with LLM' };
  }
}

export async function generateSummary(text: string): Promise<LLMResponse> {
  try {
    const prompt = `Summarize the following notes in a teacher-style, exam-ready concise summary with key points and example questions:`;
    const messages = [
      { role: 'system', content: 'You are a helpful teacher who creates exam-ready summaries.' },
      { role: 'user', content: `${prompt}\n\n${text}` },
    ];
    const result = await callLlama(messages);
    return { text: result };
  } catch (error: any) {
    console.error('generateSummary error', error);
    return { text: 'Failed to generate summary', error: 'Summary generation failed' };
  }
}

export async function askTutor(question: string, context: string): Promise<LLMResponse> {
  try {
    const prompt = `You are Whisperer, an expert student tutor. Use ONLY the provided note context to answer the question. If you reference a definition or a sentence from the notes, include a marker like [see above at "...snippet..."] that indicates the quoted text.`;
    const messages = [
      { role: 'system', content: 'You are Whisperer, an expert tutor.' },
      { role: 'user', content: `${prompt}\n\nCONTEXT:\n${context}\n\nQuestion: ${question}` },
    ];
    const result = await callLlama(messages);
    return { text: result };
  } catch (error: any) {
    console.error('askTutor error', error);
    return { text: 'Failed to get tutor response', error: 'Tutor service unavailable' };
  }
}