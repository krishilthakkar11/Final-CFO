import { NextResponse } from 'next/server';
import fs from 'fs/promises';
import path from 'path';

const SITE_FILE = path.join(process.cwd(), 'content', 'site.json');

export async function GET() {
  try {
    const data = await fs.readFile(SITE_FILE, 'utf-8');
    const content = JSON.parse(data);
    return NextResponse.json({ content });
  } catch (err) {
    return NextResponse.json({ error: 'Failed to read site content file.' }, { status: 500 });
  }
}

export async function PUT(req) {
  try {
    const { content } = await req.json();

    if (!content) {
      return NextResponse.json({ error: 'Invalid content data.' }, { status: 400 });
    }

    await fs.writeFile(SITE_FILE, JSON.stringify(content, null, 2), 'utf-8');

    return NextResponse.json({ success: true, message: 'Content updated successfully!' });
  } catch (err) {
    return NextResponse.json({ error: 'Failed to update site content.' }, { status: 500 });
  }
}
