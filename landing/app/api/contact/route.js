import { NextResponse } from 'next/server';
import fs from 'fs/promises';
import path from 'path';

const CONTACTS_FILE = path.join(process.cwd(), 'content', 'contacts.json');

export async function POST(req) {
  try {
    const body = await req.json();
    const { name, email, phone, companyName, service, message } = body;

    if (!name || !email || !phone || !message) {
      return NextResponse.json({ error: 'Please fill in all required fields.' }, { status: 400 });
    }

    // Prepare submission entry
    const newSubmission = {
      id: Date.now().toString(),
      name,
      email,
      phone,
      companyName: companyName || 'N/A',
      service: service || 'Virtual CFO Services',
      message,
      submittedAt: new Date().toISOString(),
      status: 'unread',
    };

    // Read existing contacts
    let contacts = [];
    try {
      const data = await fs.readFile(CONTACTS_FILE, 'utf-8');
      contacts = JSON.parse(data);
    } catch (err) {
      contacts = [];
    }

    // Append new contact
    contacts.unshift(newSubmission);

    // Save back to file
    await fs.writeFile(CONTACTS_FILE, JSON.stringify(contacts, null, 2), 'utf-8');

    // Optional: Send email notification via Resend API if RESEND_API_KEY is configured
    if (process.env.RESEND_API_KEY) {
      try {
        const { Resend } = await import('resend');
        const resend = new Resend(process.env.RESEND_API_KEY);
        
        await resend.emails.send({
          from: process.env.FROM_EMAIL || 'onboarding@resend.dev',
          to: process.env.TO_EMAIL || 'shreesiya05@gmail.com',
          subject: `New Virtual CFO Lead: ${name} (${companyName || 'SME'})`,
          html: `
            <h2>New Consultation Request from Shree Siya Website</h2>
            <p><strong>Name:</strong> ${name}</p>
            <p><strong>Phone:</strong> ${phone}</p>
            <p><strong>Email:</strong> ${email}</p>
            <p><strong>Company:</strong> ${companyName || 'N/A'}</p>
            <p><strong>Service Requested:</strong> ${service}</p>
            <p><strong>Message:</strong></p>
            <blockquote style="background: #f4f4f4; padding: 10px; border-left: 4px solid #C9A84C;">${message}</blockquote>
            <p><small>Submitted at ${new Date().toLocaleString()}</small></p>
          `,
        });
      } catch (emailErr) {
        console.error('Failed to send Resend email:', emailErr);
      }
    }

    return NextResponse.json({ success: true, message: 'Form submitted successfully!' });
  } catch (error) {
    console.error('Contact API Error:', error);
    return NextResponse.json({ error: 'Internal server error.' }, { status: 500 });
  }
}
