'use client';
import { Lock } from 'lucide-react';

export default function Footer({ siteData }) {
  const { company } = siteData;
  const currentYear = new Date().getFullYear();

  return (
    <footer className="bg-[#0D1F3C] text-slate-300 border-t border-[#C9A84C]/30 pt-16 pb-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        
        <div className="grid grid-cols-1 md:grid-cols-12 gap-10 pb-12 border-b border-slate-800">
          
          {/* Col 1: Brand Info */}
          <div className="md:col-span-5 space-y-4">
            <div className="flex items-center gap-3">
              <img
                src="/logo.png"
                alt="Shree Siya Logo"
                className="h-10 sm:h-12 w-auto object-contain"
              />
              <div>
                <h3 className="font-serif font-bold text-xl text-white tracking-wide">
                  SHREE SIYA
                </h3>
                <p className="text-[10px] text-[#E8C96A] font-bold tracking-widest uppercase">
                  Accounting & Tax Services
                </p>
              </div>
            </div>

            <p className="text-xs text-slate-300 max-w-sm leading-relaxed">
              {company.subTagline}. Providing strategic Virtual CFO guidance, accounting, and tax solutions to SMEs across India.
            </p>

            <p className="text-xs font-serif italic text-[#E8C96A]">
              "{company.footerTagline}"
            </p>
          </div>

          {/* Col 2: Quick Links */}
          <div className="md:col-span-3 space-y-3">
            <h4 className="font-serif font-bold text-sm text-white uppercase tracking-wider">
              Quick Navigation
            </h4>
            <ul className="space-y-2 text-xs">
              <li><a href="#home" className="hover:text-[#E8C96A] transition-colors">Home</a></li>
              <li><a href="#about" className="hover:text-[#E8C96A] transition-colors">About Us</a></li>
              <li><a href="#services" className="hover:text-[#E8C96A] transition-colors">Virtual CFO Services</a></li>
              <li><a href="#why-us" className="hover:text-[#E8C96A] transition-colors">Why Choose Us</a></li>
              <li><a href="#team" className="hover:text-[#E8C96A] transition-colors">Senior Leadership</a></li>
              <li><a href="#contact" className="hover:text-[#E8C96A] transition-colors">Contact Advisor</a></li>
            </ul>
          </div>

          {/* Col 3: Contact */}
          <div className="md:col-span-4 space-y-3">
            <h4 className="font-serif font-bold text-sm text-white uppercase tracking-wider">
              Contact Details
            </h4>
            <ul className="space-y-2.5 text-xs">
              <li className="text-slate-300">Phone: {company.phone}</li>
              <li className="text-slate-300">Email: {company.email}</li>
              <li className="text-slate-300">Location: {company.location}</li>
            </ul>
          </div>

        </div>

        {/* Bottom Strip */}
        <div className="pt-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs">
          <p>© {currentYear} Shree Siya Accounting and Tax Services. All rights reserved.</p>

          <div className="flex items-center gap-6">
            <a
              href="/admin/login"
              className="text-slate-400 hover:text-[#E8C96A] transition-colors flex items-center gap-1 text-[11px]"
            >
              <Lock size={12} />
              <span>Admin Login</span>
            </a>
          </div>
        </div>

      </div>
    </footer>
  );
}
