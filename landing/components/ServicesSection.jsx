'use client';
import { 
  LineChart, 
  Calculator, 
  Coins, 
  PieChart, 
  TrendingDown, 
  Users, 
  ArrowRight 
} from 'lucide-react';
import AnimatedSection from './AnimatedSection';

const iconMap = {
  LineChart,
  Calculator,
  Coins,
  PieChart,
  TrendingDown,
  Users,
};

export default function ServicesSection({ siteData }) {
  const { services } = siteData;

  return (
    <section id="services" className="py-20 lg:py-28 bg-slate-50 relative overflow-hidden">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
        
        {/* Section Header */}
        <AnimatedSection className="text-center max-w-3xl mx-auto space-y-4">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white border border-slate-200 text-[#A68735] text-xs font-bold uppercase tracking-wider shadow-sm">
            <span>Our Core Capabilities</span>
          </div>
          <h2 className="font-serif text-3xl sm:text-4xl lg:text-5xl font-bold text-[#0D1F3C] tracking-tight">
            Virtual CFO Services
          </h2>
          <p className="text-base sm:text-lg text-slate-600 font-medium">
            End-to-end strategic financial management designed to scale your business, optimize cash flow, and drive bottom-line profitability.
          </p>
        </AnimatedSection>

        {/* Services Grid (3x2) */}
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8 mt-14">
          {services.map((service, idx) => {
            const IconComponent = iconMap[service.icon] || LineChart;

            return (
              <AnimatedSection key={service.id || idx} delay={idx * 0.08}>
                <div className="h-full light-card light-card-hover rounded-2xl p-8 flex flex-col justify-between group">
                  <div className="space-y-4">
                    {/* Service Icon */}
                    <div className="w-14 h-14 rounded-xl bg-[#0D1F3C] flex items-center justify-center text-[#E8C96A] group-hover:scale-110 transition-all shadow-md">
                      <IconComponent size={26} />
                    </div>

                    {/* Title */}
                    <h3 className="font-serif font-bold text-xl text-[#0D1F3C] group-hover:text-[#A68735] transition-colors">
                      {service.title}
                    </h3>

                    {/* Description */}
                    <p className="text-sm text-slate-600 leading-relaxed">
                      {service.description}
                    </p>
                  </div>

                  {/* Card Bottom CTA Link */}
                  <div className="pt-6 mt-6 border-t border-slate-100 flex items-center justify-between">
                    <a
                      href="#contact"
                      className="text-xs font-bold text-[#0D1F3C] group-hover:text-[#A68735] transition-colors flex items-center gap-1.5"
                    >
                      <span>Inquire Service</span>
                      <ArrowRight size={14} className="group-hover:translate-x-1 transition-transform" />
                    </a>
                    <span className="text-[10px] font-mono text-slate-400 font-bold uppercase tracking-widest">
                      0{idx + 1}
                    </span>
                  </div>
                </div>
              </AnimatedSection>
            );
          })}
        </div>

        {/* Banner CTA Below Services */}
        <AnimatedSection delay={0.4} className="mt-16 text-center">
          <div className="p-8 rounded-2xl bg-[#0D1F3C] text-white flex flex-col sm:flex-row items-center justify-between gap-6 shadow-2xl">
            <div className="text-center sm:text-left">
              <h3 className="font-serif font-bold text-xl sm:text-2xl text-white">Need a customized Virtual CFO roadmap?</h3>
              <p className="text-sm text-slate-300 mt-1">Schedule a 1-on-1 consultation to evaluate your current business finances.</p>
            </div>
            <a
              href="#contact"
              className="px-6 py-3 rounded-xl text-xs font-bold uppercase tracking-wider bg-gradient-to-r from-[#E8C96A] to-[#C9A84C] text-[#0D1F3C] hover:scale-105 transition-transform shrink-0 shadow-lg"
            >
              Get Started Now
            </a>
          </div>
        </AnimatedSection>

      </div>
    </section>
  );
}
