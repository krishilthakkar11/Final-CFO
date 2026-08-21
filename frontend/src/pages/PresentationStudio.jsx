import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Presentation, ArrowLeft, ExternalLink, RefreshCw, LayoutDashboard, Bot, Sparkles, CheckCircle2, AlertCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function PresentationStudio() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [isOnline, setIsOnline] = useState(true);
  const [checking, setChecking] = useState(false);
  const [iframeKey, setIframeKey] = useState(Date.now());

  const studioUrl = import.meta.env.VITE_PRESENTON_URL || 'https://presenton-6p8z.onrender.com';

  const checkConnection = async () => {
    setChecking(true);
    try {
      // Simple fetch probe (no-cors mode to verify reachability)
      await fetch(studioUrl, { mode: 'no-cors' });
      setIsOnline(true);
    } catch (err) {
      console.warn('Presenton engine check failed:', err);
      setIsOnline(false);
    } finally {
      setChecking(false);
    }
  };

  useEffect(() => {
    checkConnection();
  }, []);

  const handleReload = () => {
    setIframeKey(Date.now());
    checkConnection();
  };

  return (
    <div className="flex flex-col h-screen w-full bg-[#090d16] text-white overflow-hidden select-none">
      {/* Top Header Bar */}
      <header className="h-14 px-4 md:px-6 bg-[#0c1322]/95 border-b border-white/[0.08] backdrop-blur-md flex items-center justify-between z-20 shrink-0">
        {/* Left: Brand + Title */}
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate('/select-company')}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white/[0.04] hover:bg-white/[0.08] border border-white/[0.08] text-slate-300 hover:text-white text-xs font-medium transition-all cursor-pointer shadow-sm"
            title="Back to Workspace Hub"
          >
            <ArrowLeft size={14} />
            <span>Workspace</span>
          </button>

          <div className="h-4 w-[1px] bg-white/10 hidden sm:block" />

          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500/20 to-sky-500/20 border border-sky-500/30 flex items-center justify-center text-sky-400 shadow-sm">
              <Presentation size={17} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-semibold text-sm text-white tracking-wide">Presentation Studio</span>
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-gradient-to-r from-sky-500/10 to-indigo-500/10 text-sky-300 border border-sky-500/20">
                  <Sparkles size={10} /> AI Engine
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Center/Right Status & Navigation */}
        <div className="flex items-center gap-2">
          {/* Status Dot */}
          <div className="hidden md:flex items-center gap-2 px-3 py-1 rounded-full bg-white/[0.03] border border-white/[0.06] text-xs">
            <span className={`w-2 h-2 rounded-full ${isOnline ? 'bg-emerald-400 shadow-[0_0_8px_#34d399]' : 'bg-amber-400'}`} />
            <span className="text-slate-300 text-[11px]">
              {isOnline ? 'Presenton Engine Online' : 'Engine Standby'}
            </span>
          </div>

          <button
            onClick={handleReload}
            className="p-2 rounded-lg bg-white/[0.04] hover:bg-white/[0.08] border border-white/[0.08] text-slate-300 hover:text-white transition-colors cursor-pointer"
            title="Refresh Studio Frame"
          >
            <RefreshCw size={14} className={checking ? 'animate-spin' : ''} />
          </button>

          <a
            href={studioUrl}
            target="_blank"
            rel="noreferrer"
            className="hidden sm:flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white/[0.04] hover:bg-white/[0.08] border border-white/[0.08] text-slate-300 hover:text-white text-xs font-medium transition-all cursor-pointer"
            title="Open Presenton in full standalone tab"
          >
            <ExternalLink size={13} />
            <span>Open in Tab</span>
          </a>

          <div className="h-4 w-[1px] bg-white/10 hidden sm:block" />

          {/* Quick Jump Links */}
          <button
            onClick={() => navigate('/agent')}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-indigo-500/10 hover:bg-indigo-500/20 border border-indigo-500/25 text-indigo-300 text-xs font-medium transition-all cursor-pointer"
          >
            <Bot size={13} />
            <span className="hidden sm:inline">AI Agent</span>
          </button>

          <button
            onClick={() => navigate('/')}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-sky-500/10 hover:bg-sky-500/20 border border-sky-500/25 text-sky-300 text-xs font-medium transition-all cursor-pointer"
          >
            <LayoutDashboard size={13} />
            <span className="hidden sm:inline">Dashboard</span>
          </button>
        </div>
      </header>

      {/* Main Studio Frame Container */}
      <main className="flex-1 w-full h-full relative bg-[#070b13] overflow-hidden">
        <iframe
          key={iframeKey}
          src={studioUrl}
          title="Presenton Presentation Studio"
          className="w-full h-full border-0"
          allow="clipboard-read; clipboard-write; microphone"
        />

        {/* Fallback Overlay if connection is unreachable */}
        {!isOnline && (
          <div className="absolute inset-0 bg-[#090d16]/95 backdrop-blur-md flex items-center justify-center p-6 z-10">
            <div className="max-w-md w-full p-6 rounded-2xl bg-[#0f172a] border border-white/10 shadow-2xl text-center flex flex-col items-center gap-4">
              <div className="w-12 h-12 rounded-2xl bg-amber-500/10 border border-amber-500/30 flex items-center justify-center text-amber-400">
                <AlertCircle size={24} />
              </div>
              <div>
                <h3 className="text-base font-semibold text-white">Presenton Engine Waking Up</h3>
                <p className="text-xs text-slate-400 mt-1 leading-relaxed">
                  The presentation engine is currently connecting or waking up on Render. This may take a few seconds on first load.
                </p>
                <div className="mt-3 p-2.5 rounded-xl bg-black/40 border border-white/10 text-center font-mono text-[11px] text-sky-300 select-all break-all">
                  {studioUrl}
                </div>
              </div>
              <button
                onClick={handleReload}
                className="w-full py-2.5 rounded-xl bg-gradient-to-r from-sky-500 to-indigo-600 hover:from-sky-400 hover:to-indigo-500 text-white text-xs font-semibold shadow-lg transition-all cursor-pointer"
              >
                Retry Connection
              </button>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
