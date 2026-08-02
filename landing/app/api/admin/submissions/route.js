import { NextResponse } from 'next/server';
import fs from 'fs/promises';
import path from 'path';

const CONTACTS_FILE = path.join(process.cwd(), 'content', 'contacts.json');

export async function GET(req) {
  try {
    const data = await fs.readFile(CONTACTS_FILE, 'utf-8');
    const contacts = JSON.parse(data);
    return NextResponse.json({ contacts });
  } catch (err) {
    return NextResponse.json({ contacts: [] });
  }
}
