import React, { useState } from 'react';
import { Link, useSearchParams, useNavigate } from 'react-router-dom';
import { resetPassword } from '../services/api';

export default function ResetPassword() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token');
  const navigate = useNavigate();

  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!token) {
      setError('Invalid reset link token.');
      return;
    }
    if (password.length < 8) {
      setError('Password must be at least 8 characters long.');
      return;
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    setError('');
    setLoading(true);

    try {
      await resetPassword(token, password);
      setSubmitted(true);
    } catch (err) {
      setError(err.message || 'Failed to reset password. The link may have expired.');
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
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
            </svg>
          </div>
          <h2 className="text-2xl font-extrabold text-slate-800 tracking-tight">Reset Password</h2>
          <p className="text-slate-400 text-xs mt-1.5 text-center px-4">
            Enter your new credentials below to finalize your secure account recovery.
          </p>
        </div>

        {!token ? (
          <div className="text-center py-4">
            <div className="bg-rose-50 border border-rose-100 text-rose-600 text-xs rounded-xl p-4 flex items-center gap-2.5 mb-6">
              <svg className="w-5 h-5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
              <span className="text-left font-medium">Missing password reset token. Please check that you clicked the correct link in your email.</span>
            </div>
            <Link
              to="/login"
              className="text-xs font-semibold text-[#0d9488] hover:text-[#0f766e] transition-colors border border-slate-200 hover:border-[#0d9488]/20 rounded-xl px-5 py-2.5 bg-white shadow-sm hover:shadow-md block w-full text-center"
            >
              Back to Sign In
            </Link>
          </div>
        ) : submitted ? (
          <div className="text-center py-4">
            <div className="w-12 h-12 bg-teal-50 border border-teal-100 text-teal-600 rounded-full flex items-center justify-center mx-auto mb-4 animate-bounce">
              <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
            <h3 className="text-base font-bold text-slate-800">Password Reset Completed</h3>
            <p className="text-xs text-slate-500 mt-2 leading-relaxed px-4">
              Your password has been successfully updated. You can now use your new password to sign in.
            </p>
            <div className="mt-8">
              <Link
                to="/login"
                className="text-xs font-semibold text-white bg-[#0d9488] hover:bg-[#0f766e] active:bg-[#115e59] transition-all rounded-xl px-5 py-3 block w-full text-center shadow-md shadow-teal-500/10"
              >
                Sign In Now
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
              <label htmlFor="pass" className="text-[11px] font-bold text-slate-400 tracking-[0.3px] uppercase ml-1">
                New Password
              </label>
              <input
                id="pass"
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Must be at least 8 characters"
                className="w-full bg-white border border-slate-200 focus:border-[#0d9488] focus:ring-4 focus:ring-teal-500/10 outline-none rounded-xl px-4 py-3.5 text-sm text-slate-800 placeholder-slate-400 transition-all font-sans"
              />
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor="confirmPass" className="text-[11px] font-bold text-slate-400 tracking-[0.3px] uppercase ml-1">
                Confirm New Password
              </label>
              <input
                id="confirmPass"
                type="password"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Re-enter your new password"
                className="w-full bg-white border border-slate-200 focus:border-[#0d9488] focus:ring-4 focus:ring-teal-500/10 outline-none rounded-xl px-4 py-3.5 text-sm text-slate-800 placeholder-slate-400 transition-all font-sans"
              />
            </div>

            <button
              type="submit"
              disabled={loading || !password || !confirmPassword}
              className={`w-full py-4 rounded-xl text-white font-bold text-sm transition-all flex items-center justify-center gap-2 cursor-pointer ${
                loading || !password || !confirmPassword
                  ? 'bg-slate-300 cursor-not-allowed opacity-75'
                  : 'bg-[#0d9488] hover:bg-[#0f766e] active:bg-[#115e59] shadow-lg shadow-teal-500/10 hover:translate-y-[-1px]'
              }`}
            >
              {loading ? 'Updating Password...' : 'Save and Reset Password'}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
