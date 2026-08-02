'use client';
import { Target, Clock, ShieldCheck, TrendingUp } from 'lucide-react';
import AnimatedSection from './AnimatedSection';

const iconMap = {
  Target,
  Clock,
  ShieldCheck,
  TrendingUp,
};

export default function WhyChooseUs({ siteData }) {
  const { whyUs, company } = siteData;

  return (
    <section id="why-us" className="py-20 lg:py-28 bg-white relative overflow-hidden">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
        
        {/* Section Header */}
        <AnimatedSection className="text-center max-w-3xl mx-auto space-y-4">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-slate-100 border border-slate-200 text-[#A68735] text-xs font-bold uppercase tracking-wider">
            <span>The Shree Siya Advantage</span>
          </div>
          <h2 className="font-serif text-3xl sm:text-4xl lg:text-5xl font-bold text-[#0D1F3C] tracking-tight">
            How We Transform Your Business
          </h2>
          <p className="text-base sm:text-lg text-slate-600 font-medium">
            We don't just crunch numbers — we partner with you to turn raw financial data into sustainable competitive advantage.
          </p>
        </AnimatedSection>

        {/* 4 Cards Grid */}
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6 mt-14">
          {whyUs.map((item, idx) => {
            const IconComponent = iconMap[item.icon] || Target;

            return (
              <AnimatedSection key={idx} delay={idx * 0.1}>
                <div className="h-full bg-slate-50 border border-slate-200 hover:border-[#C9A84C] rounded-2xl p-7 text-center space-y-4 hover:translate-y-[-4px] transition-all shadow-sm hover:shadow-xl">
                  {/* Icon Circle */}
                  <div className="w-16 h-16 mx-auto rounded-full bg-gradient-to-br from-[#1A3358] to-[#0D1F3C] flex items-center justify-center text-[#E8C96A] shadow-md">
                    <IconComponent size={28} />
                  </div>

                  {/* Title */}
                  <h3 className="font-serif font-bold text-lg text-[#0D1F3C]">
                    {item.title}
                  </h3>

                  {/* Description */}
                  <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
                    {item.description}
                  </p>
                </div>
              </AnimatedSection>
            );
          })}
        </div>

        {/* Bottom Banner Line matching brochure */}
        <AnimatedSection delay={0.4} className="mt-16 text-center">
          <div className="py-6 px-8 rounded-xl bg-[#0D1F3C] border-2 border-[#C9A84C]/40 inline-block shadow-2xl">
            <p className="font-serif font-bold text-sm sm:text-lg text-[#E8C96A] uppercase tracking-widest">
              {company.footerTagline}
            </p>
          </div>
        </AnimatedSection>

      </div>
    </section>
  );
}
