import { useDashboard } from '../hooks/useDashboardData';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import AuditBadge from './AuditBadge';

const PRESETS = ['FY 25-26', 'FY 24-25', 'FY 23-24', 'FY 22-23', 'FY 21-22', 'FY 20-21'];

export default function HeaderBar() {
  const { user, logout, isAdmin } = useAuth();
  const navigate = useNavigate();

  const {
    companies,
    selectedCompany,
    setSelectedCompany,
    fromDate,
    toDate,
    activePreset,
    setPreset,
    setCustomDates,
    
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
      <div className="h-14 flex items-center justify-between px-8 w-full">
        {/* Left Side Controls */}
        <div className="flex items-center gap-4">
          {/* Company Selector */}
          {companies.length > 1 && (
            <select
              className="font-sans text-[13px] text-[#0d253d] bg-white border border-[#a8c3de] rounded-[6px] py-1.5 px-3 outline-none transition-colors duration-150 focus:border-primary min-w-[180px]"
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

          {/* Audit Badge */}
          <AuditBadge />

          {/* Compare Period Toggle */}
          <label className="inline-flex items-center gap-2 cursor-pointer select-none py-1.5 px-2 bg-slate-50 border border-[#e3e8ee] hover:bg-slate-100 rounded-[6px] transition-colors">
            <input
              type="checkbox"
              className="w-4 h-4 rounded text-primary border-slate-300 focus:ring-primary accent-[#0d9488]"
              checked={isCompareActive}
              onChange={(e) => setIsCompareActive(e.target.checked)}
            />
            <span className="text-xs font-semibold text-slate-700">Compare Period</span>
          </label>

          {/* Primary Period Label & Presets */}
          <div className="flex items-center gap-2">
            {isCompareActive && (
              <span className="text-[10px] font-bold text-[#0d9488] uppercase bg-teal-50 border border-teal-200 px-1.5 py-0.5 rounded">
                Active Period A
              </span>
            )}
            <select
              className="font-sans text-xs font-semibold text-[#0d253d] bg-white border border-[#a8c3de] rounded-[6px] py-1.5 px-3 outline-none transition-all duration-150 focus:border-primary cursor-pointer hover:border-primary"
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

          {/* Custom Date Range */}
          <div className="flex items-center gap-2">
            <input
              type="date"
              className="font-sans text-sm font-light text-[#0d253d] bg-white border border-[#a8c3de] rounded-[6px] py-1.5 px-3 outline-none transition-colors duration-150 focus:border-primary tabular-nums min-w-[130px]"
              value={fromDate}
              onChange={(e) => setCustomDates(e.target.value, toDate)}
            />
            <span className="text-xs text-tally-muted">to</span>
            <input
              type="date"
              className="font-sans text-sm font-light text-[#0d253d] bg-white border border-[#a8c3de] rounded-[6px] py-1.5 px-3 outline-none transition-colors duration-150 focus:border-primary tabular-nums min-w-[130px]"
              value={toDate}
              onChange={(e) => setCustomDates(fromDate, e.target.value)}
            />
          </div>

          {/* Live Sync Button */}
          <button className="inline-flex items-center gap-2 bg-primary text-white text-sm font-normal py-1.5 px-3 rounded-pill border-none cursor-pointer transition-colors duration-150 hover:bg-primary-deep active:bg-primary-press">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <polyline points="23 4 23 10 17 10" />
              <path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10" />
            </svg>
            Live Sync
          </button>
        </div>

        {/* Right Side Info & Profile */}
        <div className="flex items-center gap-4">
          {/* Admin Console Link (if admin) */}
          {isAdmin && (
            <button
              onClick={() => navigate('/admin')}
              className="inline-flex items-center gap-1.5 bg-[#f1f5f9] hover:bg-slate-200 border border-slate-200 text-slate-700 text-xs font-semibold py-1.5 px-3 rounded-pill cursor-pointer transition-colors duration-150"
            >
              Admin Panel
            </button>
          )}

          {/* Books Starting Year */}
          {selectedCompany?.start_date && (
            <div className="flex flex-col items-end border-r border-[#e3e8ee] h-8 justify-center pr-4">
              <span className="text-[9px] uppercase font-bold text-slate-400 tracking-wider leading-none mb-1">Books From</span>
              <span className="text-xs font-bold text-sky-600 bg-sky-50 border border-sky-100 px-1.5 py-0.5 rounded-[4px] font-sans leading-none">
                {new Date(selectedCompany.start_date).getFullYear()}
              </span>
            </div>
          )}

          {/* User Profile Info & Logout */}
          <div className="flex items-center gap-3 pl-1">
            <div className="flex flex-col text-right">
              <span className="text-xs font-semibold text-[#0d253d]">{user?.username}</span>
              <span className="text-[10px] text-slate-500 uppercase tracking-wide font-medium">{user?.role}</span>
            </div>
            <button
              onClick={logout}
              className="p-2 text-slate-400 hover:text-rose-600 transition-colors cursor-pointer"
              title="Sign Out"
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
                <polyline points="16 17 21 12 16 7" />
                <line x1="21" y1="12" x2="9" y2="12" />
              </svg>
            </button>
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
