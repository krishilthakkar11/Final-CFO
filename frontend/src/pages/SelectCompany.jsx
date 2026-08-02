import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useDashboard } from '../hooks/useDashboardData';
import * as api from '../services/api';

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

  const handleLaunch = () => {
    if (selected) {
      setSelectedCompany(selected);
      navigate('/');
    }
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
        handleLaunch();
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
        handleLaunch();
      }
    } else if (e.key === 'Escape') {
      setIsOpen(false);
    }
  };


  return (
    <div className="min-h-screen bg-slate-50 flex flex-col font-sans select-none relative overflow-hidden">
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

      {/* Background radial gradient glow elements matching CFO Lens light theme */}
      <div className="absolute top-[-20%] left-[-20%] w-[60%] h-[60%] rounded-full bg-[#0d253d]/5 blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-20%] right-[-20%] w-[60%] h-[60%] rounded-full bg-indigo-500/5 blur-[120px] pointer-events-none" />

      {/* Header bar (Logout option) */}
      <div className="flex items-center justify-between px-8 py-5 border-b border-slate-200/60 bg-white shadow-sm z-10">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 bg-white rounded-lg p-1 border border-slate-200/90 shadow-md flex items-center justify-center overflow-hidden shrink-0">
            <img src="/shree_siya_logo_white.jpg" alt="Shree Siya Logo" className="w-full h-full object-contain rounded" />
          </div>
          <span className="text-base font-black text-[#0d253d] uppercase tracking-wider">Shree Siya</span>
        </div>
        <button
          onClick={handleLogout}
          className="text-xs font-semibold text-slate-500 hover:text-rose-600 transition-all border border-slate-200 hover:border-rose-100 rounded-lg px-3.5 py-1.5 bg-white cursor-pointer shadow-sm hover:shadow-md"
        >
          Sign Out
        </button>
      </div>

      {/* Main Workspace Selection Area */}
      <div className="flex-1 flex flex-col items-center justify-center p-6 md:p-12 z-10 w-full max-w-[700px] mx-auto">
        <div className="flex flex-col items-center text-center max-w-[600px] mb-10">
          
          {/* Big Profile Avatar Component */}
          <div className="relative mb-4 flex flex-col items-center">
            <div
              onClick={handleAvatarClick}
              title="Click for profile photo options"
              className="relative w-36 h-36 md:w-44 md:h-44 rounded-full border-4 border-white shadow-2xl bg-[#0d253d] cursor-pointer group flex items-center justify-center select-none transition-all duration-200 hover:scale-105"
            >
              {avatar ? (
                <img
                  src={avatar}
                  alt="User Profile Avatar"
                  className="w-full h-full rounded-full object-cover"
                />
              ) : (
                <div className="w-full h-full rounded-full bg-[#0d253d] flex items-center justify-center text-white font-extrabold text-4xl md:text-5xl tracking-wider">
                  {user?.username ? user.username.substring(0, 2).toUpperCase() : 'CL'}
                </div>
              )}

              {/* Hover Camera Icon Overlay */}
              <div className="absolute inset-0 rounded-full bg-black/40 opacity-0 group-hover:opacity-100 flex flex-col items-center justify-center transition-opacity duration-150 text-white gap-1">
                <svg className="w-8 h-8" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z" />
                  <circle cx="12" cy="13" r="4" />
                </svg>
                <span className="text-xs font-bold uppercase tracking-wider">Edit</span>
              </div>
            </div>

            {/* Profile Dropdown Options Menu */}
            {showMenu && (
              <>
                <div className="fixed inset-0 z-[110]" onClick={() => setShowMenu(false)} />
                <div className="absolute top-44 z-[120] bg-white border border-slate-200 rounded-xl shadow-xl py-1.5 w-44 text-xs text-slate-700 font-semibold animate-fadeIn">
                  <button
                    onClick={handleViewClick}
                    className="w-full text-left px-3.5 py-2 hover:bg-slate-100 flex items-center gap-2.5 cursor-pointer"
                  >
                    <svg className="w-4 h-4 text-slate-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                      <circle cx="12" cy="12" r="3" />
                    </svg>
                    View Photo
                  </button>
                  <button
                    onClick={handleUploadClick}
                    className="w-full text-left px-3.5 py-2 hover:bg-slate-100 flex items-center gap-2.5 cursor-pointer"
                  >
                    <svg className="w-4 h-4 text-slate-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z" />
                      <circle cx="12" cy="13" r="4" />
                    </svg>
                    Change Photo
                  </button>
                  {avatar && (
                    <button
                      onClick={handleRemovePhoto}
                      className="w-full text-left px-3.5 py-2 hover:bg-rose-50 text-rose-600 flex items-center gap-2.5 cursor-pointer border-t border-slate-100 mt-1"
                    >
                      <svg className="w-4 h-4 text-rose-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                        <polyline points="3 6 5 6 21 6" />
                        <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                      </svg>
                      Remove Photo
                    </button>
                  )}
                </div>
              </>
            )}
          </div>

          <h1 className="text-3xl font-extrabold text-slate-800 tracking-tight mb-2">
            Welcome, <span className="text-[#0d253d]">{user?.username}</span>
          </h1>
          <p className="text-slate-500 text-sm md:text-base">
            Search and select a company workspace to load your executive dashboard.
          </p>
        </div>

        {isCompaniesLoading ? (
          <div className="w-full max-w-[550px] flex flex-col items-center justify-center p-8 gap-3 bg-white border border-slate-200/80 rounded-2xl shadow-sm animate-pulse">
            <svg className="animate-spin h-7 w-7 text-[#0d253d]" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
            </svg>
            <span className="text-slate-500 text-xs font-semibold tracking-wide">Loading available workspaces...</span>
          </div>
        ) : companies.length > 0 ? (
          <div className="w-full flex flex-col items-center gap-4">
            
            {/* Search Dropdown / Combobox */}
            <div ref={dropdownRef} className="relative w-full max-w-[550px]">
              <label className="text-[11px] font-bold text-slate-400 tracking-[0.3px] uppercase block mb-1.5 ml-1">
                Company Workspace
              </label>
              
              <div className="relative">
                {/* Search Input Box */}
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
                  placeholder="Type to search e.g. AUM INFRA"
                  className="w-full bg-white border border-slate-200 focus:border-[#0d253d] focus:ring-4 focus:ring-[#0d253d]/10 outline-none rounded-xl pl-11 pr-10 py-3.5 text-sm text-slate-800 placeholder-slate-400 transition-all font-sans shadow-sm"
                />
                
                {/* Left Search Icon */}
                <div className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400">
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                  </svg>
                </div>

                {/* Right Arrow/Dropdown Indicator */}
                <div 
                  onClick={() => setIsOpen(!isOpen)} 
                  className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 cursor-pointer transition-colors"
                >
                  <svg className={`w-4 h-4 transition-transform duration-200 ${isOpen ? 'rotate-180' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
                  </svg>
                </div>
              </div>

              {/* Search results dropdown panel with custom scrollbar */}
              {isOpen && (
                <div className="absolute left-0 right-0 mt-2 bg-white border border-slate-200 rounded-xl shadow-2xl z-50 overflow-hidden font-sans">
                  <div className="max-h-[260px] overflow-y-auto custom-dropdown-scrollbar">
                    {filtered.length > 0 ? (
                      filtered.map((c, index) => {
                        const isHighlighted = index === highlightedIndex;
                        const isSelected = selected?.company_id === c.company_id;
                        return (
                          <div
                            key={c.company_id}
                            ref={(el) => (itemRefs.current[index] = el)}
                            onClick={() => handleSelect(c)}
                            onMouseEnter={() => setHighlightedIndex(index)}
                            className={`px-4 py-3.5 text-sm border-b border-slate-50 last:border-b-0 cursor-pointer transition-colors flex items-center justify-between ${
                              isHighlighted
                                ? 'bg-sky-100/90 text-[#0d253d] font-semibold border-l-4 border-[#0d253d]'
                                : isSelected
                                ? 'bg-sky-50 text-[#0d253d] font-semibold'
                                : 'text-slate-700 hover:bg-slate-50'
                            }`}
                          >
                            <div className="flex items-center gap-3">
                              <svg className={`w-4 h-4 ${isSelected || isHighlighted ? 'text-[#0d253d]' : 'text-slate-400'}`} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                                <path strokeLinecap="round" strokeLinejoin="round" d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2-2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
                              </svg>
                              <span>{c.name}</span>
                            </div>
                            {isSelected ? (
                              <svg className="w-4 h-4 text-[#0d253d]" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="3">
                                <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                              </svg>
                            ) : isHighlighted ? (
                              <span className="text-[10px] font-bold uppercase tracking-wider text-sky-700 bg-sky-200/80 px-1.5 py-0.5 rounded">
                                Press ↵
                              </span>
                            ) : null}
                          </div>
                        );
                      })
                    ) : (
                      <div className="px-4 py-6 text-center text-slate-400 text-xs italic">
                        No matching company workspaces found
                      </div>
                    )}
                  </div>
                  {filtered.length > 0 && (
                    <div className="px-4 py-1.5 bg-slate-50 border-t border-slate-100 text-[11px] font-medium text-slate-400 flex items-center justify-between">
                      <span className="flex items-center gap-1">
                        <kbd className="px-1.5 py-0.5 text-[10px] font-semibold bg-white border border-slate-200 rounded shadow-2xs">↑</kbd>
                        <kbd className="px-1.5 py-0.5 text-[10px] font-semibold bg-white border border-slate-200 rounded shadow-2xs">↓</kbd>
                        to navigate
                      </span>
                      <span className="flex items-center gap-1">
                        <kbd className="px-1.5 py-0.5 text-[10px] font-semibold bg-white border border-slate-200 rounded shadow-2xs">↵ Enter</kbd>
                        to select
                      </span>
                    </div>
                  )}
                </div>
              )}

            </div>

            {/* Launch Workspace Button */}
            <button
              onClick={handleLaunch}
              disabled={!selected}
              className={`w-full max-w-[550px] py-4 rounded-xl text-white font-bold text-sm transition-all flex items-center justify-center gap-2 cursor-pointer mt-3 ${
                selected
                  ? 'bg-[#0d253d] hover:bg-[#08192a] active:bg-[#05111c] shadow-lg shadow-slate-900/10 hover:translate-y-[-1px]'
                  : 'bg-slate-300 cursor-not-allowed opacity-75'
              }`}
            >
              <span>Launch Workspace</span>
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                <path strokeLinecap="round" strokeLinejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
            </button>
            
          </div>
        ) : (
          <div className="w-full max-w-[500px] p-8 text-center bg-white border border-dashed border-slate-200 rounded-2xl shadow-sm">
            <div className="w-12 h-12 bg-slate-50 border border-slate-100 rounded-xl flex items-center justify-center text-slate-400 mx-auto mb-4">
              <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.5">
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
            </div>
            <h3 className="text-base font-bold text-slate-800">No workspaces assigned</h3>
            <p className="text-xs text-slate-400 mt-2 max-w-[300px] mx-auto leading-relaxed">
              Your account does not have any company workspaces mapped yet. Please contact the Main Administrator to assign companies.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
