'use client';
import { useState, useEffect } from 'react';
import { Menu, X, Phone, Mail } from 'lucide-react';

export default function Navbar({ siteData }) {
  const [scrolled, setScrolled] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const { company } = siteData;

  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 20);
    };
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const navLinks = [
    { name: 'Home', href: '#home' },
    { name: 'About Us', href: '#about' },
    { name: 'Services', href: '#services' },
    { name: 'Why Us', href: '#why-us' },
    { name: 'Leadership', href: '#team' },
    { name: 'Contact', href: '#contact' },
  ];

  return (
    <>
      {/* Top Utility Bar */}
      <div className="bg-[#0D1F3C] text-xs text-slate-300 py-2 px-4 border-b border-[#1A3358] hidden md:block">
        <div className="max-w-7xl mx-auto flex justify-between items-center">
          <div className="flex items-center space-x-6">
            <a href={`tel:${company.phone}`} className="flex items-center gap-1.5 hover:text-[#E8C96A] transition-colors">
              <Phone size={13} className="text-[#C9A84C]" />
              <span>{company.phone}</span>
            </a>
            <a href={`mailto:${company.email}`} className="flex items-center gap-1.5 hover:text-[#E8C96A] transition-colors">
              <Mail size={13} className="text-[#C9A84C]" />
              <span>{company.email}</span>
            </a>
          </div>
          <div className="flex items-center space-x-4">
            <span className="text-slate-300 font-medium">{company.motto}</span>
          </div>
        </div>
      </div>

      {/* Main Navbar */}
      <header
        className={`sticky top-0 z-50 transition-all duration-300 ${
          scrolled
            ? 'bg-white/95 backdrop-blur-md shadow-md border-b border-slate-200/80 py-2.5'
            : 'bg-white/90 backdrop-blur-sm border-b border-slate-100 py-3'
        }`}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between">
            {/* Logo */}
            <a href="#home" className="flex items-center gap-3 group">
              <img
                src="/logo.png"
                alt="Shree Siya Logo"
                className="h-10 sm:h-12 w-auto object-contain transition-transform group-hover:scale-105"
              />
              <div className="flex flex-col">
                <span className="font-serif font-bold text-xl sm:text-2xl text-[#0D1F3C] tracking-wide leading-tight">
                  SHREE SIYA
                </span>
                <span className="text-[10px] text-[#A68735] font-bold tracking-widest uppercase">
                  Accounting & Tax Services
                </span>
              </div>
            </a>

            {/* Desktop Nav Links */}
            <nav className="hidden lg:flex items-center space-x-7">
              {navLinks.map((link) => (
                <a
                  key={link.name}
                  href={link.href}
                  className="text-sm font-semibold text-slate-700 hover:text-[#0D1F3C] transition-colors relative py-1 after:content-[''] after:absolute after:bottom-0 after:left-0 after:w-0 after:h-0.5 after:bg-[#C9A84C] hover:after:w-full after:transition-all"
                >
                  {link.name}
                </a>
              ))}
            </nav>

            {/* Right Action CTA Button */}
            <div className="hidden sm:flex items-center space-x-3">
              <a
                href="#contact"
                className="px-5 py-2.5 rounded-lg text-xs font-bold uppercase tracking-wider bg-gradient-to-r from-[#E8C96A] via-[#C9A84C] to-[#A68735] text-[#0D1F3C] shadow-md hover:shadow-lg hover:scale-[1.02] active:scale-[0.98] transition-all"
              >
                Free Consultation
              </a>
            </div>

            {/* Mobile menu button */}
            <div className="flex sm:hidden items-center gap-2">
              <button
                onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
                className="p-2 rounded-lg text-slate-700 hover:text-[#0D1F3C] hover:bg-slate-100 focus:outline-none"
                aria-label="Toggle menu"
              >
                {mobileMenuOpen ? <X size={24} /> : <Menu size={24} />}
              </button>
            </div>
          </div>
        </div>

        {/* Mobile Dropdown Drawer */}
        {mobileMenuOpen && (
          <div className="lg:hidden bg-white border-b border-slate-200 px-4 pt-3 pb-6 space-y-3 mt-3 animate-fadeIn shadow-xl">
            {navLinks.map((link) => (
              <a
                key={link.name}
                href={link.href}
                onClick={() => setMobileMenuOpen(false)}
                className="block px-3 py-2 rounded-md text-base font-semibold text-slate-800 hover:text-[#0D1F3C] hover:bg-slate-100"
              >
                {link.name}
              </a>
            ))}
            <div className="pt-3 border-t border-slate-200">
              <a
                href="#contact"
                onClick={() => setMobileMenuOpen(false)}
                className="w-full block text-center py-2.5 rounded-lg text-sm font-bold bg-[#C9A84C] text-[#0D1F3C]"
              >
                Free Consultation
              </a>
            </div>
          </div>
        )}
      </header>
    </>
  );
}
