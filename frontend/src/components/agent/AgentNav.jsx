import { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  MessageSquare,
  Building2,
  PanelLeft,
  Bot,
  Globe,
  ChevronDown,
  Check,
  LayoutDashboard,
  LayoutGrid,
  ArrowUpRight,
  Sparkles,
  Coins,
  AlertTriangle,
} from 'lucide-react';
import { getAgentUsageStats } from '../../services/api';

export default function AgentNav({
  selectedConversation,
  messagesCount,
  selectedCompany,
  companies = [],
  onSelectCompany,
  onToggleSidebar,
  activeAgent,
  usageRefreshKey,
}) {
  const navigate = useNavigate();
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const dropdownRef = useRef(null);
  const [usageStats, setUsageStats] = useState(null);

  // Fetch usage stats on mount and whenever usageRefreshKey changes (after each AI response)
  useEffect(() => {
    let cancelled = false;
    getAgentUsageStats()
      .then((data) => { if (!cancelled && data) setUsageStats(data); })
      .catch(() => {});
    return () => { cancelled = true; };
  }, [usageRefreshKey]);

  // Close dropdown on click outside
  useEffect(() => {
    function handleClickOutside(event) {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setDropdownOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleSelectGeneral = () => {
    onSelectCompany(null);
    setDropdownOpen(false);
  };

  const handleSelectSpecificCompany = (company) => {
    onSelectCompany(company);
    setDropdownOpen(false);
  };

  const handleGoToDashboard = () => {
    navigate('/');
  };

  const currentCompanyName = selectedCompany?.name || selectedCompany?.company_name;

  return (
    <div className="h-14 flex items-center justify-between px-4 md:px-6 border-b border-white/[0.08] bg-[#0c1322]/90 backdrop-blur-md sticky top-0 z-20 shrink-0">
      <div className="flex items-center gap-3 min-w-0">
        {/* Mobile sidebar toggle button */}
        <button
          onClick={onToggleSidebar}
          className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/[0.08] transition-colors md:hidden cursor-pointer"
          title="Toggle conversation list"
        >
          <PanelLeft size={18} />
        </button>

        {/* Conversation Title & Icon */}
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="flex items-center justify-center w-7 h-7 rounded-lg bg-sky-500/10 border border-sky-500/20 shrink-0">
            <MessageSquare size={14} className="text-sky-400" />
          </div>
          <h2 className="text-[14px] font-semibold text-slate-100 tracking-tight truncate max-w-[200px] sm:max-w-[320px] md:max-w-[420px]">
            {selectedConversation?.title || 'CFO Lens AI Assistant'}
          </h2>
        </div>

        {messagesCount > 0 && (
          <span className="hidden sm:inline-flex text-[11px] font-medium text-slate-400 bg-white/[0.04] border border-white/[0.08] px-2 py-0.5 rounded-full">
            {messagesCount} {messagesCount === 1 ? 'message' : 'messages'}
          </span>
        )}
      </div>

      {/* Right details: Conditional 'Go to Dashboard' / 'Workspace' + Company Dropdown + Active Agent badge */}
      <div className="flex items-center gap-2.5 shrink-0">
        {/* 'Go to Dashboard' Button — ONLY shown when a specific company is selected */}
        {selectedCompany ? (
          <button
            onClick={handleGoToDashboard}
            title={`Go to ${currentCompanyName} Dashboard`}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[12px] font-semibold text-sky-300 bg-sky-500/10 hover:bg-sky-500/20 border border-sky-500/30 hover:border-sky-400/60 shadow-sm transition-all duration-200 cursor-pointer active:scale-95 group"
          >
            <LayoutDashboard size={13} className="text-sky-400 group-hover:rotate-6 transition-transform" />
            <span className="hidden sm:inline">Go to Dashboard</span>
            <ArrowUpRight size={12} className="text-sky-400 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-transform" />
          </button>
        ) : (
          <button
            onClick={() => navigate('/select-company')}
            title="Return to Workspace Selector"
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[12px] font-semibold text-slate-300 bg-white/[0.04] hover:bg-white/[0.08] border border-white/[0.08] hover:border-white/20 shadow-sm transition-all duration-200 cursor-pointer active:scale-95 group"
          >
            <LayoutGrid size={13} className="text-slate-400 group-hover:text-white transition-colors" />
            <span className="hidden sm:inline">Workspace</span>
          </button>
        )}

        {/* Company / General Dropdown Switcher */}
        <div className="relative" ref={dropdownRef}>
          <button
            onClick={() => setDropdownOpen((prev) => !prev)}
            className={`flex items-center gap-1.5 text-[12px] font-medium px-2.5 py-1.5 rounded-lg border transition-all cursor-pointer ${
              selectedCompany
                ? 'text-slate-200 bg-sky-950/40 border-sky-800/50 hover:border-sky-500/50 hover:bg-sky-900/40'
                : 'text-emerald-300 bg-emerald-950/30 border-emerald-800/40 hover:border-emerald-500/50 hover:bg-emerald-900/30'
            }`}
          >
            {selectedCompany ? (
              <Building2 size={13} className="text-sky-400 shrink-0" />
            ) : (
              <Globe size={13} className="text-emerald-400 shrink-0" />
            )}
            <span className="truncate max-w-[140px] sm:max-w-[200px] font-semibold">
              {currentCompanyName || 'General'}
            </span>
            <ChevronDown
              size={13}
              className={`text-slate-400 transition-transform duration-200 ${dropdownOpen ? 'rotate-180' : ''}`}
            />
          </button>

          {/* Dropdown Menu Modal / Popover */}
          {dropdownOpen && (
            <div className="absolute right-0 mt-2 w-64 rounded-xl bg-[#0f172a]/95 backdrop-blur-xl border border-white/10 shadow-2xl p-1.5 z-50 animate-fadeIn">
              <div className="px-2 py-1 text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                Select Context
              </div>

              {/* General Option */}
              <button
                onClick={handleSelectGeneral}
                className={`w-full flex items-center justify-between px-2.5 py-2 rounded-lg text-xs font-medium transition-colors cursor-pointer ${
                  !selectedCompany
                    ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/25'
                    : 'text-slate-300 hover:bg-white/[0.06] hover:text-white'
                }`}
              >
                <div className="flex items-center gap-2 min-w-0">
                  <div className="w-5 h-5 rounded-md bg-emerald-500/10 flex items-center justify-center shrink-0">
                    <Globe size={12} className="text-emerald-400" />
                  </div>
                  <div className="text-left truncate">
                    <div className="font-semibold text-slate-100">General</div>
                    <div className="text-[10px] text-slate-400 truncate">Global CFO AI & Web Search</div>
                  </div>
                </div>
                {!selectedCompany && <Check size={14} className="text-emerald-400 shrink-0" />}
              </button>

              {/* Divider */}
              {companies.length > 0 && (
                <div className="border-t border-white/[0.08] my-1.5" />
              )}

              {/* Companies List */}
              {companies.length > 0 && (
                <div className="px-2 py-1 text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                  Companies
                </div>
              )}

              <div className="max-h-56 overflow-y-auto space-y-0.5 custom-scrollbar">
                {companies.map((company) => {
                  const isSelected = Boolean(
                    selectedCompany &&
                      ((selectedCompany.company_id && selectedCompany.company_id === company.company_id) ||
                        (selectedCompany.id && selectedCompany.id === company.id) ||
                        (selectedCompany.name && selectedCompany.name === company.name))
                  );

                  return (
                    <button
                      key={company.company_id || company.id || company.name}
                      onClick={() => handleSelectSpecificCompany(company)}
                      className={`w-full flex items-center justify-between px-2.5 py-2 rounded-lg text-xs font-medium transition-colors cursor-pointer ${
                        isSelected
                          ? 'bg-sky-500/15 text-sky-300 border border-sky-500/25'
                          : 'text-slate-300 hover:bg-white/[0.06] hover:text-white'
                      }`}
                    >
                      <div className="flex items-center gap-2 min-w-0">
                        <div className="w-5 h-5 rounded-md bg-sky-500/10 flex items-center justify-center shrink-0">
                          <Building2 size={12} className="text-sky-400" />
                        </div>
                        <span className="truncate text-left font-medium text-slate-200">
                          {company.name || company.company_name}
                        </span>
                      </div>
                      {isSelected && <Check size={14} className="text-sky-400 shrink-0" />}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        {/* Active Agent Badge */}
        <div className="hidden sm:flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-indigo-300 bg-indigo-500/10 border border-indigo-500/25 px-2.5 py-1 rounded-lg">
          <Bot size={13} className="text-indigo-400" />
          <span>{activeAgent || 'Auto'}</span>
        </div>

        {/* ── Claude API Credit Widget ─────────────────────────── */}
        {usageStats && (() => {
          const pct = usageStats.budget_usd > 0
            ? (usageStats.remaining_usd / usageStats.budget_usd) * 100
            : 100;
          const isLow = pct < 20;
          const isCritical = pct < 5;
          const barColor = isCritical
            ? 'bg-red-500'
            : isLow
              ? 'bg-orange-400'
              : 'bg-emerald-400';
          const textColor = isCritical
            ? 'text-red-400'
            : isLow
              ? 'text-orange-400'
              : 'text-emerald-400';
          const borderColor = isCritical
            ? 'border-red-500/30'
            : isLow
              ? 'border-orange-400/30'
              : 'border-emerald-500/20';
          const bgColor = isCritical
            ? 'bg-red-500/10'
            : isLow
              ? 'bg-orange-400/10'
              : 'bg-emerald-500/8';

          return (
            <div
              title={`Budget: $${usageStats.budget_usd.toFixed(2)} | Spent: $${usageStats.total_spent_usd.toFixed(4)} | Last call: $${usageStats.last_call_cost_usd.toFixed(5)}\nTotal calls: ${usageStats.total_calls}`}
              className={`hidden md:flex items-center gap-1.5 px-2 py-1 rounded-lg border ${bgColor} ${borderColor} cursor-default select-none`}
            >
              {isLow
                ? <AlertTriangle size={11} className={textColor} />
                : <Coins size={11} className={textColor} />}
              <span className={`text-[11px] font-bold tabular-nums ${textColor}`}>
                ${usageStats.remaining_usd.toFixed(3)}
              </span>
            </div>
          );
        })()}
      </div>
    </div>
  );
}
