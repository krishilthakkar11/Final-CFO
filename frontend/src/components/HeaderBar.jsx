import { useState } from 'react';
import { useDashboard } from '../hooks/useDashboardData';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import ExportDropdown from './ExportDropdown';

const PRESETS = ['Current Year', 'FY 25-26', 'FY 24-25', 'FY 23-24', 'FY 22-23', 'FY 21-22', 'FY 20-21'];

export default function HeaderBar() {
  const { user, logout, isAdmin } = useAuth();
  const navigate = useNavigate();
  const [isExportOpen, setIsExportOpen] = useState(false);

  const {
    companies,
    selectedCompany,
    setSelectedCompany,
    fromDate,
    toDate,
    activePreset,
    setPreset,
    setCustomDates,
    isRefreshing,
    
    // Comparison values
    isCompareActive,
    setIsCompareActive,
    compareFromDate,
    compareToDate,
    compareActivePreset,
    setComparePreset,
    setCompareCustomDates,
  } = useDashboard();

  const handleCompanyChange = (e) => {
    const company = companies.find((c) => c.company_id === e.target.value);
    if (company) setSelectedCompany(company);
  };

  return (
    <header className="bg-white border-b border-tally-slate/10 flex flex-col sticky top-0 z-50 w-full transition-all duration-300">
      {/* Primary Row */}
      <div className="h-14 flex items-center justify-between px-6 w-full gap-4">
        {/* Zone 1 (Left): Company Context & Metadata */}
        <div className="flex items-center gap-3">
          {companies.length > 1 && (
            <select
              className="font-sans text-xs font-bold text-[#0d253d] bg-white border border-[#a8c3de] rounded-lg py-1.5 px-3 outline-none transition-colors duration-150 focus:border-primary cursor-pointer hover:border-primary shadow-2xs min-w-[220px]"
              value={selectedCompany?.company_id || ''}
              onChange={handleCompanyChange}
            >
              {companies.map((c) => (
                <option key={c.company_id} value={c.company_id}>
                  {c.name}
                </option>
              ))}
            </select>
          )}

          {/* Books Starting Year Metadata */}
          {selectedCompany?.start_date && (
            <div className="hidden sm:flex items-center gap-1.5 bg-sky-50/80 border border-sky-150 px-2.5 py-1 rounded-lg text-xs shadow-2xs">
              <span className="text-[10px] uppercase font-bold text-sky-600/80 tracking-wider">Books From</span>
              <span className="font-extrabold text-sky-700 font-sans tabular-nums">
                {new Date(selectedCompany.start_date).getFullYear()}
              </span>
            </div>
          )}
        </div>

        {/* Zone 2 (Center): Date & Period Controls */}
        <div className="flex items-center gap-3 bg-slate-50/80 border border-slate-200/70 p-1 rounded-xl shadow-2xs">
          {/* Compare Period Toggle */}
          <label className="inline-flex items-center gap-1.5 cursor-pointer select-none py-1 px-2.5 bg-white border border-slate-200 hover:bg-slate-50 rounded-lg transition-colors shadow-2xs">
            <input
              type="checkbox"
              className="w-3.5 h-3.5 rounded text-primary border-slate-300 focus:ring-primary accent-[#0d253d]"
              checked={isCompareActive}
              onChange={(e) => setIsCompareActive(e.target.checked)}
            />
            <span className="text-xs font-semibold text-slate-700">Compare Period</span>
          </label>

          {/* Primary Period Preset Dropdown */}
          <div className="flex items-center gap-1.5">
            {isCompareActive && (
              <span className="text-[10px] font-extrabold text-[#0d253d] uppercase bg-sky-50 border border-sky-200 px-1.5 py-0.5 rounded-md">
                Period A
              </span>
            )}
            <select
              className="font-sans text-xs font-bold text-[#0d253d] bg-white border border-[#a8c3de] rounded-lg py-1.5 px-3 outline-none transition-all duration-150 focus:border-primary cursor-pointer hover:border-primary shadow-2xs"
              value={activePreset || 'custom'}
              onChange={(e) => {
                if (e.target.value !== 'custom') {
                  setPreset(e.target.value);
                }
              }}
            >
              {activePreset === null && (
                <option value="custom">Custom Period A</option>
              )}
              {PRESETS.map((preset) => (
                <option key={preset} value={preset}>
                  {preset}
                </option>
              ))}
            </select>
          </div>

          {/* Custom Date Inputs */}
          <div className="flex items-center gap-1.5">
            <input
              type="date"
              className="font-sans text-xs font-medium text-[#0d253d] bg-white border border-[#a8c3de] rounded-lg py-1 px-2.5 outline-none transition-colors duration-150 focus:border-primary tabular-nums shadow-2xs min-w-[125px]"
              value={fromDate}
              onChange={(e) => setCustomDates(e.target.value, toDate)}
            />
            <span className="text-[11px] font-semibold text-slate-400">to</span>
            <input
              type="date"
              className="font-sans text-xs font-medium text-[#0d253d] bg-white border border-[#a8c3de] rounded-lg py-1 px-2.5 outline-none transition-colors duration-150 focus:border-primary tabular-nums shadow-2xs min-w-[125px]"
              value={toDate}
              onChange={(e) => setCustomDates(fromDate, e.target.value)}
            />
          </div>
        </div>

        {/* Zone 3 (Right): Export + Live Sync */}
        <div className="flex items-center gap-2">
          {/* Export PDF Button */}
          <div className="relative">
            <button
              onClick={() => setIsExportOpen(!isExportOpen)}
              className="inline-flex items-center justify-center gap-1.5 bg-white hover:bg-[#f6f9fc] text-[#0d253d] text-xs font-bold h-8 px-4 rounded-pill border border-[#a8c3de] cursor-pointer transition-all duration-150 active:scale-95 shadow-2xs leading-none"
            >
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                <polyline points="7 10 12 15 17 10" />
                <line x1="12" y1="15" x2="12" y2="3" />
              </svg>
              Export PDF
              <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" className={`transition-transform duration-200 ${isExportOpen ? 'rotate-180' : ''}`}>
                <polyline points="6 9 12 15 18 9" />
              </svg>
            </button>
            {isExportOpen && (
              <ExportDropdown onClose={() => setIsExportOpen(false)} />
            )}
          </div>

          <button className="inline-flex items-center justify-center gap-1.5 bg-[#0d253d] hover:bg-[#08192a] text-white text-xs font-bold h-8 px-4 rounded-pill border-none cursor-pointer transition-all duration-150 active:scale-95 shadow-md leading-none">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <polyline points="23 4 23 10 17 10" />
              <path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10" />
            </svg>
            Live Sync
          </button>
        </div>
      </div>

      {/* Comparison Baseline Row */}
      {isCompareActive && (
        <div className="h-12 border-t border-tally-slate/10 bg-slate-50 flex items-center justify-between px-8 w-full animate-slideDown">
          <div className="flex items-center gap-2">
            <div className="w-2.5 h-2.5 rounded-full bg-slate-400 animate-pulse" />
            <span className="text-xs font-semibold text-slate-500">
              Comparison Baseline Period
            </span>
          </div>

          <div className="flex items-center gap-4">
            <span className="text-[10px] font-bold text-slate-500 uppercase bg-slate-200/80 border border-slate-300 px-1.5 py-0.5 rounded">
              Baseline Period B
            </span>

            {/* Presets for Period B */}
            <select
              className="font-sans text-xs font-semibold text-[#0d253d] bg-white border border-[#a8c3de] rounded-[6px] py-1 px-2.5 outline-none transition-all duration-150 focus:border-slate-500 cursor-pointer hover:border-slate-500"
              value={compareActivePreset || 'custom'}
              onChange={(e) => {
                if (e.target.value !== 'custom') {
                  setComparePreset(e.target.value);
                }
              }}
            >
              {compareActivePreset === null && (
                <option value="custom">Custom Period B</option>
              )}
              {PRESETS.map((preset) => (
                <option key={preset} value={preset}>
                  {preset}
                </option>
              ))}
            </select>

            {/* Custom Range for Period B */}
            <div className="flex items-center gap-2">
              <input
                type="date"
                className="font-sans text-xs font-light text-[#0d253d] bg-white border border-[#a8c3de] rounded-[6px] py-1 px-2 outline-none transition-colors duration-150 focus:border-slate-500 tabular-nums min-w-[120px]"
                value={compareFromDate}
                onChange={(e) => setCompareCustomDates(e.target.value, compareToDate)}
              />
              <span className="text-xs text-tally-muted">to</span>
              <input
                type="date"
                className="font-sans text-xs font-light text-[#0d253d] bg-white border border-[#a8c3de] rounded-[6px] py-1 px-2 outline-none transition-colors duration-150 focus:border-slate-500 tabular-nums min-w-[120px]"
                value={compareToDate}
                onChange={(e) => setCompareCustomDates(compareFromDate, e.target.value)}
              />
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
