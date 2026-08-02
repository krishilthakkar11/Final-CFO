'use client';
import { Award, CheckCircle2, ShieldCheck, Building2, UserCheck } from 'lucide-react';
import AnimatedSection from './AnimatedSection';

export default function AboutSection({ siteData }) {
  const { about, company } = siteData;

  return (
    <section id="about" className="py-20 lg:py-28 bg-white relative overflow-hidden">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
        
        <div className="grid lg:grid-cols-12 gap-12 lg:gap-16 items-center">
          
          {/* Left Column: Visual & Certifications Card */}
          <div className="lg:col-span-5 relative">
            <AnimatedSection>
              <div className="relative rounded-2xl overflow-hidden border border-slate-200 shadow-2xl bg-slate-100">
                {/* Background Image */}
                <div className="relative h-80 sm:h-96 w-full overflow-hidden">
                  <img
                    src="https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&q=80&w=800"
                    alt="Shree Siya Financial Office"
                    className="w-full h-full object-cover hover:scale-105 transition-transform duration-700"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-[#0D1F3C]/80 via-transparent to-transparent" />
                </div>

                {/* Floating Experience Badge */}
                <div className="absolute bottom-6 left-6 right-6 p-5 rounded-xl bg-white border border-[#C9A84C]/40 backdrop-blur-md shadow-xl">
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-[#1A3358] to-[#0D1F3C] flex items-center justify-center text-[#E8C96A] font-serif font-bold text-2xl shrink-0">
                      25
                    </div>
                    <div>
                      <h4 className="font-bold text-[#0D1F3C] text-base">Years of Proven Expertise</h4>
                      <p className="text-xs text-slate-600 font-medium">Chartered Accountant & Virtual CFO Services</p>
                    </div>
                  </div>
                </div>
              </div>
            </AnimatedSection>
          </div>

          {/* Right Column: Text & Value proposition */}
          <div className="lg:col-span-7 space-y-6">
            <AnimatedSection>
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-slate-100 border border-slate-200 text-[#A68735] text-xs font-bold uppercase tracking-wider">
                <Building2 size={14} className="text-[#C9A84C]" />
                <span>Who We Are</span>
              </div>
              <h2 className="font-serif text-3xl sm:text-4xl lg:text-5xl font-bold text-[#0D1F3C] mt-3 leading-tight">
                {about.title}
              </h2>
              <p className="text-base sm:text-lg text-[#A68735] font-bold mt-2">
                {about.subtitle}
              </p>
            </AnimatedSection>

            <AnimatedSection delay={0.1}>
              <div className="space-y-4 text-slate-700 text-sm sm:text-base leading-relaxed">
                <p>{about.body1}</p>
                <p>{about.body2}</p>
              </div>
            </AnimatedSection>

            {/* Certifications Grid */}
            <AnimatedSection delay={0.2}>
              <div className="pt-4 border-t border-slate-200">
                <h4 className="text-xs uppercase font-bold text-[#A68735] tracking-wider mb-3">
                  Professional Accreditations & Expertise
                </h4>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {about.certifications.map((cert, idx) => (
                    <div key={idx} className="flex items-center gap-2.5 p-3 rounded-lg bg-slate-50 border border-slate-200 hover:border-[#C9A84C] transition-colors">
                      <ShieldCheck size={18} className="text-[#C9A84C] shrink-0" />
                      <span className="text-sm font-bold text-slate-800">{cert}</span>
                    </div>
                  ))}
                </div>
              </div>
            </AnimatedSection>

            {/* Call to action quote */}
            <AnimatedSection delay={0.3}>
              <div className="p-4 rounded-xl bg-slate-50 border-l-4 border-[#C9A84C] flex items-center justify-between shadow-sm">
                <p className="text-xs sm:text-sm font-serif italic text-slate-800 font-medium">
                  "{company.tagline}"
                </p>
                <a href="#contact" className="text-xs font-bold text-[#0D1F3C] hover:text-[#C9A84C] uppercase tracking-wider shrink-0 ml-4">
                  Talk to an Advisor →
                </a>
              </div>
            </AnimatedSection>

          </div>

        </div>

      </div>
    </section>
  );
}
