import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useDashboard } from '../hooks/useDashboardData';
import * as api from '../services/api';
import { Building2, Presentation, Bot, Sparkles, ArrowRight, Search, ChevronDown, Check, LogOut, ShieldCheck, Zap } from 'lucide-react';

export default function SelectCompany() {
  const { user, logout, updateUserAvatar } = useAuth();
  const { companies, setSelectedCompany, isCompaniesLoading } = useDashboard();
  const navigate = useNavigate();

  const [searchQuery, setSearchQuery] = useState('');
  const [isOpen, setIsOpen] = useState(false);
  const [selected, setSelected] = useState(null);
  const [highlightedIndex, setHighlightedIndex] = useState(-1);
  const dropdownRef = useRef(null);
  const itemRefs = useRef([]);

  const avatar = user?.avatar_url || localStorage.getItem('user_avatar') || null;
  const [showMenu, setShowMenu] = useState(false);
  const [isViewing, setIsViewing] = useState(false);
  const fileInputRef = useRef(null);

  const handleAvatarClick = () => {
    setShowMenu((prev) => !prev);
  };

  const handleUploadClick = () => {
    setShowMenu(false);
    if (fileInputRef.current) {
      fileInputRef.current.click();
    }
  };

  const handleViewClick = () => {
    setShowMenu(false);
    setIsViewing(true);
  };

  const handleRemovePhoto = async () => {
    setShowMenu(false);
    localStorage.removeItem('user_avatar');
    if (updateUserAvatar) updateUserAvatar(null);
    try {
      await api.updateProfilePicture(null);
    } catch (err) {
      console.error('Failed to remove avatar:', err);
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      if (file.size > 5 * 1024 * 1024) {
        alert('Please select an image smaller than 5MB.');
        return;
      }
      const reader = new FileReader();
      reader.onload = async (event) => {
        const base64Data = event.target.result;
        localStorage.setItem('user_avatar', base64Data);
        if (updateUserAvatar) updateUserAvatar(base64Data);
        try {
          await api.updateProfilePicture(base64Data);
        } catch (err) {
          console.error('Failed to upload avatar:', err);
        }
      };
      reader.readAsDataURL(file);
    }
  };

  // Filter companies based on search
  const filtered = companies.filter((c) =>
    c.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  // Close dropdown on click outside
  useEffect(() => {
    function handleClickOutside(event) {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setIsOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Update highlighted index when search query changes or dropdown opens
  useEffect(() => {
    if (filtered.length > 0 && isOpen) {
      setHighlightedIndex(0);
    } else {
      setHighlightedIndex(-1);
    }
  }, [searchQuery, isOpen, companies.length]);

  // Smoothly scroll highlighted item into view
  useEffect(() => {
    if (isOpen && highlightedIndex >= 0 && itemRefs.current[highlightedIndex]) {
      itemRefs.current[highlightedIndex].scrollIntoView({
        block: 'nearest',
        behavior: 'smooth',
      });
    }
  }, [highlightedIndex, isOpen]);

  const handleSelect = (company) => {
    setSelected(company);
    setSearchQuery(company.name);
    setIsOpen(false);
  };

  const handleLaunchDashboard = () => {
    if (selected) {
      setSelectedCompany(selected);
      navigate('/');
    }
  };

  const handleLaunchAgent = () => {
    setSelectedCompany(null);
    navigate('/agent');
  };

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const handleKeyDown = (e) => {
    if (!isOpen) {
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        setIsOpen(true);
        setHighlightedIndex(0);
        e.preventDefault();
      } else if (e.key === 'Enter' && selected) {
        handleLaunchDashboard();
      }
      return;
    }

    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setHighlightedIndex((prev) => (prev < filtered.length - 1 ? prev + 1 : 0));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setHighlightedIndex((prev) => (prev > 0 ? prev - 1 : filtered.length - 1));
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (highlightedIndex >= 0 && highlightedIndex < filtered.length) {
        handleSelect(filtered[highlightedIndex]);
      } else if (selected) {
        handleLaunchDashboard();
      }
    } else if (e.key === 'Escape') {
      setIsOpen(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#f8fafc] flex flex-col font-sans select-none relative overflow-x-hidden">
      {/* Hidden File Input for Profile Picture Upload */}
      <input
        type="file"
        ref={fileInputRef}
        onChange={handleFileChange}
        accept="image/*"
        className="hidden"
      />

      {/* Enlarged Photo Lightbox Modal */}
      {isViewing && (
        <div
          className="fixed inset-0 z-[200] bg-slate-900/80 backdrop-blur-md flex items-center justify-center p-4"
          onClick={() => setIsViewing(false)}
        >
          <div className="relative bg-white p-4 rounded-2xl shadow-2xl flex flex-col items-center animate-scaleIn max-w-sm" onClick={(e) => e.stopPropagation()}>
            <button
              onClick={() => setIsViewing(false)}
              className="absolute -top-3 -right-3 bg-slate-800 text-white w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold shadow-md hover:bg-slate-900 cursor-pointer"
            >
              ✕
            </button>
            <div className="w-64 h-64 rounded-full overflow-hidden border-4 border-[#0d253d] shadow-lg relative flex items-center justify-center bg-slate-100">
              {avatar ? (
                <img
                  src={avatar}
                  alt="Enlarged Profile Avatar"
                  className="w-full h-full object-cover transition-transform duration-500 hover:scale-105"
                />
              ) : (
                <div className="w-full h-full bg-[#0d253d] flex items-center justify-center text-white font-bold text-4xl">
                  {user?.username ? user.username.substring(0, 2).toUpperCase() : 'CL'}
                </div>
              )}
            </div>
            <span className="mt-3 text-base font-bold text-slate-800">{user?.username}</span>
            <span className="text-xs text-[#0d253d] font-semibold uppercase tracking-wider mt-0.5">{user?.role || 'User'}</span>
          </div>
        </div>
      )}

      {/* Ambient Background Glows */}
      <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] rounded-full bg-sky-200/30 blur-[140px] pointer-events-none" />
      <div className="absolute top-[20%] right-[-10%] w-[45%] h-[45%] rounded-full bg-indigo-200/25 blur-[140px] pointer-events-none" />
      <div className="absolute bottom-[-10%] left-[25%] w-[50%] h-[50%] rounded-full bg-sky-100/30 blur-[140px] pointer-events-none" />

      {/* Top Header Bar */}
      <header className="flex items-center justify-between px-6 md:px-10 py-4 border-b border-slate-200/70 bg-white/80 backdrop-blur-md shadow-xs z-20">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 bg-white rounded-lg p-1 border border-slate-200 shadow-sm flex items-center justify-center overflow-hidden shrink-0">
            <img src="/shree_siya_logo_white.jpg" alt="Logo" className="w-full h-full object-contain rounded" />
          </div>
          <div>
            <span className="text-sm font-black text-[#0d253d] uppercase tracking-wider block">CFO Lens</span>
            <span className="text-[10px] text-slate-400 font-semibold tracking-wide uppercase block">Executive Workspace</span>
          </div>
        </div>

        {/* User Info & Sign Out */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2.5 px-3 py-1.5 rounded-xl bg-slate-50 border border-slate-200/80 text-xs">
            <div className="w-6 h-6 rounded-full bg-[#0d253d] text-white font-bold text-[10px] flex items-center justify-center overflow-hidden">
              {avatar ? <img src={avatar} alt="avatar" className="w-full h-full object-cover" /> : user?.username?.substring(0, 2).toUpperCase()}
            </div>
            <span className="font-semibold text-slate-700 hidden sm:inline">{user?.username}</span>
          </div>

          <button
            onClick={handleLogout}
            className="flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-rose-600 transition-all border border-slate-200 hover:border-rose-200 rounded-xl px-3.5 py-1.5 bg-white cursor-pointer shadow-2xs hover:shadow-xs"
          >
            <LogOut size={13} />
            <span className="hidden sm:inline">Sign Out</span>
          </button>
        </div>
      </header>

      {/* Main Workspace Hub Area */}
      <main className="flex-1 flex flex-col items-center justify-center p-6 md:p-10 z-10 w-full max-w-6xl mx-auto">
        {/* Hub Title Banner */}
        <div className="text-center max-w-2xl mb-8 md:mb-12">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-sky-100 text-sky-800 border border-sky-200 mb-3 shadow-2xs">
            <Sparkles size={12} className="text-sky-600" />
            <span>Unified Executive Workspace</span>
          </div>
          <h1 className="text-3xl md:text-4xl font-extrabold text-slate-900 tracking-tight">
            Where would you like to begin?
          </h1>
          <p className="text-slate-500 text-sm md:text-base mt-2 leading-relaxed">
            Select a company to view financial analytics, launch the AI presentation studio, or chat with your CFO agent.
          </p>
        </div>

        {/* 3-Card Workspace Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 w-full items-stretch">
          
          {/* CARD 1: Financial Analytics Dashboard */}
          <div className="flex flex-col justify-between bg-white rounded-3xl border border-slate-200/90 hover:border-sky-500/40 p-6 md:p-7 shadow-lg shadow-slate-900/5 hover:shadow-xl hover:shadow-sky-500/10 transition-all duration-300 group">
            <div>
              <div className="flex items-center justify-between mb-4">
                <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-[#0d253d] to-[#1e3a5f] text-white flex items-center justify-center shadow-md">
                  <Building2 size={22} />
                </div>
                <span className="px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider bg-slate-100 text-slate-600 border border-slate-200">
                  Analytics
                </span>
              </div>

              <h2 className="text-lg font-bold text-slate-900 group-hover:text-[#0d253d] transition-colors">
                Financial Dashboard
              </h2>
              <p className="text-xs text-slate-500 mt-1.5 leading-relaxed">
                Explore real-time P&L, balance sheets, cash flow trends, and accounting ratios from your Tally data.
              </p>

              {/* Company Selection Combobox */}
              <div className="mt-5" ref={dropdownRef}>
                <label className="text-[10.5px] font-bold text-slate-400 uppercase tracking-wider block mb-1">
                  Select Company
                </label>
                
                <div className="relative">
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => {
                      setSearchQuery(e.target.value);
                      setIsOpen(true);
                      if (selected && e.target.value !== selected.name) {
                        setSelected(null);
                      }
                    }}
                    onFocus={() => setIsOpen(true)}
                    onKeyDown={handleKeyDown}
                    placeholder="Search company e.g. AUM INFRA"
                    className="w-full bg-slate-50 border border-slate-200 focus:border-[#0d253d] focus:bg-white focus:ring-3 focus:ring-sky-500/10 outline-none rounded-xl pl-9 pr-8 py-2.5 text-xs text-slate-800 placeholder-slate-400 font-medium transition-all shadow-2xs"
                  />
                  <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                  <div
                    onClick={() => setIsOpen(!isOpen)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 cursor-pointer"
                  >
                    <ChevronDown size={14} className={`transition-transform duration-200 ${isOpen ? 'rotate-180' : ''}`} />
                  </div>
                </div>

                {/* Dropdown Menu */}
                {isOpen && (
                  <div className="relative mt-1">
                    <div className="absolute left-0 right-0 top-0 bg-white border border-slate-200 rounded-xl shadow-2xl z-50 max-h-48 overflow-y-auto">
                      {filtered.length > 0 ? (
                        filtered.map((c, index) => {
                          const isSelected = selected?.company_id === c.company_id;
                          const isHighlighted = index === highlightedIndex;
                          return (
                            <div
                              key={c.company_id}
                              ref={(el) => (itemRefs.current[index] = el)}
                              onClick={() => handleSelect(c)}
                              className={`px-3.5 py-2.5 text-xs border-b border-slate-50 last:border-b-0 cursor-pointer flex items-center justify-between ${
                                isSelected || isHighlighted ? 'bg-sky-50 text-[#0d253d] font-semibold' : 'text-slate-700 hover:bg-slate-50'
                              }`}
                            >
                              <span className="truncate">{c.name}</span>
                              {isSelected && <Check size={14} className="text-sky-600 shrink-0" />}
                            </div>
                          );
                        })
                      ) : (
                        <div className="px-4 py-4 text-center text-slate-400 text-xs italic">
                          No matching companies found
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            </div>

            <button
              onClick={handleLaunchDashboard}
              disabled={!selected}
              className={`w-full mt-6 py-3 rounded-xl text-white font-bold text-xs flex items-center justify-center gap-2 transition-all cursor-pointer shadow-md ${
                selected
                  ? 'bg-[#0d253d] hover:bg-[#163757] shadow-slate-900/10 hover:translate-y-[-1px]'
                  : 'bg-slate-300 text-slate-500 cursor-not-allowed opacity-75'
              }`}
            >
              <span>Enter Dashboard</span>
              <ArrowRight size={14} />
            </button>
          </div>

          {/* CARD 2: AI Presentation Studio */}
          <div className="flex flex-col justify-between bg-white rounded-3xl border border-slate-200/90 hover:border-sky-500/40 p-6 md:p-7 shadow-lg shadow-slate-900/5 hover:shadow-xl hover:shadow-sky-500/10 transition-all duration-300 group">
            <div>
              <div className="flex items-center justify-between mb-4">
                <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-sky-500 to-indigo-600 text-white flex items-center justify-center shadow-md">
                  <Presentation size={22} />
                </div>
                <span className="px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider bg-sky-50 text-sky-700 border border-sky-100">
                  PPT Studio
                </span>
              </div>

              <h2 className="text-lg font-bold text-slate-900 group-hover:text-indigo-600 transition-colors">
                AI Presentation Studio
              </h2>
              <p className="text-xs text-slate-500 mt-1.5 leading-relaxed">
                Build presentations from any text, proposal, or notes with AI templates, visual drag-and-drop canvas, and PowerPoint (.pptx) download.
              </p>

              {/* Feature Highlights */}
              <div className="mt-5 space-y-2 bg-slate-50 rounded-2xl p-3.5 text-xs text-slate-600 font-medium border border-slate-100">
                <div className="flex items-center gap-2 text-slate-700">
                  <span className="w-1.5 h-1.5 rounded-full bg-sky-500" />
                  <span>Executive & Modern Deck Templates</span>
                </div>
                <div className="flex items-center gap-2 text-slate-700">
                  <span className="w-1.5 h-1.5 rounded-full bg-indigo-500" />
                  <span>Drag & Drop Slide Visual Editor</span>
                </div>
                <div className="flex items-center gap-2 text-slate-700">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                  <span>One-Click Editable .PPTX & PDF Export</span>
                </div>
              </div>
            </div>

            <button
              onClick={() => navigate('/presentation-studio')}
              className="w-full mt-6 py-3 rounded-xl bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs flex items-center justify-center gap-2 shadow-md shadow-slate-900/10 hover:translate-y-[-1px] transition-all cursor-pointer"
            >
              <span>Launch Presentation Studio</span>
              <ArrowRight size={14} />
            </button>
          </div>

          {/* CARD 3: CFO AI Agent */}
          <div className="flex flex-col justify-between bg-white rounded-3xl border border-slate-200/90 hover:border-indigo-500/40 p-6 md:p-7 shadow-lg shadow-slate-900/5 hover:shadow-xl hover:shadow-indigo-500/10 transition-all duration-300 group">
            <div>
              <div className="flex items-center justify-between mb-4">
                <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-indigo-500 to-purple-600 text-white flex items-center justify-center shadow-md">
                  <Bot size={22} />
                </div>
                <span className="px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider bg-indigo-50 text-indigo-700 border border-indigo-100">
                  AI Copilot
                </span>
              </div>

              <h2 className="text-lg font-bold text-slate-900 group-hover:text-indigo-600 transition-colors">
                CFO AI Agent
              </h2>
              <p className="text-xs text-slate-500 mt-1.5 leading-relaxed">
                Chat with your financial AI assistant for deep data insights, tax & GST questions, live web search, and auto-generated reports.
              </p>

              {/* Agent Capabilities */}
              <div className="mt-5 space-y-2 bg-slate-50 rounded-2xl p-3.5 text-xs text-slate-600 font-medium border border-slate-100">
                <div className="flex items-center gap-2 text-slate-700">
                  <Zap size={13} className="text-amber-500" />
                  <span>Instant financial answers in plain English</span>
                </div>
                <div className="flex items-center gap-2 text-slate-700">
                  <Sparkles size={13} className="text-indigo-500" />
                  <span>Live internet search & market news</span>
                </div>
                <div className="flex items-center gap-2 text-slate-700">
                  <ShieldCheck size={13} className="text-emerald-500" />
                  <span>Automated PDF health reports</span>
                </div>
              </div>
            </div>

            <button
              onClick={handleLaunchAgent}
              className="w-full mt-6 py-3 rounded-xl bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs flex items-center justify-center gap-2 shadow-md shadow-slate-900/10 hover:translate-y-[-1px] transition-all cursor-pointer"
            >
              <span>Open AI Agent</span>
              <ArrowRight size={14} />
            </button>
          </div>

        </div>
      </main>
    </div>
  );
}
