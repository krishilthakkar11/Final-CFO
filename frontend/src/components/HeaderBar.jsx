import { useState, useEffect } from 'react';
import { useDashboard } from '../hooks/useDashboardData';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import { LayoutGrid } from 'lucide-react';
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

  // --- Buffered date state for Period A ---
  const [localFrom, setLocalFrom] = useState(fromDate);
  const [localTo, setLocalTo] = useState(toDate);

  // Sync local buffer when context dates change (e.g. preset selected)
  useEffect(() => {
    setLocalFrom(fromDate);
    setLocalTo(toDate);
  }, [fromDate, toDate]);

  const hasPendingA = localFrom !== fromDate || localTo !== toDate;

  const applyPeriodA = () => {
    setCustomDates(localFrom, localTo);
  };

  // --- Buffered date state for Period B ---
  const [localCompFrom, setLocalCompFrom] = useState(compareFromDate);
  const [localCompTo, setLocalCompTo] = useState(compareToDate);

  useEffect(() => {
    setLocalCompFrom(compareFromDate);
    setLocalCompTo(compareToDate);
  }, [compareFromDate, compareToDate]);

  const hasPendingB = localCompFrom !== compareFromDate || localCompTo !== compareToDate;

  const applyPeriodB = () => {
    setCompareCustomDates(localCompFrom, localCompTo);
  };

  const handleCompanyChange = (e) => {
    const company = companies.find((c) => c.company_id === e.target.value);
    if (company) setSelectedCompany(company);
  };

  return (
    <header className="bg-white border-b border-tally-slate/10 flex flex-col sticky top-0 z-50 w-full transition-all duration-300">
      {/* Primary Row */}
      <div className="h-14 flex items-center justify-between px-6 w-full gap-4">
        {/* Zone 1 (Left): Company Context & Metadata */}
        <div className="flex items-center gap-2.5 shrink-0">
          {/* Workspace Switcher Button */}
          <button
            onClick={() => navigate('/select-company')}
            title="Return to Workspace Hub"
            className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-slate-50 hover:bg-slate-100 border border-slate-200/90 text-slate-700 hover:text-[#0d253d] text-xs font-semibold transition-all duration-150 cursor-pointer shadow-2xs hover:border-slate-300 active:scale-95"
          >
            <LayoutGrid size={13} className="text-slate-500" />
            <span className="text-[11.5px]">Workspace</span>
          </button>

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

          {/* Books Starting Year — sitting right beside company name */}
          {selectedCompany?.start_date && (
            <div className="hidden sm:flex items-center gap-1 bg-sky-50/80 border border-sky-150 px-2 py-1 rounded-md text-[10px] shadow-2xs whitespace-nowrap">
              <span className="uppercase font-bold text-sky-600/80 tracking-wider">Books From</span>
              <span className="font-extrabold text-sky-700 font-sans tabular-nums">
                {new Date(selectedCompany.start_date).getFullYear()}
              </span>
            </div>
          )}
        </div>

        {/* Zone 2 (Center): Date & Period Controls (Expanded to cover top bar) */}
        <div className="flex-1 flex items-center justify-center max-w-[850px] mx-2">
          <div className="w-full flex items-center justify-between gap-3 bg-slate-50/80 border border-slate-200/70 p-1.5 rounded-xl shadow-2xs px-3.5">
            {/* Compare Period Toggle */}
            <label className="inline-flex items-center gap-1.5 cursor-pointer select-none py-1 px-2.5 bg-white border border-slate-200 hover:bg-slate-50 rounded-lg transition-colors shadow-2xs whitespace-nowrap">
              <input
                type="checkbox"
                className="w-3.5 h-3.5 rounded text-primary border-slate-300 focus:ring-primary accent-[#0d253d]"
                checked={isCompareActive}
                onChange={(e) => setIsCompareActive(e.target.checked)}
              />
              <span className="text-xs font-semibold text-slate-700">Compare</span>
            </label>

            {/* Primary Period Preset Dropdown */}
            <div className="flex items-center gap-1.5">
              {isCompareActive && (
                <span className="text-[10px] font-extrabold text-[#0d253d] uppercase bg-sky-50 border border-sky-200 px-1.5 py-0.5 rounded-md whitespace-nowrap">
                  Period A
                </span>
              )}
              <select
                className="font-sans text-xs font-bold text-[#0d253d] bg-white border border-[#a8c3de] rounded-lg py-1.5 px-3.5 outline-none transition-all duration-150 focus:border-primary cursor-pointer hover:border-primary shadow-2xs min-w-[110px]"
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
            <div className="flex items-center gap-2">
              <input
                type="date"
                className={`font-sans text-xs font-medium text-[#0d253d] bg-white border rounded-lg py-1.5 px-3 outline-none transition-colors duration-150 tabular-nums shadow-2xs min-w-[135px] ${
                  hasPendingA ? 'border-amber-400 ring-2 ring-amber-100' : 'border-[#a8c3de] focus:border-primary'
                }`}
                value={localFrom}
                onChange={(e) => setLocalFrom(e.target.value)}
              />
              <span className="text-[11px] font-semibold text-slate-400">to</span>
              <input
                type="date"
                className={`font-sans text-xs font-medium text-[#0d253d] bg-white border rounded-lg py-1.5 px-3 outline-none transition-colors duration-150 tabular-nums shadow-2xs min-w-[135px] ${
                  hasPendingA ? 'border-amber-400 ring-2 ring-amber-100' : 'border-[#a8c3de] focus:border-primary'
                }`}
                value={localTo}
                onChange={(e) => setLocalTo(e.target.value)}
              />
              {hasPendingA ? (
                <button
                  onClick={applyPeriodA}
                  title="Apply date range"
                  className="inline-flex items-center justify-center gap-1 bg-[#0d253d] hover:bg-[#08192a] text-white text-[11px] font-bold h-7 px-3 rounded-lg border-none cursor-pointer transition-all duration-150 active:scale-95 shadow-md leading-none animate-fade-in whitespace-nowrap"
                >
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
                    <polyline points="20 6 9 17 4 12" />
                  </svg>
                  OK
                </button>
              ) : null}
            </div>
          </div>
        </div>

        {/* Zone 3 (Right): Export */}
        <div className="flex items-center gap-2 shrink-0">
          <div className="relative">
            <button
              onClick={() => setIsExportOpen(!isExportOpen)}
              className="inline-flex items-center justify-center gap-1.5 bg-[#0d253d] hover:bg-[#08192a] text-white text-xs font-bold h-8 px-4 rounded-pill border-none cursor-pointer transition-all duration-150 active:scale-95 shadow-md leading-none"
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

            {/* Custom Range for Period B — buffered with OK button */}
            <div className="flex items-center gap-2">
              <input
                type="date"
                className={`font-sans text-xs font-light text-[#0d253d] bg-white border rounded-[6px] py-1 px-2 outline-none transition-colors duration-150 tabular-nums min-w-[120px] ${
                  hasPendingB ? 'border-amber-400 ring-2 ring-amber-100' : 'border-[#a8c3de] focus:border-slate-500'
                }`}
                value={localCompFrom}
                onChange={(e) => setLocalCompFrom(e.target.value)}
              />
              <span className="text-xs text-tally-muted">to</span>
              <input
                type="date"
                className={`font-sans text-xs font-light text-[#0d253d] bg-white border rounded-[6px] py-1 px-2 outline-none transition-colors duration-150 tabular-nums min-w-[120px] ${
                  hasPendingB ? 'border-amber-400 ring-2 ring-amber-100' : 'border-[#a8c3de] focus:border-slate-500'
                }`}
                value={localCompTo}
                onChange={(e) => setLocalCompTo(e.target.value)}
              />
              {hasPendingB ? (
                <button
                  onClick={applyPeriodB}
                  title="Apply comparison date range"
                  className="inline-flex items-center justify-center gap-1 bg-[#0d253d] hover:bg-[#08192a] text-white text-[11px] font-bold h-7 px-3 rounded-lg border-none cursor-pointer transition-all duration-150 active:scale-95 shadow-md leading-none animate-fade-in"
                >
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
                    <polyline points="20 6 9 17 4 12" />
                  </svg>
                  OK
                </button>
              ) : null}
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
