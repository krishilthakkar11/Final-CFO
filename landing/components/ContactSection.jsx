'use client';
import { useState } from 'react';
import { Phone, Mail, MapPin, Send, CheckCircle2, MessageSquare, AlertCircle } from 'lucide-react';
import AnimatedSection from './AnimatedSection';

export default function ContactSection({ siteData }) {
  const { company } = siteData;

  const [formData, setFormData] = useState({
    name: '',
    email: '',
    phone: '',
    companyName: '',
    service: 'Virtual CFO Services',
    message: '',
  });

  const [status, setStatus] = useState({ loading: false, success: false, error: '' });

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setStatus({ loading: true, success: false, error: '' });

    try {
      const res = await fetch('/api/contact', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData),
      });

      const result = await res.json();

      if (res.ok && result.success) {
        setStatus({ loading: false, success: true, error: '' });
        setFormData({
          name: '',
          email: '',
          phone: '',
          companyName: '',
          service: 'Virtual CFO Services',
          message: '',
        });
      } else {
        setStatus({ loading: false, success: false, error: result.error || 'Failed to submit form.' });
      }
    } catch (err) {
      setStatus({ loading: false, success: false, error: 'Network error. Please try again or call us directly.' });
    }
  };

  return (
    <section id="contact" className="py-20 lg:py-28 bg-slate-50 relative overflow-hidden">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
        
        {/* Section Header */}
        <AnimatedSection className="text-center max-w-3xl mx-auto space-y-4">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white border border-slate-200 text-[#A68735] text-xs font-bold uppercase tracking-wider shadow-sm">
            <span>Get In Touch</span>
          </div>
          <h2 className="font-serif text-3xl sm:text-4xl lg:text-5xl font-bold text-[#0D1F3C] tracking-tight">
            Schedule a Free Consultation
          </h2>
          <p className="text-base sm:text-lg text-slate-600 font-medium">
            Let's discuss how our Virtual CFO services can optimize your finances and accelerate your small business growth.
          </p>
        </AnimatedSection>

        <div className="grid lg:grid-cols-12 gap-12 mt-14">
          
          {/* Left Column: Form */}
          <div className="lg:col-span-7">
            <AnimatedSection>
              <div className="bg-white border border-slate-200 rounded-3xl p-6 sm:p-10 shadow-xl">
                <h3 className="font-serif font-bold text-2xl text-[#0D1F3C] mb-6">
                  Send Us a Message
                </h3>

                {status.success ? (
                  <div className="p-8 rounded-2xl bg-emerald-50 border border-emerald-200 text-center space-y-4 animate-fadeIn">
                    <div className="w-16 h-16 rounded-full bg-emerald-100 text-emerald-600 mx-auto flex items-center justify-center">
                      <CheckCircle2 size={36} />
                    </div>
                    <h4 className="font-serif font-bold text-xl text-[#0D1F3C]">Thank You!</h4>
                    <p className="text-sm text-slate-600">
                      Your consultation request has been received. Our senior advisor will get back to you within 24 business hours.
                    </p>
                    <button
                      onClick={() => setStatus({ loading: false, success: false, error: '' })}
                      className="px-6 py-2 rounded-xl text-xs font-bold bg-[#C9A84C] text-[#0D1F3C] uppercase tracking-wider shadow-md"
                    >
                      Send Another Message
                    </button>
                  </div>
                ) : (
                  <form onSubmit={handleSubmit} className="space-y-5">
                    {status.error && (
                      <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 flex items-center gap-3 text-xs text-rose-700">
                        <AlertCircle size={18} className="shrink-0 text-rose-600" />
                        <span>{status.error}</span>
                      </div>
                    )}

                    <div className="grid sm:grid-cols-2 gap-5">
                      <div>
                        <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
                          Your Full Name *
                        </label>
                        <input
                          type="text"
                          name="name"
                          required
                          value={formData.name}
                          onChange={handleChange}
                          placeholder="e.g. Rajesh Sharma"
                          className="w-full px-4 py-3 rounded-xl bg-slate-50 border border-slate-200 text-slate-900 placeholder-slate-400 focus:outline-none focus:border-[#C9A84C] focus:bg-white transition-colors text-sm"
                        />
                      </div>

                      <div>
                        <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
                          Phone Number *
                        </label>
                        <input
                          type="tel"
                          name="phone"
                          required
                          value={formData.phone}
                          onChange={handleChange}
                          placeholder="+91 98765 43210"
                          className="w-full px-4 py-3 rounded-xl bg-slate-50 border border-slate-200 text-slate-900 placeholder-slate-400 focus:outline-none focus:border-[#C9A84C] focus:bg-white transition-colors text-sm"
                        />
                      </div>
                    </div>

                    <div className="grid sm:grid-cols-2 gap-5">
                      <div>
                        <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
                          Email Address *
                        </label>
                        <input
                          type="email"
                          name="email"
                          required
                          value={formData.email}
                          onChange={handleChange}
                          placeholder="name@company.com"
                          className="w-full px-4 py-3 rounded-xl bg-slate-50 border border-slate-200 text-slate-900 placeholder-slate-400 focus:outline-none focus:border-[#C9A84C] focus:bg-white transition-colors text-sm"
                        />
                      </div>

                      <div>
                        <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
                          Company Name
                        </label>
                        <input
                          type="text"
                          name="companyName"
                          value={formData.companyName}
                          onChange={handleChange}
                          placeholder="e.g. Acme Pvt Ltd"
                          className="w-full px-4 py-3 rounded-xl bg-slate-50 border border-slate-200 text-slate-900 placeholder-slate-400 focus:outline-none focus:border-[#C9A84C] focus:bg-white transition-colors text-sm"
                        />
                      </div>
                    </div>

                    <div>
                      <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
                        Primary Service Required
                      </label>
                      <select
                        name="service"
                        value={formData.service}
                        onChange={handleChange}
                        className="w-full px-4 py-3 rounded-xl bg-slate-50 border border-slate-200 text-slate-900 focus:outline-none focus:border-[#C9A84C] focus:bg-white transition-colors text-sm font-medium"
                      >
                        <option value="Virtual CFO Services">Virtual CFO Services</option>
                        <option value="Financial Planning & Analysis">Financial Planning & Analysis</option>
                        <option value="Budgeting & Cash Flow Management">Budgeting & Cash Flow Management</option>
                        <option value="KPI Reporting & Dashboards">KPI Reporting & Dashboards</option>
                        <option value="Cost Control & Tax Strategy">Cost Control & Tax Strategy</option>
                        <option value="General Financial Consultation">General Financial Consultation</option>
                      </select>
                    </div>

                    <div>
                      <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
                        How can we help your business? *
                      </label>
                      <textarea
                        name="message"
                        required
                        rows={4}
                        value={formData.message}
                        onChange={handleChange}
                        placeholder="Briefly describe your current business size, financial goals, or requirements..."
                        className="w-full px-4 py-3 rounded-xl bg-slate-50 border border-slate-200 text-slate-900 placeholder-slate-400 focus:outline-none focus:border-[#C9A84C] focus:bg-white transition-colors text-sm"
                      />
                    </div>

                    <button
                      type="submit"
                      disabled={status.loading}
                      className="w-full py-4 rounded-xl text-sm font-bold uppercase tracking-wider bg-gradient-to-r from-[#E8C96A] via-[#C9A84C] to-[#A68735] text-[#0D1F3C] shadow-lg hover:shadow-xl hover:scale-[1.01] active:scale-[0.99] transition-all flex items-center justify-center gap-2 disabled:opacity-50"
                    >
                      {status.loading ? (
                        <span>Sending Request...</span>
                      ) : (
                        <>
                          <span>Submit Consultation Request</span>
                          <Send size={16} />
                        </>
                      )}
                    </button>
                  </form>
                )}
              </div>
            </AnimatedSection>
          </div>

          {/* Right Column: Direct Contact Cards */}
          <div className="lg:col-span-5 space-y-6">
            <AnimatedSection delay={0.2}>
              <div className="bg-white border border-slate-200 rounded-3xl p-6 sm:p-8 space-y-6 shadow-xl">
                <h3 className="font-serif font-bold text-xl text-[#0D1F3C] border-b border-slate-100 pb-4">
                  Direct Contact Info
                </h3>

                <div className="space-y-5">
                  <a
                    href={`tel:${company.phone}`}
                    className="flex items-start gap-4 p-4 rounded-2xl bg-slate-50 border border-slate-200 hover:border-[#C9A84C] transition-colors group"
                  >
                    <div className="w-12 h-12 rounded-xl bg-[#0D1F3C] text-[#E8C96A] flex items-center justify-center shrink-0 shadow-md">
                      <Phone size={22} />
                    </div>
                    <div>
                      <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Phone Support</span>
                      <p className="font-bold text-[#0D1F3C] text-base mt-0.5">{company.phone}</p>
                      <span className="text-[11px] text-[#A68735] font-semibold">Mon - Sat: 9:30 AM - 7:00 PM</span>
                    </div>
                  </a>

                  <a
                    href={`mailto:${company.email}`}
                    className="flex items-start gap-4 p-4 rounded-2xl bg-slate-50 border border-slate-200 hover:border-[#C9A84C] transition-colors group"
                  >
                    <div className="w-12 h-12 rounded-xl bg-[#0D1F3C] text-[#E8C96A] flex items-center justify-center shrink-0 shadow-md">
                      <Mail size={22} />
                    </div>
                    <div>
                      <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Email Inquiry</span>
                      <p className="font-bold text-[#0D1F3C] text-base mt-0.5">{company.email}</p>
                      <span className="text-[11px] text-slate-500 font-medium">Guaranteed response within 24h</span>
                    </div>
                  </a>

                  <div className="flex items-start gap-4 p-4 rounded-2xl bg-slate-50 border border-slate-200">
                    <div className="w-12 h-12 rounded-xl bg-[#0D1F3C] text-[#E8C96A] flex items-center justify-center shrink-0 shadow-md">
                      <MapPin size={22} />
                    </div>
                    <div>
                      <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Service Coverage</span>
                      <p className="font-bold text-[#0D1F3C] text-base mt-0.5">{company.location}</p>
                      <span className="text-[11px] text-slate-500 font-medium">Pan-India Virtual CFO Advisory</span>
                    </div>
                  </div>
                </div>

                {/* WhatsApp Chat CTA */}
                <div className="pt-4 border-t border-slate-100">
                  <a
                    href={`https://wa.me/${company.whatsapp}?text=Hello%20Shree%20Siya%20Team,%20I%20would%20like%20to%20inquire%20about%20your%20Virtual%20CFO%20services.`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="w-full py-3.5 px-4 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs uppercase tracking-wider flex items-center justify-center gap-2 shadow-lg transition-colors"
                  >
                    <MessageSquare size={16} />
                    <span>Chat Directly on WhatsApp</span>
                  </a>
                </div>
              </div>
            </AnimatedSection>
          </div>

        </div>

      </div>
    </section>
  );
}
