'use client';
import { Quote, Star } from 'lucide-react';
import AnimatedSection from './AnimatedSection';

export default function TestimonialsSection({ siteData }) {
  const { testimonials } = siteData;

  return (
    <section className="py-20 lg:py-28 bg-slate-50 relative overflow-hidden">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
        
        {/* Section Header */}
        <AnimatedSection className="text-center max-w-3xl mx-auto space-y-4">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white border border-slate-200 text-[#A68735] text-xs font-bold uppercase tracking-wider shadow-sm">
            <span>Client Success Stories</span>
          </div>
          <h2 className="font-serif text-3xl sm:text-4xl lg:text-5xl font-bold text-[#0D1F3C] tracking-tight">
            Trusted by Growing SMEs
          </h2>
          <p className="text-base sm:text-lg text-slate-600 font-medium">
            Hear directly from founders and managing directors who rely on Shree Siya for their Virtual CFO and financial management needs.
          </p>
        </AnimatedSection>

        {/* Testimonials Grid */}
        <div className="grid md:grid-cols-3 gap-8 mt-14">
          {testimonials.map((item, idx) => (
            <AnimatedSection key={item.id || idx} delay={idx * 0.1}>
              <div className="h-full bg-white border border-slate-200 hover:border-[#C9A84C] rounded-2xl p-7 flex flex-col justify-between space-y-6 transition-all hover:-translate-y-1 shadow-md hover:shadow-xl">
                <div className="space-y-4">
                  {/* Quote Icon & Stars */}
                  <div className="flex items-center justify-between">
                    <Quote size={32} className="text-[#C9A84C]/60" />
                    <div className="flex gap-1 text-[#C9A84C]">
                      {[...Array(5)].map((_, i) => (
                        <Star key={i} size={14} fill="currentColor" />
                      ))}
                    </div>
                  </div>

                  {/* Testimonial Body */}
                  <p className="text-xs sm:text-sm text-slate-700 italic leading-relaxed font-medium">
                    "{item.text}"
                  </p>
                </div>

                {/* Author Info */}
                <div className="pt-4 border-t border-slate-100 flex items-center gap-3">
                  <div className="w-10 h-10 rounded-full bg-[#0D1F3C] flex items-center justify-center font-serif font-bold text-[#E8C96A] text-lg">
                    {item.name.charAt(0)}
                  </div>
                  <div>
                    <h4 className="font-bold text-[#0D1F3C] text-sm">{item.name}</h4>
                    <p className="text-xs text-[#A68735] font-semibold">{item.role}, {item.company}</p>
                  </div>
                </div>
              </div>
            </AnimatedSection>
          ))}
        </div>

      </div>
    </section>
  );
}
