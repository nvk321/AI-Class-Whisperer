import { NextRequest, NextResponse } from 'next/server';
import fs from 'fs';
import path from 'path';
import { v4 as uuidv4 } from 'uuid';

const CHATS_DIR = path.join(process.cwd(), 'chats');
if (!fs.existsSync(CHATS_DIR)) fs.mkdirSync(CHATS_DIR, { recursive: true });

export async function GET(req: NextRequest) {
  try {
    const { searchParams } = new URL(req.url);
    const chatId = searchParams.get('chatId');
    const list = searchParams.get('list');

    if (list === 'true') {
      const files = fs.readdirSync(CHATS_DIR).filter(f => f.endsWith('.json'));
      const meta = files.map(f => {
        const full = path.join(CHATS_DIR, f);
        const stat = fs.statSync(full);
        try {
          const content = JSON.parse(fs.readFileSync(full, 'utf-8'));
          // build a short preview from the messages (first assistant or first user)
          let preview = '';
          if (Array.isArray(content.messages)) {
            const assistant = content.messages.find((m: any) => m.role === 'assistant');
            const user = content.messages.find((m: any) => m.role === 'user');
            const src = assistant || user;
            if (src && src.text) preview = String(src.text).slice(0, 120);
          }
          return {
            id: f.replace('.json', ''),
            file: f,
            updatedAt: stat.mtime.toISOString(),
            title: content.title || stat.mtime.toISOString(),
            noteId: content.noteId || null,
            noteTitle: content.noteTitle || null,
            preview,
          };
        } catch (e) {
          return { id: f.replace('.json', ''), file: f, updatedAt: stat.mtime.toISOString() };
        }
      });
      return NextResponse.json({ chats: meta });
    }

    if (chatId) {
      const file = path.join(CHATS_DIR, `${chatId}.json`);
      if (!fs.existsSync(file)) return NextResponse.json({ error: 'Chat not found' }, { status: 404 });
      const content = JSON.parse(fs.readFileSync(file, 'utf-8'));
      return NextResponse.json({ chat: content });
    }

    return NextResponse.json({ error: 'Missing params' }, { status: 400 });
  } catch (err) {
    console.error('GET /api/chats error', err);
    return NextResponse.json({ error: 'Failed' }, { status: 500 });
  }
}

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
  let { chatId, messages, noteId, context, title, noteTitle } = body || {};
    if (!messages || !Array.isArray(messages)) return NextResponse.json({ error: 'Missing messages array' }, { status: 400 });
    if (!chatId) chatId = uuidv4();
    const file = path.join(CHATS_DIR, `${chatId}.json`);
    const payload: any = { id: chatId, messages, updatedAt: new Date().toISOString() };
    if (noteId) payload.noteId = noteId;
    if (context) payload.context = context;
  if (noteTitle) payload.noteTitle = noteTitle;
    // Use the provided title or fallback to updatedAt
    payload.title = title || payload.updatedAt;
    fs.writeFileSync(file, JSON.stringify(payload, null, 2), 'utf-8');
    return NextResponse.json({ success: true, chatId });
  } catch (err) {
    console.error('POST /api/chats error', err);
    return NextResponse.json({ error: 'Failed' }, { status: 500 });
  }
}

export async function DELETE(req: NextRequest) {
  try {
    const { searchParams } = new URL(req.url);
    const chatId = searchParams.get('chatId');
    if (!chatId) return NextResponse.json({ error: 'Missing chatId' }, { status: 400 });
    const file = path.join(CHATS_DIR, `${chatId}.json`);
    if (fs.existsSync(file)) fs.unlinkSync(file);
    return NextResponse.json({ success: true });
  } catch (err) {
    console.error('DELETE /api/chats error', err);
    return NextResponse.json({ error: 'Failed' }, { status: 500 });
  }
}
