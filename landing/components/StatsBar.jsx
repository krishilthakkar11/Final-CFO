'use client';
import AnimatedSection from './AnimatedSection';

export default function StatsBar({ siteData }) {
  const { stats } = siteData;

  const statItems = [
    { label: 'Years of Experience', value: stats.experience, subtext: 'In Accounting & Virtual CFO' },
    { label: 'SME Clients Served', value: stats.clients, subtext: 'Across Multiple Industries' },
    { label: 'Core Advisory Services', value: stats.services, subtext: 'End-to-End Financial Support' },
    { label: 'Data Confidentiality', value: stats.confidentiality, subtext: 'Secure & Compliant' },
  ];

  return (
    <section className="relative z-20 -mt-8 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
      <AnimatedSection>
        <div className="bg-[#0D1F3C] text-white rounded-2xl border-2 border-[#C9A84C]/40 p-6 sm:p-8 shadow-2xl">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-6 sm:gap-8 divide-y lg:divide-y-0 lg:divide-x divide-slate-700">
            {statItems.map((item, index) => (
              <div
                key={index}
                className={`text-center space-y-1 ${index !== 0 ? 'pt-4 lg:pt-0' : ''}`}
              >
                <div className="font-serif text-3xl sm:text-4xl lg:text-5xl font-bold text-[#E8C96A] tracking-tight">
                  {item.value}
                </div>
                <div className="text-sm font-bold text-white tracking-wide">
                  {item.label}
                </div>
                <div className="text-xs text-slate-300 font-medium">
                  {item.subtext}
                </div>
              </div>
            ))}
          </div>
        </div>
      </AnimatedSection>
    </section>
  );
}
