import { useState, useEffect } from 'react';
import { useDashboard } from '../hooks/useDashboardData';
import * as api from '../services/api';

const REPORT_CARDS = [
  {
    type: 'monthly_health',
    title: 'Monthly Financial Health',
    description: 'Comprehensive business health assessment with key flags and 3-5 high-priority recommendations.',
    icon: (
      <svg className="w-6 h-6 text-indigo-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    ),
    badge: 'AI Core',
    color: 'border-indigo-200 bg-indigo-50/40 hover:border-indigo-400',
    category: 'monthly',
  },
  {
    type: 'expense_analysis',
    title: 'Expense Analysis & Cost Control',
    description: 'Line-item cost breakdown ranking major spend categories and highlighting cost spikes >15%.',
    icon: (
      <svg className="w-6 h-6 text-rose-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    ),
    badge: 'Cost Audit',
    color: 'border-rose-200 bg-rose-50/40 hover:border-rose-400',
    category: 'monthly',
  },
  {
    type: 'revenue_analysis',
    title: 'Revenue Analysis & Trends',
    description: 'Revenue growth trajectory, account concentration risk, and sales channel performance.',
    icon: (
      <svg className="w-6 h-6 text-emerald-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
      </svg>
    ),
    badge: 'Growth Strategy',
    color: 'border-emerald-200 bg-emerald-50/40 hover:border-emerald-400',
    category: 'multi',
  },
  {
    type: 'working_capital',
    title: 'Working Capital & Liquidity',
    description: 'Cash position analysis explaining the profit-vs-cash gap and capital locked in debtors/stock.',
    icon: (
      <svg className="w-6 h-6 text-sky-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 14v3m4-6v6m4-3v3M3 21h18M3 10h18M3 7l9-4 9 4M4 10h16v11H4V10z" />
      </svg>
    ),
    badge: 'Treasury & Cash',
    color: 'border-sky-200 bg-sky-50/40 hover:border-sky-400',
    category: 'monthly',
  },
  {
    type: 'board_summary',
    title: 'Board-Ready Executive Briefing',
    description: 'Concise 1-page status summary designed for board members, partners, and financial investors.',
    icon: (
      <svg className="w-6 h-6 text-purple-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 20H5a2 2 0 01-2-2V6a2 2 0 012-2h10a2 2 0 012 2v1m2 13a2 2 0 01-2-2V7m2 13a2 2 0 002-2V9a2 2 0 00-2-2h-2m-4-3H9M7 16h6M7 8h6v4H7V8z" />
      </svg>
    ),
    badge: 'Executive',
    color: 'border-purple-200 bg-purple-50/40 hover:border-purple-400',
    category: 'multi',
  },
  {
    type: 'trial_balance',
    title: 'Trial Balance Statement',
    description: 'Complete listing of all general ledger accounts with Debit and Credit closing balances.',
    icon: (
      <svg className="w-6 h-6 text-slate-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
      </svg>
    ),
    badge: 'Pure Data',
    color: 'border-slate-200 bg-slate-50/40 hover:border-slate-400',
    category: 'monthly',
  },
];

// Helper to format raw YYYY-MM-DD dates into clean Month / Quarter labels
function formatReportPeriodLabel(fromDateStr, toDateStr) {
  if (!fromDateStr || !toDateStr) return '';
  const fromParts = fromDateStr.split('-');
  const toParts = toDateStr.split('-');

  if (fromParts.length !== 3 || toParts.length !== 3) return `${fromDateStr} to ${toDateStr}`;

  const fromYear = parseInt(fromParts[0], 10);
  const fromMonth = parseInt(fromParts[1], 10);
  const fromDay = parseInt(fromParts[2], 10);

  const toYear = parseInt(toParts[0], 10);
  const toMonth = parseInt(toParts[1], 10);
  const toDay = parseInt(toParts[2], 10);

  // Check if full single month (1st day to last day of same month)
  const lastDayOfFromMonth = new Date(fromYear, fromMonth, 0).getDate();
  if (fromDay === 1 && fromYear === toYear && fromMonth === toMonth && toDay === lastDayOfFromMonth) {
    const monthDate = new Date(fromYear, fromMonth - 1, 1);
    const monthName = monthDate.toLocaleString('en-US', { month: 'long' });
    return `${monthName} ${fromYear}`;
  }

  // Check Quarters (Apr-Jun, Jul-Sep, Oct-Dec, Jan-Mar)
  if (fromMonth === 4 && fromDay === 1 && toMonth === 6 && toDay === 30 && fromYear === toYear) {
    return `Q1 FY ${fromYear}-${String(fromYear + 1).slice(2)}`;
  }
  if (fromMonth === 7 && fromDay === 1 && toMonth === 9 && toDay === 30 && fromYear === toYear) {
    return `Q2 FY ${fromYear}-${String(fromYear + 1).slice(2)}`;
  }
  if (fromMonth === 10 && fromDay === 1 && toMonth === 12 && toDay === 31 && fromYear === toYear) {
    return `Q3 FY ${fromYear}-${String(fromYear + 1).slice(2)}`;
  }
  if (fromMonth === 1 && fromDay === 1 && toMonth === 3 && toDay === 31 && fromYear === toYear) {
    return `Q4 FY ${fromYear - 1}-${String(fromYear).slice(2)}`;
  }

  // Check Full FY (Apr 1 to Mar 31)
  if (fromMonth === 4 && fromDay === 1 && toMonth === 3 && toDay === 31 && toYear - fromYear === 1) {
    return `Full FY ${fromYear}-${String(toYear).slice(2)}`;
  }

  return `${fromDateStr} to ${toDateStr}`;
}

export default function Reports() {
  const { selectedCompany } = useDashboard();
  const companyId = selectedCompany?.company_id;

  const [generatedList, setGeneratedList] = useState([]);
  const [generatingType, setGeneratingType] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);

  // Period Selector Modal State
  const [periodPickerCard, setPeriodPickerCard] = useState(null);

  // History Popup Modal State for a specific card
  const [historyModalCard, setHistoryModalCard] = useState(null);

  useEffect(() => {
    if (!companyId) return;
    loadHistory();
  }, [companyId]);

  const loadHistory = async () => {
    try {
      const res = await api.listReports(companyId);
      setGeneratedList(res.reports || []);
    } catch (err) {
      console.error('Failed to list reports:', err);
    }
  };

  const handleOpenPicker = (card) => {
    setPeriodPickerCard(card);
  };

  // Direct PDF Download Workflow
  const handleConfirmGenerate = async (reportType, fromDate, toDate, forceRegen = false) => {
    setPeriodPickerCard(null);
    setGeneratingType(reportType);
    setErrorMsg(null);
    setSuccessMsg(null);

    try {
      // 1. Generate & save report in DB
      const res = await api.generateReport(companyId, reportType, fromDate, toDate, forceRegen);

      // 2. Direct PDF Download immediately!
      await api.downloadReportPdf(res.report_id);

      const periodLabel = formatReportPeriodLabel(res.from_date, res.to_date);
      setSuccessMsg(`📥 PDF Downloaded: ${res.report_title} (${periodLabel})`);

      await loadHistory();
    } catch (err) {
      setErrorMsg(err.message || 'Failed to generate PDF report');
    } finally {
      setGeneratingType(null);
    }
  };

  const handleDeleteReport = async (reportId) => {
    if (!window.confirm("Are you sure you want to permanently delete this generated report?")) {
      return;
    }
    try {
      await api.deleteReport(reportId);
      setSuccessMsg("🗑️ Report deleted permanently from database.");

      // Synchronously update local state to remove item instantly from open modal UI
      setGeneratedList((prev) => {
        const updated = prev.filter((r) => r.report_id !== reportId);
        if (historyModalCard) {
          const remainingForCard = updated.filter((r) => r.report_type === historyModalCard.type && r.status === 'ready');
          if (remainingForCard.length === 0) {
            setHistoryModalCard(null);
          }
        }
        return updated;
      });
    } catch (err) {
      setErrorMsg("Failed to delete report: " + (err.message || err));
    }
  };

  const handleDownloadHistoryPdf = async (reportId) => {
    try {
      await api.downloadReportPdf(reportId);
    } catch (err) {
      alert('Failed to download PDF: ' + err.message);
    }
  };

  // Filter history reports for a given card type
  const getReportsForCard = (cardType) => {
    return generatedList.filter((r) => r.report_type === cardType && r.status === 'ready');
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* Header Banner */}
      <div className="bg-white rounded-2xl p-6 border border-slate-200/80 shadow-xs relative overflow-hidden">
        <div className="absolute -right-8 -bottom-8 w-48 h-48 bg-gradient-to-br from-sky-400/10 to-indigo-500/10 rounded-full blur-2xl pointer-events-none" />
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 relative z-10">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xl">📊</span>
              <h1 className="text-2xl font-bold text-[#0d253d] tracking-tight">AI CFO Reports</h1>
            </div>
            <p className="text-sm text-slate-500 mt-1">
              Select any report card below to generate and download executive financial PDFs directly.
            </p>
          </div>

          <div className="flex items-center gap-2 bg-slate-50 border border-slate-200 p-1.5 rounded-xl self-start md:self-auto">
            <span className="text-xs font-semibold text-slate-500 px-2.5 py-1">Company:</span>
            <span className="text-xs font-bold text-[#0d253d] bg-white px-3 py-1 rounded-lg border border-slate-200 shadow-2xs">
              {selectedCompany?.name || 'Select Company'}
            </span>
          </div>
        </div>
      </div>

      {successMsg && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-800 p-4 rounded-xl text-xs font-bold flex items-center justify-between shadow-2xs">
          <span>{successMsg}</span>
          <button onClick={() => setSuccessMsg(null)} className="text-emerald-500 hover:text-emerald-700">✕</button>
        </div>
      )}

      {errorMsg && (
        <div className="bg-rose-50 border border-rose-200 text-rose-700 p-4 rounded-xl text-xs font-semibold flex items-center justify-between">
          <span>⚠️ {errorMsg}</span>
          <button onClick={() => setErrorMsg(null)} className="text-rose-400 hover:text-rose-600">✕</button>
        </div>
      )}

      {/* 6 Report Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {REPORT_CARDS.map((card) => {
          const reports = getReportsForCard(card.type);
          const isGenerating = generatingType === card.type;

          return (
            <div
              key={card.type}
              className={`bg-white rounded-2xl p-6 border transition-all duration-200 flex flex-col justify-between shadow-2xs hover:shadow-md ${card.color}`}
            >
              <div>
                <div className="flex items-center justify-between mb-4">
                  <div className="w-12 h-12 rounded-xl bg-white border border-slate-200/80 shadow-2xs flex items-center justify-center">
                    {card.icon}
                  </div>
                  <span className="text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-full bg-slate-100 text-slate-600">
                    {card.badge}
                  </span>
                </div>

                <h3 className="text-base font-bold text-[#0d253d] mb-2">{card.title}</h3>
                <p className="text-xs text-slate-500 leading-relaxed mb-4">{card.description}</p>
              </div>

              <div className="space-y-3 pt-4 border-t border-slate-100">
                {/* Clean History Button */}
                {reports.length > 0 && (
                  <button
                    onClick={() => setHistoryModalCard(card)}
                    className="w-full bg-slate-50 hover:bg-slate-100/80 border border-slate-200 text-slate-700 font-semibold text-xs py-2 px-3.5 rounded-xl flex items-center justify-between transition-colors group"
                  >
                    <span className="flex items-center gap-1.5">
                      <span>📜</span>
                      <span>View Previously Generated Reports ({reports.length})</span>
                    </span>
                    <span className="text-[#0d253d] font-bold group-hover:translate-x-0.5 transition-transform">→</span>
                  </button>
                )}

                {/* Direct Download PDF Report Button */}
                <button
                  onClick={() => handleOpenPicker(card)}
                  disabled={isGenerating}
                  className="w-full bg-[#0d253d] hover:bg-indigo-950 text-white text-xs font-bold py-2.5 px-4 rounded-xl transition-all shadow-2xs flex items-center justify-center gap-2 disabled:opacity-50"
                >
                  {isGenerating ? (
                    <>
                      <svg className="animate-spin h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                      </svg>
                      <span>Downloading PDF...</span>
                    </>
                  ) : (
                    <>
                      <span>📥 Generate & Download PDF</span>
                      <span>→</span>
                    </>
                  )}
                </button>
              </div>
            </div>
          );
        })}
      </div>

      {/* Previously Generated Reports History Popup Modal */}
      {historyModalCard && (
        <CardHistoryModal
          card={historyModalCard}
          reports={getReportsForCard(historyModalCard.type)}
          onClose={() => setHistoryModalCard(null)}
          onDownloadPdf={handleDownloadHistoryPdf}
          onDeleteReport={handleDeleteReport}
        />
      )}

      {/* Period Picker Modal per Report Card */}
      {periodPickerCard && (
        <CardPeriodPickerModal
          card={periodPickerCard}
          onClose={() => setPeriodPickerCard(null)}
          onConfirm={handleConfirmGenerate}
        />
      )}
    </div>
  );
}

