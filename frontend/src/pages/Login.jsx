import React, { useState } from 'react';
import { useNavigate, useLocation, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

function ShreeSiyaLogo({ className = "w-14 h-14" }) {
  return (
    <div className={`relative bg-white rounded-2xl p-2.5 shadow-xl border border-slate-100/90 flex items-center justify-center shrink-0 overflow-hidden ${className}`}>
      <img
        src="/shree_siya_logo_white.jpg"
        alt="Shree Siya Logo"
        className="w-full h-full object-contain rounded-xl transform scale-105"
      />
    </div>
  );
}

export default function Login() {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  // Redirect back to the requested page or default to Overview page
  const from = location.state?.from?.pathname || '/';

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!username.trim() || !password.trim()) {
      setError('Username and password are required');
      return;
    }

    setError('');
    setLoading(true);

    try {
      await login(username.trim(), password.trim());
      navigate(from, { replace: true });
    } catch (err) {
      setError(err.message || 'Login failed. Please check your credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#f4f7fa] relative overflow-hidden font-sans p-4 md:p-8 select-none">
      {/* Signature CFO Lens Background Radial Glowing Orbs */}
      <div className="absolute top-[-15%] left-[-10%] w-[55%] h-[55%] rounded-full bg-[#0d253d]/10 blur-[140px] pointer-events-none" />
      <div className="absolute bottom-[-15%] right-[-10%] w-[55%] h-[55%] rounded-full bg-sky-500/10 blur-[140px] pointer-events-none" />
      <div className="absolute top-[30%] right-[20%] w-[35%] h-[35%] rounded-full bg-indigo-500/5 blur-[120px] pointer-events-none" />

      {/* Split Executive Card Container */}
      <div className="relative w-full max-w-[1020px] bg-white rounded-3xl border border-slate-200/90 shadow-[0_25px_60px_-15px_rgba(13,37,61,0.15)] overflow-hidden grid grid-cols-1 md:grid-cols-12 min-h-[620px]">
        
        {/* Left Panel: Royal Navy Signature Theme (#0d253d) (5 Cols) */}
        <div className="md:col-span-5 bg-gradient-to-br from-[#0d253d] via-[#091c2f] to-[#040e18] p-8 md:p-11 text-white flex flex-col justify-between relative overflow-hidden">
          
          {/* Subtle Glass & Glow Background Effects */}
          <div className="absolute top-[-20%] right-[-20%] w-72 h-72 bg-sky-400/10 rounded-full blur-3xl pointer-events-none" />
          <div className="absolute bottom-[-20%] left-[-20%] w-72 h-72 bg-indigo-500/10 rounded-full blur-3xl pointer-events-none" />

          {/* Top Brand Section */}
          <div className="relative z-10">
            {/* Header Badge */}
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-sky-500/15 border border-sky-400/25 text-sky-200 text-[11px] font-bold uppercase tracking-wider mb-6">
              <span className="w-2 h-2 rounded-full bg-emerald-400" />
              Virtual CFO Services
            </div>

            {/* Shree Siya Brand Logo & Title */}
            <div className="flex items-center gap-4 mb-5">
              <ShreeSiyaLogo className="w-14 h-14 md:w-16 md:h-16" />
              <div>
                <h1 className="text-2xl md:text-3xl font-black tracking-tight text-white font-sans uppercase leading-none">
                  Shree Siya
                </h1>
                <p className="text-[11px] font-bold text-sky-200/90 uppercase tracking-[2px] mt-1">
                  Virtual CFO & ERP Platform
                </p>
              </div>
            </div>

            {/* 6 Virtual CFO Services Pointers */}
            <ul className="space-y-5 text-xs md:text-sm text-sky-100 font-semibold mt-8 md:mt-10">
              <li className="flex items-center gap-3">
                <span className="w-2 h-2 rounded-full bg-sky-400 shadow-sm shrink-0" />
                <div className="w-6 h-6 rounded-lg bg-sky-400/20 border border-sky-300/30 flex items-center justify-center text-sky-300 shrink-0">
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                </div>
                <span>Financial Planning & Analysis</span>
              </li>

              <li className="flex items-center gap-3">
                <span className="w-2 h-2 rounded-full bg-sky-400 shadow-sm shrink-0" />
                <div className="w-6 h-6 rounded-lg bg-sky-400/20 border border-sky-300/30 flex items-center justify-center text-sky-300 shrink-0">
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
                  </svg>
                </div>
                <span>Budgeting & Forecasting</span>
              </li>

              <li className="flex items-center gap-3">
                <span className="w-2 h-2 rounded-full bg-sky-400 shadow-sm shrink-0" />
                <div className="w-6 h-6 rounded-lg bg-sky-400/20 border border-sky-300/30 flex items-center justify-center text-sky-300 shrink-0">
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
                <span>Cash Flow Management</span>
              </li>

              <li className="flex items-center gap-3">
                <span className="w-2 h-2 rounded-full bg-sky-400 shadow-sm shrink-0" />
                <div className="w-6 h-6 rounded-lg bg-sky-400/20 border border-sky-300/30 flex items-center justify-center text-sky-300 shrink-0">
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M11 3.055A9.001 9.001 0 1020.945 13H11V3.055z" />
                    <path strokeLinecap="round" strokeLinejoin="round" d="M20.488 9H15V3.512A9.025 9.025 0 0120.488 9z" />
                  </svg>
                </div>
                <span>KPI Reporting & Dashboards</span>
              </li>

              <li className="flex items-center gap-3">
                <span className="w-2 h-2 rounded-full bg-sky-400 shadow-sm shrink-0" />
                <div className="w-6 h-6 rounded-lg bg-sky-400/20 border border-sky-300/30 flex items-center justify-center text-sky-300 shrink-0">
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 002 2h2a2 2 0 002-2z" />
                  </svg>
                </div>
                <span>Cost Control & Profitability</span>
              </li>

              <li className="flex items-center gap-3">
                <span className="w-2 h-2 rounded-full bg-sky-400 shadow-sm shrink-0" />
                <div className="w-6 h-6 rounded-lg bg-sky-400/20 border border-sky-300/30 flex items-center justify-center text-sky-300 shrink-0">
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                  </svg>
                </div>
                <span>Strategic Business Advisory</span>
              </li>
            </ul>
          </div>

          {/* Bottom Security Footer */}
          <div className="relative z-10 pt-6 mt-auto border-t border-white/10 flex items-center justify-between">
            <div className="flex items-center gap-2 text-[11px] font-extrabold text-sky-200 uppercase tracking-wider">
              <svg className="w-4 h-4 text-sky-300" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
              </svg>
              <span>ENCRYPTED ENTERPRISE PLATFORM</span>
            </div>
            <span className="text-[10px] text-sky-200 font-mono font-extrabold bg-sky-900/50 px-2.5 py-0.5 rounded-full border border-sky-400/30">
              V2.0
            </span>
          </div>
        </div>

        {/* Right Form Panel (7 Cols) */}
        <div className="md:col-span-7 bg-white p-8 md:p-14 flex flex-col justify-center">
          <div className="max-w-[430px] w-full mx-auto">
            
            {/* Header Title */}
            <div className="mb-8">
              <h2 className="text-2xl md:text-3xl font-black text-[#0d253d] tracking-tight">
                Welcome Back
              </h2>
              <p className="text-xs md:text-sm text-slate-500 font-medium mt-1 pb-4 border-b border-slate-100">
                Sign in using your authorized company credentials.
              </p>
            </div>

            {/* Error Message Alert */}
            {error && (
              <div className="mb-6 p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-600 text-xs font-semibold leading-relaxed flex items-start gap-2.5 shadow-sm animate-fadeIn">
                <svg className="w-4 h-4 text-rose-500 shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <span>{error}</span>
              </div>
            )}

            {/* Form */}
            <form onSubmit={handleSubmit} className="flex flex-col gap-5">
              
              {/* Username Input */}
              <div className="flex flex-col gap-1.5">
                <label className="text-xs font-extrabold text-[#0d253d] uppercase tracking-wider">
                  Username or Email
                </label>
                <div className="relative flex items-center">
                  <input
                    type="text"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    disabled={loading}
                    placeholder="Enter your username or email"
                    className="w-full bg-[#f8fafc] border border-slate-200 focus:border-[#0d253d] focus:bg-white focus:ring-4 focus:ring-[#0d253d]/10 outline-none rounded-xl px-4 py-3.5 text-sm text-[#0d253d] font-semibold placeholder-slate-400 transition-all"
                  />
                </div>
              </div>

              {/* Password Input with Show/Hide Toggle */}
              <div className="flex flex-col gap-1.5">
                <div className="flex justify-between items-center">
                  <label className="text-xs font-extrabold text-[#0d253d] uppercase tracking-wider">
                    Password
                  </label>
                </div>
                <div className="relative flex items-center">
                  <input
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    disabled={loading}
                    placeholder="Enter your password"
                    className="w-full bg-[#f8fafc] border border-slate-200 focus:border-[#0d253d] focus:bg-white focus:ring-4 focus:ring-[#0d253d]/10 outline-none rounded-xl pl-4 pr-11 py-3.5 text-sm text-[#0d253d] font-semibold placeholder-slate-400 transition-all"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((prev) => !prev)}
                    className="absolute right-3.5 text-slate-400 hover:text-[#0d253d] focus:outline-none cursor-pointer transition-colors p-1"
                    title={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? (
                      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                        <path strokeLinecap="round" strokeLinejoin="round" d="M13.875 18.825A10.05 10.05 0 0112 19c-7 0-11-8-11-8a18.45 18.45 0 015.06-5.94M9.9 4.24A9.12 9.12 0 0112 4c7 0 11 8 11 8a18.5 18.5 0 01-2.16 3.19m-6.72-1.07a3 3 0 11-4.24-4.24M1 1l22 22" />
                      </svg>
                    ) : (
                      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                        <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                        <path strokeLinecap="round" strokeLinejoin="round" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                      </svg>
                    )}
                  </button>
                </div>

                {/* Forgot Password Link */}
                <div className="flex justify-end mt-1">
                  <Link 
                    to="/forgot-password" 
                    className="text-xs font-bold text-sky-600 hover:text-[#0d253d] transition-colors"
                  >
                    Forgot Password?
                  </Link>
                </div>
              </div>

              {/* Submit Button */}
              <button
                type="submit"
                disabled={loading}
                className="w-full bg-[#0d253d] hover:bg-[#133758] active:bg-[#071929] disabled:opacity-50 text-white font-extrabold text-sm rounded-xl py-3.5 transition-all shadow-xl shadow-[#0d253d]/20 flex items-center justify-center gap-2 cursor-pointer mt-3 tracking-wide"
              >
                {loading ? (
                  <>
                    <svg className="animate-spin h-5 w-5 text-white" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                    </svg>
                    Authenticating...
                  </>
                ) : (
                  <>
                    <span>Sign In to Executive Suite</span>
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
                      <path strokeLinecap="round" strokeLinejoin="round" d="M14 5l7 7m0 0l-7 7m7-7H3" />
                    </svg>
                  </>
                )}
              </button>
            </form>

          </div>
        </div>

      </div>
    </div>
  );
}
