'use client';
import { Award, ShieldCheck, Mail, Phone, Calendar } from 'lucide-react';
import AnimatedSection from './AnimatedSection';

export default function TeamSection({ siteData }) {
  const { team, company } = siteData;

  return (
    <section id="team" className="py-20 lg:py-28 bg-white relative overflow-hidden">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
        
        <AnimatedSection className="text-center max-w-3xl mx-auto space-y-4">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-slate-100 border border-slate-200 text-[#A68735] text-xs font-bold uppercase tracking-wider">
            <span>Leadership</span>
          </div>
          <h2 className="font-serif text-3xl sm:text-4xl lg:text-5xl font-bold text-[#0D1F3C] tracking-tight">
            Meet Our Senior Advisory Team
          </h2>
          <p className="text-base sm:text-lg text-slate-600 font-medium">
            Guided by seasoned financial leaders with over two decades of hands-on experience in tax compliance, corporate restructuring, and Virtual CFO advisory.
          </p>
        </AnimatedSection>

        {/* Team Card Container */}
        <AnimatedSection delay={0.2} className="mt-14 max-w-4xl mx-auto">
          <div className="bg-slate-50 border border-slate-200 rounded-3xl p-8 sm:p-12 shadow-xl grid md:grid-cols-12 gap-8 items-center">
            
            {/* Left: Photo */}
            <div className="md:col-span-5 text-center">
              <div className="relative inline-block mx-auto">
                <div className="w-48 h-48 sm:w-56 sm:h-56 rounded-2xl overflow-hidden border-2 border-[#C9A84C] shadow-2xl mx-auto">
                  <img
                    src={team.photo}
                    alt={team.name}
                    className="w-full h-full object-cover"
                  />
                </div>
                <div className="absolute -bottom-3 left-1/2 -translate-x-1/2 px-4 py-1 rounded-full bg-[#0D1F3C] border border-[#C9A84C] text-[11px] font-bold text-[#E8C96A] whitespace-nowrap shadow-md">
                  25+ Years Experience
                </div>
              </div>
            </div>

            {/* Right: Bio & Badges */}
            <div className="md:col-span-7 space-y-4 text-center md:text-left">
              <div>
                <h3 className="font-serif font-bold text-2xl sm:text-3xl text-[#0D1F3C]">
                  {team.name}
                </h3>
                <p className="text-sm font-bold text-[#A68735] mt-1">
                  {team.designation}
                </p>
              </div>

              <p className="text-xs sm:text-sm text-slate-700 leading-relaxed font-medium">
                {team.bio}
              </p>

              {/* Badges */}
              <div className="flex flex-wrap items-center justify-center md:justify-start gap-2 pt-2">
                {['Chartered Accountant', 'Tax Practitioner', 'GST Advisor', 'Virtual CFO Specialist'].map((badge, idx) => (
                  <span key={idx} className="px-3 py-1 rounded-md bg-white border border-slate-200 text-xs font-bold text-slate-800 shadow-sm">
                    {badge}
                  </span>
                ))}
              </div>

              {/* Direct Contact Buttons */}
              <div className="pt-4 flex flex-wrap items-center justify-center md:justify-start gap-3">
                <a
                  href={`tel:${company.phone}`}
                  className="px-4 py-2 rounded-lg bg-gradient-to-r from-[#E8C96A] to-[#C9A84C] text-[#0D1F3C] text-xs font-bold flex items-center gap-1.5 hover:scale-105 transition-transform shadow-md"
                >
                  <Phone size={14} />
                  <span>Call Directly</span>
                </a>
                <a
                  href={`mailto:${company.email}`}
                  className="px-4 py-2 rounded-lg bg-[#0D1F3C] text-white border border-[#0D1F3C] text-xs font-semibold flex items-center gap-1.5 hover:bg-[#1A3358] transition-colors shadow-md"
                >
                  <Mail size={14} />
                  <span>Email Advisor</span>
                </a>
              </div>
            </div>

          </div>
        </AnimatedSection>

      </div>
    </section>
  );
}