// ─── Card History Popup Modal ──────────────────────────────────────────────────

function CardHistoryModal({ card, reports, onClose, onDownloadPdf, onDeleteReport }) {
  return (
    <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs z-50 flex items-center justify-center p-4">
      <div className="bg-white w-full max-w-lg rounded-2xl shadow-2xl border border-slate-200 p-6 space-y-4 animate-in fade-in zoom-in-95 duration-150">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div>
            <span className="text-[10px] font-bold uppercase tracking-wider text-indigo-600">Report History</span>
            <h3 className="text-lg font-bold text-[#0d253d]">{card.title}</h3>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-700 text-lg">✕</button>
        </div>

        <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
          {reports.map((rep) => {
            const periodLabel = formatReportPeriodLabel(rep.from_date, rep.to_date);

            return (
              <div
                key={rep.report_id}
                className="bg-slate-50 hover:bg-slate-100/90 border border-slate-200 p-3.5 rounded-xl flex items-center justify-between gap-3 transition-colors"
              >
                <div>
                  <div className="text-sm font-bold text-[#0d253d] flex items-center gap-2">
                    <span>📅</span>
                    <span>{periodLabel}</span>
                  </div>
                  <div className="text-[11px] text-slate-400 mt-0.5 font-mono">
                    Period: {rep.from_date} to {rep.to_date}
                  </div>
                </div>

                <div className="flex items-center gap-1.5 shrink-0">
                  <button
                    onClick={() => onDownloadPdf(rep.report_id)}
                    className="bg-[#0d253d] hover:bg-indigo-950 text-white text-xs font-bold px-3 py-1.5 rounded-lg transition-colors shadow-2xs flex items-center gap-1"
                  >
                    <span>📥 Download PDF</span>
                  </button>
                  <button
                    onClick={() => onDeleteReport(rep.report_id)}
                    title="Delete report permanently from database"
                    className="bg-rose-50 hover:bg-rose-100 text-rose-600 border border-rose-200 hover:border-rose-300 text-xs font-bold px-2.5 py-1.5 rounded-lg transition-colors shadow-2xs flex items-center justify-center"
                  >
                    <span>🗑️</span>
                  </button>
                </div>
              </div>
            );
          })}
        </div>

        <div className="pt-2 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold text-xs rounded-xl transition-colors"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}

// ─── Card Period Picker Modal ──────────────────────────────────────────────────

const MONTHS_LIST = [
  { name: 'January', val: 1 },
  { name: 'February', val: 2 },
  { name: 'March', val: 3 },
  { name: 'April', val: 4 },
  { name: 'May', val: 5 },
  { name: 'June', val: 6 },
  { name: 'July', val: 7 },
  { name: 'August', val: 8 },
  { name: 'September', val: 9 },
  { name: 'October', val: 10 },
  { name: 'November', val: 11 },
  { name: 'December', val: 12 },
];

const YEARS_LIST = [2026, 2025, 2024, 2023];

function CardPeriodPickerModal({ card, onClose, onConfirm }) {
  const isMonthlyOnly = card.category === 'monthly';

  // 1st Dropdown: Year (Default 2026)
  const [selectedYear, setSelectedYear] = useState(2026);
  // 2nd Dropdown: Month (Default June)
  const [selectedMonthIndex, setSelectedMonthIndex] = useState(6);

  // Quarter selection states
  const [selectedFyYear, setSelectedFyYear] = useState('2025-26');
  const [selectedQuarterPeriod, setSelectedQuarterPeriod] = useState('Q1');

  const [activeTab, setActiveTab] = useState(isMonthlyOnly ? 'month' : 'quarter');

  const handleGenerateClick = () => {
    if (activeTab === 'month') {
      const year = Number(selectedYear);
      const month = Number(selectedMonthIndex); // 1-12
      const lastDay = new Date(year, month, 0).getDate();

      const fromStr = `${year}-${String(month).padStart(2, '0')}-01`;
      const toStr = `${year}-${String(month).padStart(2, '0')}-${String(lastDay).padStart(2, '0')}`;

      onConfirm(card.type, fromStr, toStr, false);
    } else {
      let fromStr = '';
      let toStr = '';
      const startYear = Number(selectedFyYear.split('-')[0]);

      if (selectedQuarterPeriod === 'Q1') {
        fromStr = `${startYear}-04-01`;
        toStr = `${startYear}-06-30`;
      } else if (selectedQuarterPeriod === 'Q2') {
        fromStr = `${startYear}-07-01`;
        toStr = `${startYear}-09-30`;
      } else if (selectedQuarterPeriod === 'Q3') {
        fromStr = `${startYear}-10-01`;
        toStr = `${startYear}-12-31`;
      } else if (selectedQuarterPeriod === 'Q4') {
        fromStr = `${startYear + 1}-01-01`;
        toStr = `${startYear + 1}-03-31`;
      } else if (selectedQuarterPeriod === 'FY') {
        fromStr = `${startYear}-04-01`;
        toStr = `${startYear + 1}-03-31`;
      }

      onConfirm(card.type, fromStr, toStr, false);
    }
  };

  return (
    <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs z-50 flex items-center justify-center p-4">
      <div className="bg-white w-full max-w-md rounded-2xl shadow-2xl border border-slate-200 p-6 space-y-5 animate-in fade-in zoom-in-95 duration-150">
        <div className="flex items-center justify-between">
          <div>
            <span className="text-[10px] font-bold uppercase tracking-wider text-indigo-600">Select Target Period</span>
            <h3 className="text-lg font-bold text-[#0d253d]">{card.title}</h3>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-700 text-lg">✕</button>
        </div>

        {/* Tab switch for multi-category reports */}
        {!isMonthlyOnly && (
          <div className="flex bg-slate-100 p-1 rounded-xl gap-1">
            <button
              onClick={() => setActiveTab('quarter')}
              className={`flex-1 py-1.5 text-xs font-bold rounded-lg transition-colors ${
                activeTab === 'quarter' ? 'bg-white text-[#0d253d] shadow-2xs' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Quarterly / Fiscal Year
            </button>
            <button
              onClick={() => setActiveTab('month')}
              className={`flex-1 py-1.5 text-xs font-bold rounded-lg transition-colors ${
                activeTab === 'month' ? 'bg-white text-[#0d253d] shadow-2xs' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Single Month
            </button>
          </div>
        )}

        {/* Month 2-Dropdown Selection: Year + Month */}
        {activeTab === 'month' && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              {/* 1st Dropdown: Year */}
              <div className="space-y-1.5">
                <label className="text-xs font-bold text-slate-700">1. Select Year:</label>
                <select
                  value={selectedYear}
                  onChange={(e) => setSelectedYear(Number(e.target.value))}
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2.5 text-xs font-semibold text-slate-800 outline-none focus:border-indigo-500 focus:bg-white"
                >
                  {YEARS_LIST.map((y) => (
                    <option key={y} value={y}>
                      {y}
                    </option>
                  ))}
                </select>
              </div>

              {/* 2nd Dropdown: Month */}
              <div className="space-y-1.5">
                <label className="text-xs font-bold text-slate-700">2. Select Month:</label>
                <select
                  value={selectedMonthIndex}
                  onChange={(e) => setSelectedMonthIndex(Number(e.target.value))}
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2.5 text-xs font-semibold text-slate-800 outline-none focus:border-indigo-500 focus:bg-white"
                >
                  {MONTHS_LIST.map((m) => (
                    <option key={m.val} value={m.val}>
                      {m.name}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="bg-indigo-50/60 border border-indigo-100 p-3 rounded-xl text-[11px] text-indigo-900 font-medium">
              Target Period: <strong className="text-indigo-950 font-bold">{MONTHS_LIST.find(m => m.val === Number(selectedMonthIndex))?.name} {selectedYear}</strong>
              <div className="text-indigo-700/80 text-[10px] mt-0.5">
                PDF will download directly upon clicking Generate.
              </div>
            </div>
          </div>
        )}

        {/* Quarter/FY Selection */}
        {activeTab === 'quarter' && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              {/* 1st Dropdown: FY Year */}
              <div className="space-y-1.5">
                <label className="text-xs font-bold text-slate-700">Financial Year:</label>
                <select
                  value={selectedFyYear}
                  onChange={(e) => setSelectedFyYear(e.target.value)}
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2.5 text-xs font-semibold text-slate-800 outline-none focus:border-indigo-500 focus:bg-white"
                >
                  <option value="2025-26">FY 2025-26</option>
                  <option value="2024-25">FY 2024-25</option>
                  <option value="2023-24">FY 2023-24</option>
                </select>
              </div>

              {/* 2nd Dropdown: Quarter */}
              <div className="space-y-1.5">
                <label className="text-xs font-bold text-slate-700">Period / Quarter:</label>
                <select
                  value={selectedQuarterPeriod}
                  onChange={(e) => setSelectedQuarterPeriod(e.target.value)}
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2.5 text-xs font-semibold text-slate-800 outline-none focus:border-indigo-500 focus:bg-white"
                >
                  <option value="Q1">Q1 (Apr - Jun)</option>
                  <option value="Q2">Q2 (Jul - Sep)</option>
                  <option value="Q3">Q3 (Oct - Dec)</option>
                  <option value="Q4">Q4 (Jan - Mar)</option>
                  <option value="FY">Full Financial Year</option>
                </select>
              </div>
            </div>
          </div>
        )}

        <div className="pt-2 flex items-center justify-end gap-3">
          <button
            onClick={onClose}
            className="px-4 py-2 text-xs font-bold text-slate-500 hover:text-slate-800 transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={handleGenerateClick}
            className="bg-[#0d253d] hover:bg-indigo-950 text-white text-xs font-bold px-5 py-2.5 rounded-xl transition-all shadow-2xs flex items-center gap-1.5"
          >
            <span>📥 Generate & Download PDF</span>
            <span>→</span>
          </button>
        </div>
      </div>
    </div>
  );
}
