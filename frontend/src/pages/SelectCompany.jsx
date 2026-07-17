import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useDashboard } from '../hooks/useDashboardData';

export default function SelectCompany() {
  const { user, logout } = useAuth();
  const { companies, setSelectedCompany } = useDashboard();
  const navigate = useNavigate();

  const [searchQuery, setSearchQuery] = useState('');
  const [isOpen, setIsOpen] = useState(false);
  const [selected, setSelected] = useState(null);
  const dropdownRef = useRef(null);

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

  // Filter companies based on search
  const filtered = companies.filter((c) =>
    c.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col font-sans select-none relative overflow-hidden">
      {/* Background radial gradient glow elements matching CFO Lens light theme */}
      <div className="absolute top-[-20%] left-[-20%] w-[60%] h-[60%] rounded-full bg-[#0d9488]/5 blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-20%] right-[-20%] w-[60%] h-[60%] rounded-full bg-indigo-500/5 blur-[120px] pointer-events-none" />

      {/* Header bar (Logout option) */}
      <div className="flex items-center justify-between px-8 py-5 border-b border-slate-200/60 bg-white shadow-sm z-10">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 bg-gradient-to-tr from-[#0d9488] to-[#0f766e] rounded-lg flex items-center justify-center shadow-md shadow-teal-500/10">
            <svg className="w-5 h-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 002 2h2a2 2 0 002-2z" />
            </svg>
          </div>
          <span className="text-base font-bold text-slate-800 tracking-[-0.3px]">CFO Lens V2</span>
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
        <div className="text-center max-w-[600px] mb-10">
          <h1 className="text-3xl font-extrabold text-slate-800 tracking-tight mb-2">
            Welcome, <span className="text-teal-600">@{user?.username}</span>
          </h1>
          <p className="text-slate-500 text-sm md:text-base">
            Search and select a company workspace to load your executive dashboard.
          </p>
        </div>

        {companies.length > 0 ? (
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
                  placeholder="Type to search e.g. AUM INFRA"
                  className="w-full bg-white border border-slate-200 focus:border-teal-500 focus:ring-4 focus:ring-teal-500/10 outline-none rounded-xl pl-11 pr-10 py-3.5 text-sm text-slate-800 placeholder-slate-400 transition-all font-sans shadow-sm"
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

              {/* Search results dropdown panel */}
              {isOpen && (
                <div className="absolute left-0 right-0 mt-2 bg-white border border-slate-200 rounded-xl shadow-xl z-50 max-h-[260px] overflow-y-auto font-sans">
                  {filtered.length > 0 ? (
                    filtered.map((c) => (
                      <div
                        key={c.company_id}
                        onClick={() => handleSelect(c)}
                        className={`px-4 py-3.5 text-sm border-b border-slate-50 last:border-b-0 cursor-pointer transition-colors flex items-center justify-between ${
                          selected?.company_id === c.company_id
                            ? 'bg-teal-50 text-teal-700 font-semibold'
                            : 'text-slate-700 hover:bg-slate-50'
                        }`}
                      >
                        <div className="flex items-center gap-3">
                          <svg className={`w-4 h-4 ${selected?.company_id === c.company_id ? 'text-teal-600' : 'text-slate-400'}`} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                            <path strokeLinecap="round" strokeLinejoin="round" d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2-2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
                          </svg>
                          <span>{c.name}</span>
                        </div>
                        {selected?.company_id === c.company_id && (
                          <svg className="w-4 h-4 text-teal-600 animate-pulse" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="3">
                            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                          </svg>
                        )}
                      </div>
                    ))
                  ) : (
                    <div className="px-4 py-6 text-center text-slate-400 text-xs italic">
                      No matching company workspaces found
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
                  ? 'bg-[#0d9488] hover:bg-[#0f766e] active:bg-[#115e59] shadow-lg shadow-teal-500/10 hover:translate-y-[-1px]'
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
