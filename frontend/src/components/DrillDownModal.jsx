import { useState, useEffect } from 'react';
import { useDashboard } from '../hooks/useDashboardData';
import * as api from '../services/api';

/**
 * Format a value with a proper Dr/Cr suffix for Nett Transactions
 */
function formatNettAmount(value) {
  if (value === null || value === undefined || value === 0) return '—';
  const abs = Math.abs(value);
  const formatted = abs.toLocaleString('en-IN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  const suffix = value >= 0 ? 'Dr' : 'Cr';
  return `${formatted} ${suffix}`;
}

/**
 * Format simple numbers for Debit / Credit columns without suffixes
 */
function formatTallyNumber(value) {
  if (value === null || value === undefined || value === 0) return '';
  return Math.abs(value).toLocaleString('en-IN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

/**
 * Format dates into uppercase Tally-style (e.g. 1-APR-21)
 */
function formatTallyDate(dateStr) {
  if (!dateStr) return '';
  const d = new Date(dateStr + 'T00:00:00');
  const monthsUpper = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
  const day = d.getDate();
  const month = monthsUpper[d.getMonth()];
  return `${day}-${month}-${d.getFullYear()}`;
}

export default function DrillDownModal({ isOpen, onClose, groupName, ledgerName, onDrillGroup, onDrillLedger }) {
  const { 
    selectedCompany, 
    fromDate, 
    toDate,
    isCompareActive,
    compareFromDate,
    compareToDate
  } = useDashboard();
  
  // Navigation stack: elements can be string group names
  const [navStack, setNavStack] = useState(() => groupName ? [groupName] : []);
  
  // View states: 'group' | 'summary' | 'vouchers'
  const [viewMode, setViewMode] = useState(() => ledgerName ? 'summary' : 'group');
  
  // Group level state
  const [breakdown, setBreakdown] = useState([]);
  const [compareBreakdown, setCompareBreakdown] = useState([]);
  
  // Monthly summary level state
  const [selectedLedger, setSelectedLedger] = useState(() => ledgerName || null);
  const [monthlySummary, setMonthlySummary] = useState(null);
  const [compareMonthlySummary, setCompareMonthlySummary] = useState(null);

  
  // Voucher level state
  const [selectedMonth, setSelectedMonth] = useState(null);
  const [vouchers, setVouchers] = useState([]);
  
  // Zero-balance filter state
  const [showZeroBalance, setShowZeroBalance] = useState(false);
  
  const [loading, setLoading] = useState(false);

  // Initialize navigation stack when panel opens
  useEffect(() => {
    if (isOpen) {
      if (ledgerName) {
        setSelectedLedger(ledgerName);
        setViewMode('summary');
        setNavStack([]);
        setSelectedMonth(null);
        setVouchers([]);
        
        if (selectedCompany) {
          setLoading(true);
          const primary = api.fetchLedgerMonthlySummary(selectedCompany.company_id, ledgerName, fromDate, toDate);
          const comparison = isCompareActive
            ? api.fetchLedgerMonthlySummary(selectedCompany.company_id, ledgerName, compareFromDate, compareToDate)
            : Promise.resolve(null);

          Promise.all([primary, comparison])
            .then(([resA, resB]) => {
              setMonthlySummary(resA);
              setCompareMonthlySummary(resB);
            })
            .catch(() => {
              setMonthlySummary(null);
              setCompareMonthlySummary(null);
            })
            .finally(() => setLoading(false));
        }
      } else if (groupName) {
        setNavStack([groupName]);
        setBreakdown([]);
        setCompareBreakdown([]);
        setSelectedLedger(null);
        setMonthlySummary(null);
        setCompareMonthlySummary(null);
        setSelectedMonth(null);
        setVouchers([]);
        setViewMode('group');
      }
    } else {
      setNavStack([]);
      setBreakdown([]);
      setCompareBreakdown([]);
      setSelectedLedger(null);
      setMonthlySummary(null);
      setCompareMonthlySummary(null);
      setSelectedMonth(null);
      setVouchers([]);
    }
  }, [isOpen, groupName, ledgerName, selectedCompany, fromDate, toDate, isCompareActive, compareFromDate, compareToDate]);

  const currentGroup = navStack[navStack.length - 1];

  // Fetch group breakdown whenever navigation stack or zero-balance filter changes
  useEffect(() => {
    if (!isOpen || !currentGroup || !selectedCompany || viewMode !== 'group') return;
    setLoading(true);
    setBreakdown([]);
    setCompareBreakdown([]);
    api.clearClientCache();

    const primary = api.fetchGroupBreakdown(selectedCompany.company_id, currentGroup, fromDate, toDate, showZeroBalance);

    const comparison = isCompareActive
      ? api.fetchGroupBreakdown(selectedCompany.company_id, currentGroup, compareFromDate, compareToDate, showZeroBalance)
      : Promise.resolve([]);

    Promise.all([primary, comparison])
      .then(([resA, resB]) => {
        setBreakdown(resA);
        setCompareBreakdown(resB);
      })
      .catch(() => {
        setBreakdown([]);
        setCompareBreakdown([]);
      })
      .finally(() => setLoading(false));
  }, [isOpen, currentGroup, selectedCompany, fromDate, toDate, isCompareActive, compareFromDate, compareToDate, viewMode, showZeroBalance]);

  // Handle click on items in Group Breakdown table
  const handleGroupItemClick = async (item) => {
    if (item.is_group) {
      if (onDrillGroup) {
        onDrillGroup(item.ledger_name);
      } else {
        setNavStack((prev) => [...prev, item.ledger_name]);
      }
    } else {
      if (onDrillLedger) {
        onDrillLedger(item.ledger_name);
      } else {
        if (!selectedCompany) return;
        setSelectedLedger(item.ledger_name);
        setViewMode('summary');
        setLoading(true);
        try {
          const primary = api.fetchLedgerMonthlySummary(
            selectedCompany.company_id,
            item.ledger_name,
            fromDate,
            toDate
          );
          const comparison = isCompareActive
            ? api.fetchLedgerMonthlySummary(
                selectedCompany.company_id,
                item.ledger_name,
                compareFromDate,
                compareToDate
              )
            : Promise.resolve(null);

          const [resA, resB] = await Promise.all([primary, comparison]);
          setMonthlySummary(resA);
          setCompareMonthlySummary(resB);
        } catch {
          setMonthlySummary(null);
          setCompareMonthlySummary(null);
        } finally {
          setLoading(false);
        }
      }
    }
  };

  // Handle click on month row in monthly summary table
  const handleMonthClick = async (monthEntry) => {
    if (!selectedCompany || !selectedLedger) return;
    const fromDateStr = monthEntry.from_date || monthEntry.itemA?.from_date || monthEntry.itemB?.from_date;
    const toDateStr = monthEntry.to_date || monthEntry.itemA?.to_date || monthEntry.itemB?.to_date;
    if (!fromDateStr || !toDateStr) return;

    setSelectedMonth(monthEntry);
    setViewMode('vouchers');
    setLoading(true);
    try {
      const data = await api.fetchLedgerVouchers(
        selectedCompany.company_id,
        selectedLedger,
        fromDateStr,
        toDateStr
      );
      setVouchers(data || []);
    } catch {
      setVouchers([]);
    } finally {
      setLoading(false);
    }
  };

  const handleBack = () => {
    if (viewMode === 'vouchers') {
      // Return to monthly summary
      setSelectedMonth(null);
      setVouchers([]);
      setViewMode('summary');
    } else {
      onClose();
    }
  };

  if (!isOpen) return null;

  // Formatting date range label
  const dateRangeLabel = isCompareActive
    ? `PERIOD A: ${formatTallyDate(fromDate)} TO ${formatTallyDate(toDate)} | PERIOD B: ${formatTallyDate(compareFromDate)} TO ${formatTallyDate(compareToDate)}`
    : `${formatTallyDate(fromDate)} TO ${formatTallyDate(toDate)}`;

  // Calculations for totals
  const totalNetA = breakdown.reduce((sum, item) => sum + item.net_transactions, 0);
  const totalClosingA = breakdown.reduce((sum, item) => sum + item.closing_balance, 0);

  const totalNetB = compareBreakdown.reduce((sum, item) => sum + item.net_transactions, 0);
  const totalClosingB = compareBreakdown.reduce((sum, item) => sum + item.closing_balance, 0);

  // Month-wise Grand Totals for summary
  const summaryTotalNetA = monthlySummary
    ? monthlySummary.monthly_breakdown.reduce((sum, item) => sum + item.net_transactions, 0)
    : 0;
  const summaryFinalClosingA = monthlySummary && monthlySummary.monthly_breakdown.length > 0
    ? monthlySummary.monthly_breakdown[monthlySummary.monthly_breakdown.length - 1].closing_balance
    : 0;

  const summaryTotalNetB = compareMonthlySummary
    ? compareMonthlySummary.monthly_breakdown.reduce((sum, item) => sum + item.net_transactions, 0)
    : 0;
  const summaryFinalClosingB = compareMonthlySummary && compareMonthlySummary.monthly_breakdown.length > 0
    ? compareMonthlySummary.monthly_breakdown[compareMonthlySummary.monthly_breakdown.length - 1].closing_balance
    : 0;

  const getVariance = (valA, valB) => {
    if (!valB || valB === 0) {
      if (!valA || valA === 0) return { text: '—', className: 'text-slate-400 font-medium' };
      return { text: 'New', className: 'text-emerald-600 font-bold' };
    }
    const diff = valA - valB;
    const pct = (diff / Math.abs(valB)) * 100;
    const sign = diff >= 0 ? '+' : '-';
    const arrow = diff >= 0 ? '▲' : '▼';
    return {
      text: `${sign}${Math.abs(pct).toFixed(1)}% ${arrow}`,
      className: diff >= 0 ? 'text-emerald-600 font-bold' : 'text-rose-600 font-bold'
    };
  };

  const findCompareBreakdown = (ledgerName) => {
    return compareBreakdown.find((item) => item.ledger_name === ledgerName);
  };

  const findCompareMonth = (monthName) => {
    if (!compareMonthlySummary) return null;
    const cleanMonth = monthName.split(' ')[0].toLowerCase();
    return compareMonthlySummary.monthly_breakdown.find(
      (m) => m.month_name.split(' ')[0].toLowerCase() === cleanMonth
    );
  };

  // Custom SVG Bar Chart Calculation parameters
  let maxNetTx = 100000;
  let chartMonths = [];
  if (monthlySummary) {
    chartMonths = monthlySummary.monthly_breakdown;
    const absValues = chartMonths.map((m) => Math.abs(m.net_transactions));
    maxNetTx = Math.max(...absValues, 10000);
  }

  return (
    <div className="fixed top-0 left-[88px] right-0 bottom-0 bg-[#f8fafc] z-50 flex justify-center overflow-y-auto pt-16 pb-8" onClick={onClose}>
      <div className="w-full max-w-[1600px] bg-white min-h-[calc(100vh-120px)] h-fit mx-6 rounded-lg border border-[#e3e8ee] shadow-lg py-6 px-8 flex flex-col" onClick={(e) => e.stopPropagation()}>
        
        {/* Header Block */}
        <div className="flex items-center justify-between mb-6 border-b border-[#e3e8ee] pb-4 select-none">
          <div className="flex items-center gap-4">
            <button className="w-8 h-8 rounded-full border border-[#e3e8ee] bg-white text-tally-slate cursor-pointer flex items-center justify-center text-base transition-all duration-150 ease-in-out hover:bg-[#f6f9fc] hover:border-primary-soft" onClick={handleBack}>
              ←
            </button>
            <div>
              <span className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.5px] mb-0.5 block">
                {navStack.join(' / ')}
              </span>
              <h2 className="text-base font-semibold tracking-[0.5px] uppercase text-[#0d253d] flex items-center gap-2">
                {viewMode === 'vouchers' && selectedMonth
                  ? `${selectedLedger} - ${selectedMonth.month_name.toUpperCase()} REGISTER`
                  : viewMode === 'summary'
                  ? `${selectedLedger} MONTHLY SUMMARY`
                  : `${currentGroup} REGISTER BREAKDOWN`}
                {isCompareActive && (
                  <span className="text-[10px] font-bold text-slate-500 uppercase bg-slate-100 border border-slate-300 px-2 py-0.5 rounded normal-case font-sans tracking-normal ml-2">
                    Comparison Mode Active
                  </span>
                )}
              </h2>
            </div>
          </div>
          <div className="flex items-center gap-4">
            {viewMode === 'group' && (
              <label className="flex items-center gap-2 text-xs text-slate-600 font-medium cursor-pointer select-none border border-slate-200 px-3 py-1.5 rounded-md bg-slate-50 hover:bg-slate-100 transition-colors">
                <input
                  type="checkbox"
                  checked={showZeroBalance}
                  onChange={(e) => setShowZeroBalance(e.target.checked)}
                  className="w-4 h-4 text-emerald-600 rounded border-slate-300 focus:ring-emerald-500 cursor-pointer"
                />
                <span>Show Zero-Balance Accounts</span>
              </label>
            )}
            <div className="font-sans text-xs font-semibold tracking-[0.5px] text-tally-muted tabular-nums max-w-[50%] text-right leading-relaxed">
              {viewMode === 'vouchers' && selectedMonth
                ? `${formatTallyDate(selectedMonth.from_date)} TO ${formatTallyDate(selectedMonth.to_date)}`
                : dateRangeLabel}
            </div>
          </div>
        </div>

        {loading ? (
          <div className="mt-6">
            {[1, 2, 3, 4, 5].map((i) => (
              <div key={i} className="animate-pulse bg-[#e2e8f0] h-4 rounded mt-2" style={{ width: `${70 + i * 5}%` }} />
            ))}
          </div>
        ) : viewMode === 'vouchers' ? (
          /* ===========================================
             VIEW 3: Vouchers List for Selected Month (No comparison)
             =========================================== */
          <div className="w-full overflow-x-auto select-none">
            <table className="w-full border-collapse">
              <thead>
                <tr className="select-none">
                  <th className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-left">Date</th>
                  <th className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-left">Type</th>
                  <th className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-left">Party Particulars</th>
                  <th className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-right">Debit Amount</th>
                  <th className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-right">Credit Amount</th>
                </tr>
              </thead>
              <tbody>
                {vouchers.map((v, i) => (
                  <tr key={i} className="hover:bg-[#f6f9fc] transition-colors duration-100 ease-in-out cursor-default">
                    <td className="p-4 text-sm font-medium border-b border-[#e3e8ee] text-tally-slate">{v.date}</td>
                    <td className="p-4 text-sm font-medium border-b border-[#e3e8ee]">
                      <span className="inline-flex items-center text-xxs font-medium py-0.5 px-2 rounded-pill bg-[#dbeafe] text-primary-deep select-none uppercase tracking-[0.1px]">{v.voucher_type}</span>
                    </td>
                    <td className="p-4 text-sm font-medium border-b border-[#e3e8ee] text-tally-slate max-w-[300px] overflow-hidden text-ellipsis whitespace-nowrap" title={v.particulars || v.party_name}>
                      {v.particulars || v.party_name || '—'}
                    </td>
                    <td className="p-4 text-sm font-medium border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-slate">
                      {v.debit_amount > 0 ? formatTallyNumber(v.debit_amount) : ''}
                    </td>
                    <td className="p-4 text-sm font-medium border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-slate">
                      {v.credit_amount > 0 ? formatTallyNumber(v.credit_amount) : ''}
                    </td>
                  </tr>
                ))}
                {vouchers.length === 0 && (
                  <tr>
                    <td colSpan={5} className="text-center text-tally-muted py-8 font-normal">
                      No vouchers found for this period.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        ) : viewMode === 'summary' && monthlySummary ? (
          /* ===========================================
             VIEW 2: Ledger Monthly Summary with Graph
             =========================================== */
          <div className="flex flex-col gap-6">
            <div className="w-full overflow-x-auto select-none">
              <table className={isCompareActive ? "table-fixed w-full border-collapse min-w-[1000px]" : "w-full border-collapse"}>
                <thead>
                  {isCompareActive ? (
                    <>
                      <tr className="select-none">
                        <th rowSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/60 text-left align-middle w-[20%]">Month</th>
                        <th colSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-2 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/60 text-center w-[32%]">Nett Transactions</th>
                        <th colSpan={3} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-2 border-b border-[#e3e8ee] text-center w-[48%]">Closing Balance</th>
                      </tr>
                      <tr className="select-none">
                        <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 px-2 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/30 text-right">Period A</th>
                        <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 px-2 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/60 text-right">Period B</th>
                        <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 px-2 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/30 text-right">Period A</th>
                        <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 px-2 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/30 text-right">Period B</th>
                        <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 px-2 border-b border-[#e3e8ee] text-right">Var %</th>
                      </tr>
                    </>
                  ) : (
                    <>
                      <tr className="select-none">
                        <th rowSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-left align-middle">Particulars</th>
                        <th rowSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-right align-middle">Nett Transactions</th>
                        <th colSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-center">Closing Balance</th>
                      </tr>
                      <tr className="select-none">
                        <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 border-b border-[#e3e8ee] text-right">Debit</th>
                        <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 border-b border-[#e3e8ee] text-right">Credit</th>
                      </tr>
                    </>
                  )}
                </thead>
                <tbody>
                  {/* Opening Balance Row */}
                  {isCompareActive ? (
                    <tr className="italic cursor-default text-tally-muted hover:bg-[#f6f9fc]">
                      <td className="p-4 text-sm font-medium border-b border-[#e3e8ee] border-r border-[#e3e8ee]/40 truncate">Opening Balance</td>
                      <td className="p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee]/30 text-right truncate">—</td>
                      <td className="p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee]/60 text-right truncate">—</td>
                      <td className="p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee]/30 text-right font-sans tabular-nums tracking-[-0.2px] text-tally-slate font-medium truncate">
                        {formatNettAmount(monthlySummary.opening_balance)}
                      </td>
                      <td className="p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee]/30 text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 font-medium truncate">
                        {compareMonthlySummary ? formatNettAmount(compareMonthlySummary.opening_balance) : '—'}
                      </td>
                      <td className={`p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] ${getVariance(monthlySummary.opening_balance, compareMonthlySummary?.opening_balance || 0).className} truncate`}>
                        {getVariance(monthlySummary.opening_balance, compareMonthlySummary?.opening_balance || 0).text}
                      </td>
                    </tr>
                  ) : (
                    <tr className="italic cursor-default text-tally-muted hover:bg-[#f6f9fc]">
                      <td className="p-4 text-sm font-medium border-b border-[#e3e8ee]">Opening Balance</td>
                      <td className="p-4 text-sm border-b border-[#e3e8ee] text-right">—</td>
                      <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-rose font-semibold">
                        {monthlySummary.opening_balance >= 0 ? formatTallyNumber(monthlySummary.opening_balance) : ''}
                      </td>
                      <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-slate font-medium">
                        {monthlySummary.opening_balance < 0 ? formatTallyNumber(monthlySummary.opening_balance) : ''}
                      </td>
                    </tr>
                  )}

                  {/* Monthly Breakdown Rows */}
                  {monthlySummary.monthly_breakdown.map((item, i) => {
                    const compMonth = findCompareMonth(item.month_name);
                    const varCell = getVariance(item.closing_balance, compMonth?.closing_balance || 0);

                    return (
                      <tr key={i} onClick={() => handleMonthClick(item)} className="hover:bg-[#f6f9fc] transition-colors duration-100 ease-in-out cursor-pointer">
                        <td className="p-4 text-sm font-medium border-b border-[#e3e8ee] text-tally-slate border-r border-[#e3e8ee]/40 truncate">{item.month_name}</td>
                        {isCompareActive ? (
                          <>
                            {/* Nett Period A */}
                            <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-[#475569] font-medium border-r border-[#e3e8ee]/30 truncate">
                              {formatNettAmount(item.net_transactions)}
                            </td>
                            {/* Nett Period B */}
                            <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 font-medium border-r border-[#e3e8ee]/60 truncate">
                              {compMonth ? formatNettAmount(compMonth.net_transactions) : '—'}
                            </td>
                            {/* Closing Period A */}
                            <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-rose font-semibold border-r border-[#e3e8ee]/30 truncate">
                              {formatNettAmount(item.closing_balance)}
                            </td>
                            {/* Closing Period B */}
                            <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 font-medium border-r border-[#e3e8ee]/30 truncate">
                              {compMonth ? formatNettAmount(compMonth.closing_balance) : '—'}
                            </td>
                            {/* Variance */}
                            <td className={`p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] ${varCell.className} truncate`}>
                              {varCell.text}
                            </td>
                          </>
                        ) : (
                          <>
                            <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-[#475569] font-medium">
                              {formatNettAmount(item.net_transactions)}
                            </td>
                            <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-rose font-semibold">
                              {item.closing_balance >= 0 ? formatTallyNumber(item.closing_balance) : ''}
                            </td>
                            <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-slate font-medium">
                              {item.closing_balance < 0 ? formatTallyNumber(item.closing_balance) : ''}
                            </td>
                          </>
                        )}
                      </tr>
                    );
                  })}

                  {/* Grand Total Row */}
                  <tr className="border-t-2 border-b-[3px] border-[#e3e8ee] font-semibold cursor-default bg-[#f6f9fc]">
                    <td className="p-4 text-sm text-tally-slate truncate">Grand Total</td>
                    {isCompareActive ? (
                      <>
                        <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-[#475569] truncate">
                          {formatNettAmount(summaryTotalNetA)}
                        </td>
                        <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 font-medium truncate">
                          {formatNettAmount(summaryTotalNetB)}
                        </td>
                        <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-tally-rose font-semibold truncate">
                          {formatNettAmount(summaryFinalClosingA)}
                        </td>
                        <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 font-semibold truncate">
                          {formatNettAmount(summaryFinalClosingB)}
                        </td>
                        <td className={`p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] ${getVariance(summaryFinalClosingA, summaryFinalClosingB).className} truncate`}>
                          {getVariance(summaryFinalClosingA, summaryFinalClosingB).text}
                        </td>
                      </>
                    ) : (
                      <>
                        <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-[#475569]">
                          {formatNettAmount(summaryTotalNetA)}
                        </td>
                        <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-tally-rose font-semibold">
                          {summaryFinalClosingA >= 0 ? formatTallyNumber(summaryFinalClosingA) : ''}
                        </td>
                        <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-tally-slate font-semibold">
                          {summaryFinalClosingA < 0 ? formatTallyNumber(summaryFinalClosingA) : ''}
                        </td>
                      </>
                    )}
                  </tr>
                </tbody>
              </table>
            </div>

            {/* Custom SVG Bar Chart rendering monthly nett transactions (matching Tally layout) */}
            <div className="border border-[#e3e8ee] rounded-lg p-4 bg-[#f6f9fc] mt-2 select-none">
              <div className="text-[11px] font-bold text-tally-muted tracking-[0.5px] mb-4 uppercase">
                Monthly Transaction Movement (Debit/Credit Net Flow - Period A)
              </div>
              <div className="relative w-full h-[220px]">
                <svg width="100%" height="100%" viewBox="0 0 800 200" preserveAspectRatio="none">
                  {/* Grid Lines & Ticks */}
                  <line x1="50" y1="20" x2="780" y2="20" stroke="#e3e8ee" strokeWidth="0.5" strokeDasharray="4 4" />
                  <line x1="50" y1="55" x2="780" y2="55" stroke="#e3e8ee" strokeWidth="0.5" strokeDasharray="4 4" />
                  <line x1="50" y1="90" x2="780" y2="90" stroke="#000" strokeWidth="1" /> {/* Zero Axis */}
                  <line x1="50" y1="125" x2="780" y2="125" stroke="#e3e8ee" strokeWidth="0.5" strokeDasharray="4 4" />
                  <line x1="50" y1="160" x2="780" y2="160" stroke="#e3e8ee" strokeWidth="0.5" strokeDasharray="4 4" />

                  {/* Left Axis Labels */}
                  <text x="45" y="24" fontSize="9" textAnchor="end" fill="#64748d">
                    {Math.round(maxNetTx).toLocaleString('en-IN')}
                  </text>
                  <text x="45" y="59" fontSize="9" textAnchor="end" fill="#64748d">
                    {Math.round(maxNetTx * 0.5).toLocaleString('en-IN')}
                  </text>
                  <text x="45" y="94" fontSize="9" textAnchor="end" fill="#000" fontWeight="bold">
                    0
                  </text>
                  <text x="45" y="129" fontSize="9" textAnchor="end" fill="#64748d">
                    (-){Math.round(maxNetTx * 0.5).toLocaleString('en-IN')}
                  </text>
                  <text x="45" y="164" fontSize="9" textAnchor="end" fill="#64748d">
                    (-){Math.round(maxNetTx).toLocaleString('en-IN')}
                  </text>

                  {/* Bars & Labels */}
                  {chartMonths.map((m, idx) => {
                    const xOffset = 50 + 20; // left axis width padding
                    const totalSpacing = 710 / Math.max(chartMonths.length, 1);
                    const barWidth = Math.max(2, Math.min(28, totalSpacing * 0.6));
                    const x = xOffset + idx * totalSpacing + (totalSpacing - barWidth) / 2;

                    const height = (Math.abs(m.net_transactions) / maxNetTx) * 70;
                    const y = m.net_transactions >= 0 ? 90 - height : 90;

                    const monthShort = m.month_name.slice(0, 3);
                    
                    // Throttling for month labels when there are too many months
                    const labelInterval = Math.ceil(chartMonths.length / 15);
                    const shouldShowLabel = idx % labelInterval === 0;

                    // Append financial year if showing interval labels and the year changes or first month
                    let labelText = monthShort;
                    const parts = m.month_name.split(' ');
                    if (parts.length > 1) {
                      const yr = parts[1].slice(-2); // last 2 digits of year
                      if (monthShort === 'Apr' || idx === 0 || labelInterval > 2) {
                        labelText = `${monthShort} '${yr}`;
                      }
                    }

                    return (
                      <g key={idx}>
                        {/* Red bar with thin black border */}
                        {Math.abs(m.net_transactions) > 0 && (
                          <rect
                            x={x}
                            y={y}
                            width={barWidth}
                            height={height}
                            fill="#be123c"
                            stroke="#000"
                            strokeWidth="0.5"
                          />
                        )}
                        {/* Centered Month abbreviation under the bar */}
                        {shouldShowLabel && (
                          <text
                            x={x + barWidth / 2}
                            y="185"
                            fontSize="9"
                            fontWeight="500"
                            textAnchor="middle"
                            fill="#475569"
                          >
                            {labelText}
                          </text>
                        )}
                      </g>
                    );
                  })}
                </svg>
              </div>
            </div>
          </div>
        ) : (
          /* ===========================================
             VIEW 1: Standard Group Breakdown
             =========================================== */
          <div className="w-full overflow-x-auto select-none">
            <table className={isCompareActive ? "table-fixed w-full border-collapse min-w-[1000px]" : "w-full border-collapse"}>
              <thead>
                {isCompareActive ? (
                  <>
                    <tr className="select-none">
                      <th rowSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/60 text-left align-middle w-[40%]">Particulars</th>
                      <th colSpan={3} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-2 border-b border-[#e3e8ee] text-center w-[60%]">Closing Balance</th>
                    </tr>
                    <tr className="select-none">
                      <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 px-2 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/30 text-right">Period A</th>
                      <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 px-2 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/30 text-right">Period B</th>
                      <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 px-2 border-b border-[#e3e8ee] text-right">Var %</th>
                    </tr>
                  </>
                ) : (
                  <>
                    <tr className="select-none">
                      <th rowSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-left align-middle">Particulars</th>
                      <th rowSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-right align-middle">Nett Transactions</th>
                      <th colSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-center">Closing Balance</th>
                    </tr>
                    <tr className="select-none">
                      <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 border-b border-[#e3e8ee] text-right">Debit</th>
                      <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 border-b border-[#e3e8ee] text-right">Credit</th>
                    </tr>
                  </>
                )}
              </thead>
              <tbody>
                {([...breakdown].sort((a, b) => {
                  const valA = Math.abs(a.net_transactions || 0) + Math.abs(a.closing_balance || 0);
                  const valB = Math.abs(b.net_transactions || 0) + Math.abs(b.closing_balance || 0);
                  const hasA = valA > 0 ? 1 : 0;
                  const hasB = valB > 0 ? 1 : 0;
                  if (hasA !== hasB) return hasB - hasA;
                  return (a.ledger_name || '').localeCompare(b.ledger_name || '');
                })).map((item, i) => {
                  const compItem = findCompareBreakdown(item.ledger_name);
                  const valB = compItem ? compItem.closing_balance : 0;
                  const varCell = getVariance(item.closing_balance, valB);

                  return (
                    <tr key={i} onClick={() => handleGroupItemClick(item)} className="hover:bg-[#f6f9fc] transition-colors duration-100 ease-in-out cursor-pointer">
                      <td className="p-4 text-sm font-medium border-b border-[#e3e8ee] border-r border-[#e3e8ee]/40 truncate">
                        <div className="flex items-center select-none text-tally-slate font-medium truncate">
                          {item.is_group ? (
                            /* Folder Icon */
                            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className="mr-2 text-primary shrink-0">
                              <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z" />
                            </svg>
                          ) : (
                            /* File Icon */
                            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className="mr-2 text-tally-muted shrink-0">
                              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                              <polyline points="14 2 14 8 20 8" />
                            </svg>
                          )}
                          <span className="truncate" title={item.ledger_name}>{item.ledger_name}</span>
                        </div>
                      </td>
                      {isCompareActive ? (
                        <>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-rose font-semibold border-r border-[#e3e8ee]/30 truncate">
                            {formatNettAmount(item.closing_balance)}
                          </td>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 font-medium border-r border-[#e3e8ee]/30 truncate">
                            {compItem ? formatNettAmount(compItem.closing_balance) : '—'}
                          </td>
                          <td className={`p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] ${varCell.className} truncate`}>
                            {varCell.text}
                          </td>
                        </>
                      ) : (
                        <>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-[#475569] font-medium">
                            {formatNettAmount(item.net_transactions)}
                          </td>
                          {/* Debit balance (>= 0) in pinkish rose color */}
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-rose font-semibold">
                            {item.closing_balance >= 0 ? formatTallyNumber(item.closing_balance) : ''}
                          </td>
                          {/* Credit balance (< 0) in standard secondary text color */}
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-slate font-medium">
                            {item.closing_balance < 0 ? formatTallyNumber(item.closing_balance) : ''}
                          </td>
                        </>
                      )}
                    </tr>
                  );
                })}
                {breakdown.length === 0 ? (
                  <tr>
                    <td colSpan={isCompareActive ? 4 : 4} className="text-center text-tally-muted py-8 font-normal">
                      No subgroups or ledgers found.
                    </td>
                  </tr>
                ) : (
                  /* Grand Total Row matching Tally exactly */
                  <tr className="border-t-2 border-b-[3px] border-[#e3e8ee] font-semibold cursor-default bg-[#f6f9fc]">
                    <td className="p-4 text-sm text-tally-slate truncate border-r border-[#e3e8ee]/40">Grand Total</td>
                    {isCompareActive ? (
                      <>
                        <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-tally-rose font-semibold border-r border-[#e3e8ee]/30 truncate">
                          {formatNettAmount(totalClosingA)}
                        </td>
                        <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 font-semibold border-r border-[#e3e8ee]/30 truncate">
                          {formatNettAmount(totalClosingB)}
                        </td>
                        <td className={`p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] ${getVariance(totalClosingA, totalClosingB).className} truncate`}>
                          {getVariance(totalClosingA, totalClosingB).text}
                        </td>
                      </>
                    ) : (
                      <>
                        <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-[#475569]">
                          {formatNettAmount(totalNetA)}
                        </td>
                        {/* Total Debit balance */}
                        <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-tally-rose font-semibold">
                          {totalClosingA >= 0 ? formatTallyNumber(totalClosingA) : ''}
                        </td>
                        {/* Total Credit balance */}
                        <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-tally-slate font-semibold">
                          {totalClosingA < 0 ? formatTallyNumber(totalClosingA) : ''}
                        </td>
                      </>
                    )}
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
