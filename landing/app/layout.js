import { Playfair_Display, Inter } from 'next/font/google';
import './globals.css';

const playfair = Playfair_Display({
  subsets: ['latin'],
  variable: '--font-playfair',
  display: 'swap',
});

const inter = Inter({
  subsets: ['latin'],
  variable: '--font-inter',
  display: 'swap',
});

export const metadata = {
  title: 'Shree Siya | Virtual CFO, Accounting & Tax Services',
  description: 'Strategy. Insight. Growth. Shree Siya Accounting and Tax Services is your trusted financial partner for small business growth in India. 25+ years experience in Virtual CFO advisory.',
  keywords: 'Virtual CFO, Accounting Services, Tax Services, Financial Advisory, Cash Flow Management, Small Business Growth, India CA Firm',
  openGraph: {
    title: 'Shree Siya | Virtual CFO & Accounting Services',
    description: 'Focus on Growth, We Handle Your Finances. Strategic Virtual CFO services for SMEs.',
    url: 'https://shreesiya.com',
    siteName: 'Shree Siya Accounting and Tax Services',
    locale: 'en_IN',
    type: 'website',
  },
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" className={`${playfair.variable} ${inter.variable}`}>
      <body className="bg-white text-slate-800 antialiased min-h-screen selection:bg-[#C9A84C] selection:text-[#0D1F3C]">
        {children}
      </body>
    </html>
  );
}
