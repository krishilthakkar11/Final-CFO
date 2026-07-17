import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { forgotPassword } from '../services/api';

export default function ForgotPassword() {
  const [email, setEmail] = useState('');
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email) return;
    setError('');
    setLoading(true);

    try {
      await forgotPassword(email);
      setSubmitted(true);
    } catch (err) {
      setError(err.message || 'Something went wrong. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#f8fafc] flex flex-col font-sans select-none relative overflow-hidden items-center justify-center p-6">
      {/* Decorative Background Glows */}
      <div className="absolute top-[-20%] left-[-20%] w-[60%] h-[60%] rounded-full bg-[#0d9488]/5 blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-20%] right-[-20%] w-[60%] h-[60%] rounded-full bg-indigo-500/5 blur-[120px] pointer-events-none" />

      <div className="w-full max-w-[450px] bg-white border border-slate-200/60 rounded-2xl shadow-xl shadow-slate-200/40 p-8 md:p-10 z-10 relative">
        {/* Brand Logo Header */}
        <div className="flex flex-col items-center mb-8">
          <div className="w-12 h-12 bg-gradient-to-tr from-[#0d9488] to-[#0f766e] rounded-2xl flex items-center justify-center shadow-lg shadow-teal-500/10 mb-4">
            <svg className="w-6 h-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
              <path strokeLinecap="round" strokeLinejoin="round" d="M15 7a2 2 0 012 2m0 0a2 2 0 01-2 2m0-4a2 2 0 01-2-2m0 0a2 2 0 00-2 2m0 0v12m0 0h6" />
            </svg>
          </div>
          <h2 className="text-2xl font-extrabold text-slate-800 tracking-tight">Forgot Password?</h2>
          <p className="text-slate-400 text-xs mt-1.5 text-center px-4">
            No worries! Enter your email address below and we will send you a secure password reset link.
          </p>
        </div>

        {submitted ? (
          <div className="text-center py-4">
            <div className="w-12 h-12 bg-teal-50 border border-teal-100 text-teal-600 rounded-full flex items-center justify-center mx-auto mb-4">
              <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                <path strokeLinecap="round" strokeLinejoin="round" d="M3 19v-8.93a2 2 0 01.89-1.664l8-5.333a2 2 0 012.22 0l8 5.333A2 2 0 0121 10.07V19M3 19a2 2 0 002 2h14a2 2 0 002-2M3 19l6.75-4.5M21 19l-6.75-4.5M3 10l6.75 4.5M21 10l-6.75 4.5m0 0l-1.14.76a2 2 0 01-2.22 0l-1.14-.76" />
              </svg>
            </div>
            <h3 className="text-base font-bold text-slate-800">Check your inbox</h3>
            <p className="text-xs text-slate-500 mt-2 leading-relaxed px-2">
              If an active account is registered with <strong>{email}</strong>, a password reset link has been dispatched to your email address.
            </p>
            <div className="mt-8">
              <Link
                to="/login"
                className="text-xs font-semibold text-[#0d9488] hover:text-[#0f766e] transition-colors border border-slate-200 hover:border-[#0d9488]/20 rounded-xl px-5 py-2.5 bg-white shadow-sm hover:shadow-md block w-full text-center"
              >
                Back to Sign In
              </Link>
            </div>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="flex flex-col gap-5">
            {error && (
              <div className="bg-rose-50 border border-rose-100 text-rose-600 text-xs rounded-xl p-3.5 flex items-center gap-2.5">
                <svg className="w-4 h-4 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
                <span>{error}</span>
              </div>
            )}

            <div className="flex flex-col gap-1.5">
              <label htmlFor="email" className="text-[11px] font-bold text-slate-400 tracking-[0.3px] uppercase ml-1">
                Email Address
              </label>
              <input
                id="email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="e.g. name@company.com"
                className="w-full bg-white border border-slate-200 focus:border-[#0d9488] focus:ring-4 focus:ring-teal-500/10 outline-none rounded-xl px-4 py-3.5 text-sm text-slate-800 placeholder-slate-400 transition-all font-sans"
              />
            </div>

            <button
              type="submit"
              disabled={loading || !email}
              className={`w-full py-4 rounded-xl text-white font-bold text-sm transition-all flex items-center justify-center gap-2 cursor-pointer ${
                loading || !email
                  ? 'bg-slate-300 cursor-not-allowed opacity-75'
                  : 'bg-[#0d9488] hover:bg-[#0f766e] active:bg-[#115e59] shadow-lg shadow-teal-500/10 hover:translate-y-[-1px]'
              }`}
            >
              {loading ? 'Sending Request...' : 'Send Reset Link'}
            </button>

            <div className="text-center mt-3">
              <Link to="/login" className="text-xs font-semibold text-slate-500 hover:text-[#0d9488] transition-colors">
                Cancel and return to login
              </Link>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
