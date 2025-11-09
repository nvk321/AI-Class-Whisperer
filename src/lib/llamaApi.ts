import axios from 'axios';

const OPENROUTER_API_KEY = process.env.OPENROUTER_API_KEY;
const OPENROUTER_BASE_URL = 'https://openrouter.ai/api/v1';
const LLAMA_MODEL = 'meta-llama/llama-3.3-70b-instruct:free';
const SITE_URL = process.env.SITE_URL || 'https://aiclasswhisperer.com';
const SITE_TITLE = process.env.SITE_TITLE || 'AI Class Whisperer';

export async function callLlama(messages: { role: string; content: string }[], extraBody = {}) {
  if (!OPENROUTER_API_KEY) throw new Error('OpenRouter API key not set');
  try {
    const response = await axios.post(
      `${OPENROUTER_BASE_URL}/chat/completions`,
      {
        model: LLAMA_MODEL,
        messages,
        ...extraBody,
      },
      {
        headers: {
          'Authorization': `Bearer ${OPENROUTER_API_KEY}`,
          'Content-Type': 'application/json',
          'HTTP-Referer': SITE_URL,
          'X-Title': SITE_TITLE,
        },
      }
    );
    return response.data.choices[0].message.content;
  } catch (error: any) {
    console.error('LLaMA API error:', error?.response?.data || error);
    throw new Error('Failed to get response from LLaMA');
  }
}
