import fs from 'fs/promises';
import path from 'path';
import Navbar from '../components/Navbar';
import HeroSection from '../components/HeroSection';
import StatsBar from '../components/StatsBar';
import AboutSection from '../components/AboutSection';
import ServicesSection from '../components/ServicesSection';
import WhyChooseUs from '../components/WhyChooseUs';
import TestimonialsSection from '../components/TestimonialsSection';
import TeamSection from '../components/TeamSection';
import ContactSection from '../components/ContactSection';
import Footer from '../components/Footer';

async function getSiteData() {
  const filePath = path.join(process.cwd(), 'content', 'site.json');
  try {
    const data = await fs.readFile(filePath, 'utf-8');
    return JSON.parse(data);
  } catch (err) {
    console.error('Error loading site.json:', err);
    return null;
  }
}

export default async function HomePage() {
  const siteData = await getSiteData();

  if (!siteData) {
    return (
      <div className="min-h-screen bg-white flex items-center justify-center text-slate-800">
        <p>Loading site data...</p>
      </div>
    );
  }

  return (
    <main className="min-h-screen bg-white text-slate-800 selection:bg-[#C9A84C] selection:text-[#0D1F3C]">
      <Navbar siteData={siteData} />
      <HeroSection siteData={siteData} />
      <StatsBar siteData={siteData} />
      <AboutSection siteData={siteData} />
      <ServicesSection siteData={siteData} />
      <WhyChooseUs siteData={siteData} />
      <TestimonialsSection siteData={siteData} />
      <TeamSection siteData={siteData} />
      <ContactSection siteData={siteData} />
      <Footer siteData={siteData} />
    </main>
  );
}
