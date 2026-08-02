'use client';
import { ArrowRight, ShieldCheck, TrendingUp, Award, CheckCircle2 } from 'lucide-react';
import AnimatedSection from './AnimatedSection';

export default function HeroSection({ siteData }) {
  const { company } = siteData;

  return (
    <section id="home" className="relative pt-10 pb-20 lg:pt-16 lg:pb-28 overflow-hidden bg-gradient-to-b from-slate-50 via-white to-slate-50">
      {/* Background Decorative Subtle Glow */}
      <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-[#C9A84C]/10 rounded-full filter blur-[140px] pointer-events-none" />
      <div className="absolute top-10 right-10 w-[300px] h-[300px] bg-blue-500/5 rounded-full filter blur-[120px] pointer-events-none" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
        <div className="grid lg:grid-cols-12 gap-12 lg:gap-8 items-center">
          
          {/* Left Hero Content */}
          <div className="lg:col-span-7 space-y-6 text-center lg:text-left">
            <AnimatedSection>
              <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#0D1F3C]/5 border border-[#C9A84C]/40 text-[#A68735] text-xs font-bold tracking-wider uppercase">
                <Award size={14} className="text-[#C9A84C]" />
                <span>25+ Years Financial Excellence</span>
              </div>
            </AnimatedSection>

            <AnimatedSection delay={0.1}>
              <h1 className="font-serif text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight text-[#0D1F3C] leading-[1.15]">
                Focus on Growth, <br className="hidden sm:inline" />
                <span className="text-gold-gradient">We Handle Your Finances.</span>
              </h1>
            </AnimatedSection>

            <AnimatedSection delay={0.2}>
              <p className="text-lg sm:text-xl font-bold text-slate-700 max-w-2xl mx-auto lg:mx-0">
                {company.subTagline}
              </p>
              <p className="text-sm sm:text-base text-slate-600 max-w-xl mx-auto lg:mx-0 mt-2">
                High-level Virtual CFO advisory, budgeting, cash flow optimization, and tax strategy tailored specifically for scaling businesses.
              </p>
            </AnimatedSection>

            {/* Value Checkmarks */}
            <AnimatedSection delay={0.25}>
              <div className="grid grid-cols-2 gap-3 pt-2 max-w-lg mx-auto lg:mx-0 text-left">
                {[
                  'Accurate Financial Numbers',
                  'Strategic Cash Flow Control',
                  'Smarter Tax Planning',
                  'Data-Driven Growth Decisions',
                ].map((item, idx) => (
                  <div key={idx} className="flex items-center gap-2 text-xs sm:text-sm text-slate-800 font-medium">
                    <CheckCircle2 size={16} className="text-[#C9A84C] shrink-0" />
                    <span>{item}</span>
                  </div>
                ))}
              </div>
            </AnimatedSection>

            {/* CTAs */}
            <AnimatedSection delay={0.3}>
              <div className="flex flex-col sm:flex-row items-center justify-center lg:justify-start gap-4 pt-4">
                <a
                  href="#contact"
                  className="w-full sm:w-auto px-8 py-4 rounded-xl text-sm font-bold uppercase tracking-wider bg-gradient-to-r from-[#E8C96A] via-[#C9A84C] to-[#A68735] text-[#0D1F3C] shadow-lg shadow-[#C9A84C]/20 hover:shadow-xl hover:scale-[1.02] active:scale-[0.98] transition-all flex items-center justify-center gap-2"
                >
                  <span>Book Free Consultation</span>
                  <ArrowRight size={18} />
                </a>

                <a
                  href="#services"
                  className="w-full sm:w-auto px-7 py-4 rounded-xl text-sm font-semibold text-[#0D1F3C] border border-slate-300 bg-white hover:border-[#C9A84C] hover:bg-slate-50 transition-all flex items-center justify-center shadow-sm"
                >
                  Explore Virtual CFO Services
                </a>
              </div>
            </AnimatedSection>

            {/* Trust Badges */}
            <AnimatedSection delay={0.4}>
              <div className="pt-6 border-t border-slate-200 flex flex-wrap items-center justify-center lg:justify-start gap-6 text-xs font-semibold text-slate-600">
                <div className="flex items-center gap-2">
                  <ShieldCheck size={16} className="text-[#C9A84C]" />
                  <span>100% Confidential</span>
                </div>
                <div className="flex items-center gap-2">
                  <TrendingUp size={16} className="text-[#C9A84C]" />
                  <span>500+ Clients Guided</span>
                </div>
              </div>
            </AnimatedSection>
          </div>

          {/* Right Visual Graphic */}
          <div className="lg:col-span-5 relative">
            <AnimatedSection delay={0.3}>
              <div className="relative mx-auto max-w-md lg:max-w-none">
                {/* Main Card */}
                <div className="relative rounded-2xl bg-white border border-slate-200 p-6 sm:p-8 shadow-2xl space-y-6">
                  
                  {/* Card Header */}
                  <div className="flex items-center justify-between border-b border-slate-100 pb-4">
                    <div className="flex items-center gap-3">
                      <div className="w-12 h-12 rounded-xl bg-[#0D1F3C] flex items-center justify-center">
                        <TrendingUp size={24} className="text-[#E8C96A]" />
                      </div>
                      <div>
                        <h3 className="font-serif font-bold text-lg text-[#0D1F3C]">VIRTUAL CFO</h3>
                        <p className="text-xs text-[#A68735] font-bold tracking-wider uppercase">Strategy • Insight • Growth</p>
                      </div>
                    </div>
                    <span className="px-2.5 py-1 rounded bg-emerald-100 text-emerald-800 text-[10px] font-bold uppercase tracking-wider">Active Advisory</span>
                  </div>

                  {/* Financial Stats Showcase */}
                  <div className="grid grid-cols-2 gap-4">
                    <div className="bg-slate-50 p-4 rounded-xl border border-slate-100">
                      <span className="text-[11px] text-slate-500 uppercase font-semibold">Cash Flow Index</span>
                      <p className="text-xl font-bold text-emerald-600 mt-1">+28.4%</p>
                      <span className="text-[10px] text-slate-500">Optimized Working Capital</span>
                    </div>

                    <div className="bg-slate-50 p-4 rounded-xl border border-slate-100">
                      <span className="text-[11px] text-slate-500 uppercase font-semibold">Tax Savings</span>
                      <p className="text-xl font-bold text-[#A68735] mt-1">Maximum</p>
                      <span className="text-[10px] text-slate-500">Compliant Planning</span>
                    </div>
                  </div>

                  {/* Bullet Highlights */}
                  <div className="space-y-2.5 pt-2">
                    {[
                      'Financial Planning & Analysis',
                      'Budgeting & Forecasting',
                      'Cash Flow Management',
                      'KPI Reporting & Dashboards',
                      'Cost Control & Profitability',
                      'Strategic Business Advisory',
                    ].map((service, i) => (
                      <div key={i} className="flex items-center justify-between text-xs py-2 px-3 rounded-lg bg-slate-50 hover:bg-slate-100 transition-colors border border-slate-100">
                        <span className="text-slate-800 font-semibold">{service}</span>
                        <CheckCircle2 size={15} className="text-[#C9A84C]" />
                      </div>
                    ))}
                  </div>

                  {/* Footer Badge inside Card */}
                  <div className="pt-2 text-center border-t border-slate-100">
                    <span className="text-xs font-serif italic text-slate-600 font-medium">
                      "Accurate Numbers | Smarter Decisions | Stronger Business"
                    </span>
                  </div>
                </div>
              </div>
            </AnimatedSection>
          </div>

        </div>
      </div>
    </section>
  );
}
