import { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useDashboard } from '../hooks/useDashboardData';
import * as api from '../services/api';

/**
 * Format a value with a proper Dr/Cr suffix for Nett Cash Flow
 */
function formatNettFlow(value) {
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
 * Format simple numbers for Debit / Credit / Inflow / Outflow columns without suffixes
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

/**
 * Calculate variance percentage safely
 */
function getVariance(valA, valB) {
  if (!valB || valB === 0) {
    return { text: valA > 0 ? '+100.0%' : '—', className: 'text-tally-emerald font-semibold' };
  }
  const pct = ((valA - valB) / Math.abs(valB)) * 100;
  if (pct === 0) return { text: '0.0%', className: 'text-slate-400 font-medium' };
  const sign = pct > 0 ? '+' : '';
  const className = pct > 0 ? 'text-tally-emerald font-semibold' : 'text-tally-rose font-semibold';
  return { text: `${sign}${pct.toFixed(1)}%`, className };
}

export default function CashFlowDrillDownModal({ isOpen, onClose, groupName, ledgerName, onDrillGroup, onDrillLedger }) {
  const { selectedCompany, fromDate, toDate, isCompareActive, compareFromDate, compareToDate } = useDashboard();
  const [searchParams, setSearchParams] = useSearchParams();
  
  // Navigation stack: starts with 'Group Cash Flow'
  const [navStack, setNavStack] = useState(() => {
    if (groupName && groupName !== 'Group Cash Flow') {
      return ['Group Cash Flow', groupName];
    }
    return ['Group Cash Flow'];
  });
  
  // View states: 'group' | 'summary' | 'vouchers'
  const [viewMode, setViewMode] = useState(() => {
    const params = new URLSearchParams(window.location.search);
    return (params.get('mfrom') && params.get('mto')) ? 'vouchers' : (ledgerName ? 'summary' : 'group');
  });
  
  // Display type: 'nett' (Nett Flow) | 'inout' (Inflow / Outflow)
  const [viewType, setViewType] = useState('inout');
  
  // Group level state
  const [breakdown, setBreakdown] = useState([]);
  const [compareBreakdown, setCompareBreakdown] = useState([]);
  
  // Monthly summary level state
  const [selectedLedger, setSelectedLedger] = useState(() => ledgerName || null);
  const [monthlySummary, setMonthlySummary] = useState(null);
  const [compareMonthlySummary, setCompareMonthlySummary] = useState(null);

  
  // Voucher level state
  const [selectedMonth, setSelectedMonth] = useState(() => {
    const params = new URLSearchParams(window.location.search);
    const mfrom = params.get('mfrom');
    const mto = params.get('mto');
    const mname = params.get('mname');
    return (mfrom && mto) ? { from_date: mfrom, to_date: mto, month_name: mname || 'Vouchers' } : null;
  });
  const [vouchers, setVouchers] = useState([]);

  
  // Zero-balance filter state
  const [showZeroBalance, setShowZeroBalance] = useState(false);
  
  const [loading, setLoading] = useState(false);

  // Sync route props (groupName / ledgerName) into modal view mode & state
  useEffect(() => {
    if (!isOpen || !selectedCompany) return;

    const mfrom = searchParams.get('mfrom');
    const mto = searchParams.get('mto');
    const mname = searchParams.get('mname');

    if (ledgerName) {
      // Level 4: Ledger Monthly Cash Flow Summary
      setSelectedLedger(ledgerName);
      setLoading(true);

      const fetches = [
        api.fetchLedgerCashFlowMonthly(selectedCompany.company_id, ledgerName, fromDate, toDate)
      ];
      if (isCompareActive && compareFromDate && compareToDate) {
        fetches.push(
          api.fetchLedgerCashFlowMonthly(selectedCompany.company_id, ledgerName, compareFromDate, compareToDate)
        );
      }
      if (mfrom && mto) {
        fetches.push(api.fetchLedgerVouchers(selectedCompany.company_id, ledgerName, mfrom, mto));
      }

      Promise.all(fetches)
        .then((results) => {
          const summaryData = results[0];
          const compareSummaryData = isCompareActive ? results[1] : null;
          const voucherData = (mfrom && mto) ? (isCompareActive ? results[2] : results[1]) : null;

          setMonthlySummary(summaryData);
          setCompareMonthlySummary(compareSummaryData);

          if (voucherData && mfrom && mto) {
            setVouchers(voucherData || []);
            setSelectedMonth({ from_date: mfrom, to_date: mto, month_name: mname || 'Vouchers' });
            setViewMode('vouchers');
          } else {
            setSelectedMonth(null);
            setVouchers([]);
            setViewMode('summary');
          }
        })
        .catch(() => {
          setMonthlySummary(null);
          setCompareMonthlySummary(null);
          setVouchers([]);
          setViewMode('summary');
        })
        .finally(() => setLoading(false));

    } else if (groupName && groupName !== 'Group Cash Flow') {
      // Level 3: Group Cash Flow Breakdown
      setNavStack(['Group Cash Flow', groupName]);
      if (!mfrom || !mto) {
        setSelectedLedger(null);
        setMonthlySummary(null);
        setCompareMonthlySummary(null);
        setSelectedMonth(null);
        setVouchers([]);
        setViewMode('group');
      }
    } else {
      // Level 2: Top-level Cash Flow List
      setNavStack(['Group Cash Flow']);
      if (!mfrom || !mto) {
        setSelectedLedger(null);
        setMonthlySummary(null);
        setCompareMonthlySummary(null);
        setSelectedMonth(null);
        setVouchers([]);
        setViewMode('group');
      }
    }

  }, [isOpen, groupName, ledgerName, selectedCompany, fromDate, toDate, compareFromDate, compareToDate, isCompareActive, searchParams]);


  const currentGroup = navStack[navStack.length - 1];

  // Fetch group breakdown whenever navigation stack or zero balance filter changes
  useEffect(() => {
    if (!isOpen || !selectedCompany || viewMode !== 'group') return;
    setLoading(true);
    setBreakdown([]);
    setCompareBreakdown([]);
    api.clearClientCache();

    const queryGroup = currentGroup === 'Group Cash Flow' ? null : currentGroup;


    const fetches = [
      api.fetchCashFlowBreakdown(selectedCompany.company_id, queryGroup, fromDate, toDate, showZeroBalance)
    ];

    if (isCompareActive && compareFromDate && compareToDate) {
      fetches.push(
        api.fetchCashFlowBreakdown(selectedCompany.company_id, queryGroup, compareFromDate, compareToDate, showZeroBalance)
      );
    }

    Promise.all(fetches)
      .then(([dataA, dataB]) => {
        setBreakdown(dataA || []);
        if (isCompareActive) {
          setCompareBreakdown(dataB || []);
        } else {
          setCompareBreakdown([]);
        }
      })
      .catch(() => {
        setBreakdown([]);
        setCompareBreakdown([]);
      })
      .finally(() => setLoading(false));
  }, [isOpen, currentGroup, selectedCompany, fromDate, toDate, compareFromDate, compareToDate, isCompareActive, viewMode, showZeroBalance]);

  // Handle click on items in Group Breakdown table
  const handleGroupItemClick = async (item) => {
    if (item.is_group) {
      if (onDrillGroup) {
        onDrillGroup(item.name);
      } else {
        setNavStack((prev) => [...prev, item.name]);
      }
    } else {
      if (onDrillLedger) {
        onDrillLedger(item.name);
      } else {
        if (!selectedCompany) return;
        setSelectedLedger(item.name);
        setViewMode('summary');
        setLoading(true);
        try {
          const fetches = [
            api.fetchLedgerCashFlowMonthly(selectedCompany.company_id, item.name, fromDate, toDate)
          ];
          if (isCompareActive && compareFromDate && compareToDate) {
            fetches.push(
              api.fetchLedgerCashFlowMonthly(selectedCompany.company_id, item.name, compareFromDate, compareToDate)
            );
          }
          const [summaryData, compareSummaryData] = await Promise.all(fetches);
          setMonthlySummary(summaryData);
          setCompareMonthlySummary(isCompareActive ? compareSummaryData : null);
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
    const monthName = monthEntry.month_name || monthEntry.itemA?.month_name || monthEntry.itemB?.month_name || '';
    if (!fromDateStr || !toDateStr) return;

    setSelectedMonth(monthEntry);
    setViewMode('vouchers');
    setSearchParams((prev) => {
      const next = new URLSearchParams(prev);
      next.set('mfrom', fromDateStr);
      next.set('mto', toDateStr);
      if (monthName) next.set('mname', monthName);
      return next;
    }, { replace: true });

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
      setSelectedMonth(null);
      setVouchers([]);
      setViewMode('summary');
      setSearchParams((prev) => {
        const next = new URLSearchParams(prev);
        next.delete('mfrom');
        next.delete('mto');
        next.delete('mname');
        return next;
      }, { replace: true });
    } else if (viewMode === 'summary') {
      setSelectedLedger(null);
      setMonthlySummary(null);
      setViewMode('group');
      setSearchParams((prev) => {
        const next = new URLSearchParams(prev);
        next.delete('mfrom');
        next.delete('mto');
        next.delete('mname');
        return next;
      }, { replace: true });
    } else if (navStack.length > 1) {
      setNavStack(navStack.slice(0, -1));
    } else {
      onClose();
    }
  };


  if (!isOpen) return null;

  const dateRangeLabel = isCompareActive
    ? `Period A: ${formatTallyDate(fromDate)} to ${formatTallyDate(toDate)} | Period B: ${formatTallyDate(compareFromDate)} to ${formatTallyDate(compareToDate)}`
    : `${formatTallyDate(fromDate)} TO ${formatTallyDate(toDate)}`;

  // Calculations for totals
  const totalInflow = breakdown.reduce((sum, item) => sum + item.inflow, 0);
  const totalOutflow = breakdown.reduce((sum, item) => sum + item.outflow, 0);
  const totalNetFlow = breakdown.reduce((sum, item) => sum + item.net_flow, 0);

  const compareTotalInflow = compareBreakdown.reduce((sum, item) => sum + item.inflow, 0);
  const compareTotalOutflow = compareBreakdown.reduce((sum, item) => sum + item.outflow, 0);
  const compareTotalNetFlow = compareBreakdown.reduce((sum, item) => sum + item.net_flow, 0);

  // Month-wise Grand Totals for summary
  const summaryTotalInflow = monthlySummary
    ? monthlySummary.monthly_breakdown.reduce((sum, item) => sum + item.inflow, 0)
    : 0;
  const summaryTotalOutflow = monthlySummary
    ? monthlySummary.monthly_breakdown.reduce((sum, item) => sum + item.outflow, 0)
    : 0;
  const summaryTotalNetFlow = summaryTotalInflow - summaryTotalOutflow;

  const compareSummaryTotalInflow = compareMonthlySummary
    ? compareMonthlySummary.monthly_breakdown.reduce((sum, item) => sum + item.inflow, 0)
    : 0;
  const compareSummaryTotalOutflow = compareMonthlySummary
    ? compareMonthlySummary.monthly_breakdown.reduce((sum, item) => sum + item.outflow, 0)
    : 0;
  const compareSummaryTotalNetFlow = compareSummaryTotalInflow - compareSummaryTotalOutflow;

  // Month alignment logic for compare mode
  const fyMonthOrder = {
    'april': 0, 'may': 1, 'june': 2, 'july': 3, 'august': 4, 'september': 5,
    'october': 6, 'november': 7, 'december': 8, 'january': 9, 'february': 10, 'march': 11
  };

  let alignedMonthlyBreakdown = [];
  if (monthlySummary) {
    if (isCompareActive && compareMonthlySummary) {
      const aMap = {};
      monthlySummary.monthly_breakdown.forEach((item) => {
        const coreName = item.month_name.split(' ')[0].toLowerCase();
        aMap[coreName] = item;
      });

      const bMap = {};
      compareMonthlySummary.monthly_breakdown.forEach((item) => {
        const coreName = item.month_name.split(' ')[0].toLowerCase();
        bMap[coreName] = item;
      });

      const allCoreNames = Array.from(new Set([...Object.keys(aMap), ...Object.keys(bMap)]));
      allCoreNames.sort((a, b) => {
        const idxA = fyMonthOrder[a] !== undefined ? fyMonthOrder[a] : 99;
        const idxB = fyMonthOrder[b] !== undefined ? fyMonthOrder[b] : 99;
        return idxA - idxB;
      });

      alignedMonthlyBreakdown = allCoreNames.map((coreName) => {
        const itemA = aMap[coreName];
        const itemB = bMap[coreName];
        const displayName = (itemA ? itemA.month_name.split(' ')[0] : itemB.month_name.split(' ')[0]);

        return {
          month_core: coreName,
          month_name: displayName,
          itemA: itemA || { inflow: 0, outflow: 0, net_flow: 0 },
          itemB: itemB || { inflow: 0, outflow: 0, net_flow: 0 },
          from_date: itemA ? itemA.from_date : (itemB ? itemB.from_date : null),
          to_date: itemA ? itemA.to_date : (itemB ? itemB.to_date : null)
        };
      });
    } else {
      alignedMonthlyBreakdown = monthlySummary.monthly_breakdown.map((item) => ({
        month_core: item.month_name.split(' ')[0].toLowerCase(),
        month_name: item.month_name,
        itemA: item,
        itemB: { inflow: 0, outflow: 0, net_flow: 0 },
        from_date: item.from_date,
        to_date: item.to_date
      }));
    }
  }

  // Group alignment logic for compare mode
  let alignedBreakdown = [];
  if (isCompareActive) {
    const aMap = {};
    breakdown.forEach((item) => {
      aMap[item.name] = item;
    });
    const bMap = {};
    compareBreakdown.forEach((item) => {
      bMap[item.name] = item;
    });

    const allNames = Array.from(new Set([...Object.keys(aMap), ...Object.keys(bMap)]));
    alignedBreakdown = allNames.map((name) => {
      const itemA = aMap[name];
      const itemB = bMap[name];
      return {
        name,
        is_group: itemA ? itemA.is_group : (itemB ? itemB.is_group : false),
        inflowA: itemA ? itemA.inflow : 0,
        outflowA: itemA ? itemA.outflow : 0,
        netFlowA: itemA ? itemA.net_flow : 0,
        inflowB: itemB ? itemB.inflow : 0,
        outflowB: itemB ? itemB.outflow : 0,
        netFlowB: itemB ? itemB.net_flow : 0
      };
    });
  } else {
    alignedBreakdown = breakdown.map((item) => ({
      name: item.name,
      is_group: item.is_group,
      inflowA: item.inflow,
      outflowA: item.outflow,
      netFlowA: item.net_flow,
      inflowB: 0,
      outflowB: 0,
      netFlowB: 0
    }));
  }

  // Smart sort alignedBreakdown:
  // Active rows with non-zero transactions sit at the TOP
  // Empty rows ($0.00) sit grouped at the BOTTOM
  alignedBreakdown.sort((a, b) => {
    const hasDataA = (Math.abs(a.inflowA) > 0 || Math.abs(a.outflowA) > 0 || Math.abs(a.netFlowA) > 0 || Math.abs(a.inflowB) > 0 || Math.abs(a.outflowB) > 0 || Math.abs(a.netFlowB) > 0) ? 1 : 0;
    const hasDataB = (Math.abs(b.inflowA) > 0 || Math.abs(b.outflowA) > 0 || Math.abs(b.netFlowA) > 0 || Math.abs(b.inflowB) > 0 || Math.abs(b.outflowB) > 0 || Math.abs(b.netFlowB) > 0) ? 1 : 0;

    if (hasDataA !== hasDataB) {
      return hasDataB - hasDataA; // 1 (has data) comes before 0 (no data)
    }

    return a.name.localeCompare(b.name);
  });

  // Custom SVG Bar Chart Calculation parameters
  let maxFlowVal = 10000;
  if (monthlySummary) {
    let allVals = [];
    if (isCompareActive && compareMonthlySummary) {
      allVals = alignedMonthlyBreakdown.flatMap((m) => [Math.abs(m.itemA.net_flow), Math.abs(m.itemB.net_flow)]);
    } else {
      allVals = alignedMonthlyBreakdown.flatMap((m) => [m.itemA.inflow, m.itemA.outflow]);
    }
    maxFlowVal = Math.max(...allVals, 10000);
  }

  return (
    <div className="fixed top-0 left-[88px] right-0 bottom-0 bg-[#f8fafc] z-50 flex justify-center overflow-y-auto pt-16 pb-8" onClick={onClose}>
      <div className={`w-full ${isCompareActive ? 'max-w-[1600px]' : 'max-w-[1400px]'} bg-white min-h-[calc(100vh-120px)] h-fit mx-6 rounded-lg border border-[#e3e8ee] shadow-[0_4px_6px_-1px_rgba(0,0,0,0.05),_0_2px_4px_-1px_rgba(0,0,0,0.03)] py-6 px-8 flex flex-col`} onClick={(e) => e.stopPropagation()}>
        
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
                  ? `${selectedLedger} - ${selectedMonth.month_name.toUpperCase()} CASH REGISTER`
                  : viewMode === 'summary'
                  ? `${selectedLedger} CASH FLOW SUMMARY`
                  : `${currentGroup} FLOW BREAKDOWN`}
                {isCompareActive && (
                  <span className="text-[10px] font-bold text-slate-500 uppercase bg-slate-100 border border-slate-300 px-2 py-0.5 rounded normal-case font-sans tracking-normal select-none">
                    Comparison Active
                  </span>
                )}
              </h2>
            </div>
          </div>

          <div className="flex items-center gap-6">
            {viewMode === 'group' && (
              <>
                <label className="flex items-center gap-2 text-xs text-slate-600 font-medium cursor-pointer select-none border border-slate-200 px-3 py-1.5 rounded-md bg-slate-50 hover:bg-slate-100 transition-colors">
                  <input
                    type="checkbox"
                    checked={showZeroBalance}
                    onChange={(e) => setShowZeroBalance(e.target.checked)}
                    className="w-4 h-4 text-emerald-600 rounded border-slate-300 focus:ring-emerald-500 cursor-pointer"
                  />
                  <span>Show Zero-Balance Accounts</span>
                </label>
                <div className="flex bg-[#f1f5f9] p-0.5 rounded-lg border border-[#e2e8f0]">
                <button
                  className={`px-3 py-1 text-xs font-semibold rounded-md transition-all duration-150 ${
                    viewType === 'inout'
                      ? 'bg-white text-tally-slate shadow-sm'
                      : 'text-[#64748d] hover:text-[#334155]'
                  }`}
                  onClick={() => setViewType('inout')}
                >
                  Inflow / Outflow
                </button>
                <button
                  className={`px-3 py-1 text-xs font-semibold rounded-md transition-all duration-150 ${
                    viewType === 'nett'
                      ? 'bg-white text-tally-slate shadow-sm'
                      : 'text-[#64748d] hover:text-[#334155]'
                  }`}
                  onClick={() => setViewType('nett')}
                >
                  Nett Flow Only
                </button>
                </div>
              </>
            )}
            <div className="font-sans text-xs font-semibold tracking-[0.5px] text-tally-muted tabular-nums">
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
             VIEW 3: Vouchers List for Selected Month
             =========================================== */
          <table className="w-full border-collapse">
            <thead>
              <tr className="select-none">
                <th className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-left">Date</th>
                <th className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-left">Type</th>
                <th className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-left">Particulars</th>
                <th className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-right">Inflow (Receipt)</th>
                <th className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-right">Outflow (Payment)</th>
              </tr>
            </thead>
            <tbody>
              {vouchers.map((v, i) => (
                <tr key={i} className="hover:bg-[#f6f9fc] transition-colors duration-100 ease-in-out cursor-default">
                  <td className="p-4 text-sm font-medium border-b border-[#e3e8ee] text-tally-slate">{v.date}</td>
                  <td className="p-4 text-sm font-medium border-b border-[#e3e8ee]">
                    <span className="inline-flex items-center text-xxs font-medium py-0.5 px-2 rounded-pill bg-[#e0f2fe] text-[#0369a1] select-none uppercase tracking-[0.1px]">{v.voucher_type}</span>
                  </td>
                  <td className="p-4 text-sm font-medium border-b border-[#e3e8ee] text-tally-slate max-w-[300px] overflow-hidden text-ellipsis whitespace-nowrap">
                    {v.particulars || v.party_name || '—'}
                  </td>
                  <td className="p-4 text-sm font-medium border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-emerald">
                    {v.credit_amount > 0 ? formatTallyNumber(v.credit_amount) : ''}
                  </td>
                  <td className="p-4 text-sm font-medium border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-rose">
                    {v.debit_amount > 0 ? formatTallyNumber(v.debit_amount) : ''}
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
        ) : viewMode === 'summary' && monthlySummary ? (
          /* ===========================================
             VIEW 2: Ledger Monthly Summary with Graph
             =========================================== */
          <div className="flex flex-col gap-6">
            <div className="overflow-x-auto">
              <table className="w-full border-collapse min-w-[1000px] table-fixed">
                {isCompareActive ? (
                  <colgroup>
                    <col className="w-[19%]" />
                    <col className="w-[9%]" />
                    <col className="w-[9%]" />
                    <col className="w-[8%]" />
                    <col className="w-[9%]" />
                    <col className="w-[9%]" />
                    <col className="w-[8%]" />
                    <col className="w-[9%]" />
                    <col className="w-[9%]" />
                    <col className="w-[11%]" />
                  </colgroup>
                ) : (
                  <colgroup>
                    <col className="w-[40%]" />
                    <col className="w-[20%]" />
                    <col className="w-[20%]" />
                    <col className="w-[20%]" />
                  </colgroup>
                )}
                <thead>
                  {isCompareActive ? (
                    <tr className="select-none bg-[#f1f5f9] text-xxs font-bold text-tally-muted uppercase tracking-[0.8px]">
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-left">Month</th>
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-right">Period A Inflow</th>
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-right">Period B Inflow</th>
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-right">Var %</th>
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-right">Period A Outflow</th>
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-right">Period B Outflow</th>
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-right">Var %</th>
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-right">Period A Nett</th>
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-right">Period B Nett</th>
                      <th className="p-3 border-b border-[#e3e8ee] text-right">Var %</th>
                    </tr>
                  ) : (
                    <>
                      <tr className="select-none">
                        <th rowSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-left align-middle">Month</th>
                        <th colSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-center">Transactions</th>
                        <th rowSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-right align-middle">Nett Flow</th>
                      </tr>
                      <tr className="select-none">
                        <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 border-b border-[#e3e8ee] text-right">Inflow</th>
                        <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 border-b border-[#e3e8ee] text-right">Outflow</th>
                      </tr>
                    </>
                  )}
                </thead>
                <tbody>
                  {/* Aligned Monthly Breakdown Rows */}
                  {alignedMonthlyBreakdown.map((item, i) => (
                    <tr key={i} onClick={() => handleMonthClick(item)} className="hover:bg-[#f6f9fc] transition-colors duration-100 ease-in-out cursor-pointer">
                      <td className={`p-4 text-sm font-medium border-b border-[#e3e8ee] text-tally-slate ${isCompareActive ? 'border-r border-[#e3e8ee]' : ''}`}>{item.month_name}</td>
                      {isCompareActive ? (
                        <>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-emerald font-semibold">
                            {item.itemA.inflow > 0 ? formatTallyNumber(item.itemA.inflow) : '—'}
                          </td>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 font-semibold">
                            {item.itemB.inflow > 0 ? formatTallyNumber(item.itemB.inflow) : '—'}
                          </td>
                          <td className={`p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] ${getVariance(item.itemA.inflow, item.itemB.inflow).className}`}>
                            {getVariance(item.itemA.inflow, item.itemB.inflow).text}
                          </td>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-rose font-semibold">
                            {item.itemA.outflow > 0 ? formatTallyNumber(item.itemA.outflow) : '—'}
                          </td>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 font-semibold">
                            {item.itemB.outflow > 0 ? formatTallyNumber(item.itemB.outflow) : '—'}
                          </td>
                          <td className={`p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] ${getVariance(item.itemA.outflow, item.itemB.outflow).className}`}>
                            {getVariance(item.itemA.outflow, item.itemB.outflow).text}
                          </td>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-[#475569] font-medium">
                            {formatNettFlow(item.itemA.net_flow)}
                          </td>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 font-medium">
                            {formatNettFlow(item.itemB.net_flow)}
                          </td>
                          <td className={`p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] ${getVariance(item.itemA.net_flow, item.itemB.net_flow).className}`}>
                            {getVariance(item.itemA.net_flow, item.itemB.net_flow).text}
                          </td>
                        </>
                      ) : (
                        <>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-emerald font-semibold">
                            {item.itemA.inflow > 0 ? formatTallyNumber(item.itemA.inflow) : '—'}
                          </td>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-rose font-semibold">
                            {item.itemA.outflow > 0 ? formatTallyNumber(item.itemA.outflow) : '—'}
                          </td>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-[#475569] font-medium">
                            {formatNettFlow(item.itemA.net_flow)}
                          </td>
                        </>
                      )}
                    </tr>
                  ))}

                  {/* Grand Total Row */}
                  <tr className="border-t-2 border-b-[3px] border-[#e3e8ee] font-semibold cursor-default bg-[#f6f9fc]">
                    <td className={`p-4 text-sm text-tally-slate ${isCompareActive ? 'border-r border-[#e3e8ee]' : ''}`}>Grand Total</td>
                    {isCompareActive ? (
                      <>
                        <td className="p-4 text-sm text-right font-sans border-r border-[#e3e8ee] tabular-nums tracking-[-0.2px] text-tally-emerald">
                          {formatTallyNumber(summaryTotalInflow)}
                        </td>
                        <td className="p-4 text-sm text-right font-sans border-r border-[#e3e8ee] tabular-nums tracking-[-0.2px] text-sky-600">
                          {formatTallyNumber(compareSummaryTotalInflow)}
                        </td>
                        <td className={`p-4 text-sm text-right font-sans border-r border-[#e3e8ee] tabular-nums tracking-[-0.2px] ${getVariance(summaryTotalInflow, compareSummaryTotalInflow).className}`}>
                          {getVariance(summaryTotalInflow, compareSummaryTotalInflow).text}
                        </td>
                        <td className="p-4 text-sm text-right font-sans border-r border-[#e3e8ee] tabular-nums tracking-[-0.2px] text-tally-rose">
                          {formatTallyNumber(summaryTotalOutflow)}
                        </td>
                        <td className="p-4 text-sm text-right font-sans border-r border-[#e3e8ee] tabular-nums tracking-[-0.2px] text-sky-600">
                          {formatTallyNumber(compareSummaryTotalOutflow)}
                        </td>
                        <td className={`p-4 text-sm text-right font-sans border-r border-[#e3e8ee] tabular-nums tracking-[-0.2px] ${getVariance(summaryTotalOutflow, compareSummaryTotalOutflow).className}`}>
                          {getVariance(summaryTotalOutflow, compareSummaryTotalOutflow).text}
                        </td>
                        <td className="p-4 text-sm text-right font-sans border-r border-[#e3e8ee] tabular-nums tracking-[-0.2px] text-[#475569]">
                          {formatNettFlow(summaryTotalNetFlow)}
                        </td>
                        <td className="p-4 text-sm text-right font-sans border-r border-[#e3e8ee] tabular-nums tracking-[-0.2px] text-sky-600">
                          {formatNettFlow(compareSummaryTotalNetFlow)}
                        </td>
                        <td className={`p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] ${getVariance(summaryTotalNetFlow, compareSummaryTotalNetFlow).className}`}>
                          {getVariance(summaryTotalNetFlow, compareSummaryTotalNetFlow).text}
                        </td>
                      </>
                    ) : (
                      <>
                        <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-tally-emerald">
                          {formatTallyNumber(summaryTotalInflow)}
                        </td>
                        <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-tally-rose">
                          {formatTallyNumber(summaryTotalOutflow)}
                        </td>
                        <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-[#475569]">
                          {formatNettFlow(summaryTotalNetFlow)}
                        </td>
                      </>
                    )}
                  </tr>
                </tbody>
              </table>
            </div>

            {/* Custom SVG Bar Chart rendering monthly Inflow & Outflow side-by-side or Net Flow comparison */}
            <div className="border border-[#e3e8ee] rounded-lg p-4 bg-[#f6f9fc] mt-2 select-none">
              <div className="text-[11px] font-bold text-tally-muted tracking-[0.5px] mb-4 uppercase flex justify-between items-center">
                <span>{isCompareActive ? "Monthly Net Cash Flow Comparison" : "Monthly Cash Flow Breakdown (Inflow vs Outflow)"}</span>
                <div className="flex gap-4">
                  {isCompareActive ? (
                    <>
                      <span className="flex items-center gap-1.5 text-[10px]"><span className="w-2.5 h-2.5 bg-[#10b981] rounded-sm"></span>Period A</span>
                      <span className="flex items-center gap-1.5 text-[10px]"><span className="w-2.5 h-2.5 bg-[#6ee7b7] rounded-sm"></span>Period B</span>
                    </>
                  ) : (
                    <>
                      <span className="flex items-center gap-1.5 text-[10px]"><span className="w-2.5 h-2.5 bg-[#10b981] rounded-sm"></span>Inflow</span>
                      <span className="flex items-center gap-1.5 text-[10px]"><span className="w-2.5 h-2.5 bg-[#ef4444] rounded-sm"></span>Outflow</span>
                    </>
                  )}
                </div>
              </div>
              <div className="relative w-full h-[220px]">
                <svg width="100%" height="100%" viewBox="0 0 800 200" preserveAspectRatio="none">
                  {/* Grid Lines & Ticks */}
                  <line x1="50" y1="20" x2="780" y2="20" stroke="#e3e8ee" strokeWidth="0.5" strokeDasharray="4 4" />
                  <line x1="50" y1="60" x2="780" y2="60" stroke="#e3e8ee" strokeWidth="0.5" strokeDasharray="4 4" />
                  <line x1="50" y1="100" x2="780" y2="100" stroke={isCompareActive ? "#94a3b8" : "#e3e8ee"} strokeWidth={isCompareActive ? "1" : "0.5"} strokeDasharray={isCompareActive ? "" : "4 4"} />
                  <line x1="50" y1="140" x2="780" y2="140" stroke="#e3e8ee" strokeWidth="0.5" strokeDasharray="4 4" />
                  <line x1="50" y1="180" x2="780" y2="180" stroke={isCompareActive ? "#e3e8ee" : "#94a3b8"} strokeWidth={isCompareActive ? "0.5" : "1"} strokeDasharray={isCompareActive ? "4 4" : ""} />

                  {/* Left Axis Labels */}
                  {isCompareActive ? (
                    <>
                      <text x="45" y="24" fontSize="9" textAnchor="end" fill="#64748d">+{Math.round(maxFlowVal).toLocaleString('en-IN')}</text>
                      <text x="45" y="64" fontSize="9" textAnchor="end" fill="#64748d">+{Math.round(maxFlowVal * 0.5).toLocaleString('en-IN')}</text>
                      <text x="45" y="104" fontSize="9" textAnchor="end" fill="#64748d">0</text>
                      <text x="45" y="144" fontSize="9" textAnchor="end" fill="#64748d">-{Math.round(maxFlowVal * 0.5).toLocaleString('en-IN')}</text>
                      <text x="45" y="184" fontSize="9" textAnchor="end" fill="#64748d">-{Math.round(maxFlowVal).toLocaleString('en-IN')}</text>
                    </>
                  ) : (
                    <>
                      <text x="45" y="24" fontSize="9" textAnchor="end" fill="#64748d">{Math.round(maxFlowVal).toLocaleString('en-IN')}</text>
                      <text x="45" y="74" fontSize="9" textAnchor="end" fill="#64748d">{Math.round(maxFlowVal * 0.66).toLocaleString('en-IN')}</text>
                      <text x="45" y="124" fontSize="9" textAnchor="end" fill="#64748d">{Math.round(maxFlowVal * 0.33).toLocaleString('en-IN')}</text>
                      <text x="45" y="184" fontSize="9" textAnchor="end" fill="#64748d">0</text>
                    </>
                  )}

                  {/* Bars & Labels */}
                  {alignedMonthlyBreakdown.map((m, idx) => {
                    const barWidth = 14;
                    const xOffset = 50 + 20; 
                    const totalSpacing = 710 / Math.max(alignedMonthlyBreakdown.length, 1);
                    const xCenter = xOffset + idx * totalSpacing + totalSpacing / 2;

                    if (isCompareActive) {
                      // Period A Nett Flow Bar
                      const valA = m.itemA.net_flow;
                      const heightA = (Math.abs(valA) / maxFlowVal) * 80;
                      const yA = valA >= 0 ? 100 - heightA : 100;
                      const fillA = valA >= 0 ? "#10b981" : "#ef4444";
                      const xA = xCenter - barWidth - 1;

                      // Period B Nett Flow Bar (lighter version)
                      const valB = m.itemB.net_flow;
                      const heightB = (Math.abs(valB) / maxFlowVal) * 80;
                      const yB = valB >= 0 ? 100 - heightB : 100;
                      const fillB = valB >= 0 ? "#6ee7b7" : "#fca5a5";
                      const xB = xCenter + 1;

                      const monthShort = m.month_name.slice(0, 3);

                      return (
                        <g key={idx}>
                          {Math.abs(valA) > 0 && (
                            <rect
                              x={xA}
                              y={yA}
                              width={barWidth}
                              height={heightA}
                              fill={fillA}
                              rx="1"
                            />
                          )}
                          {Math.abs(valB) > 0 && (
                            <rect
                              x={xB}
                              y={yB}
                              width={barWidth}
                              height={heightB}
                              fill={fillB}
                              rx="1"
                            />
                          )}
                          <text
                            x={xCenter}
                            y="195"
                            fontSize="9"
                            textAnchor="middle"
                            fill="#475569"
                            fontWeight="500"
                          >
                            {monthShort}
                          </text>
                        </g>
                      );
                    } else {
                      // Standard Inflow / Outflow Bar
                      const infHeight = (m.itemA.inflow / maxFlowVal) * 160;
                      const infY = 180 - infHeight;
                      const infX = xCenter - barWidth - 1;

                      const outHeight = (m.itemA.outflow / maxFlowVal) * 160;
                      const outY = 180 - outHeight;
                      const outX = xCenter + 1;

                      const monthShort = m.month_name.slice(0, 3);

                      return (
                        <g key={idx}>
                          {m.itemA.inflow > 0 && (
                            <rect
                              x={infX}
                              y={infY}
                              width={barWidth}
                              height={infHeight}
                              fill="#10b981"
                              rx="1"
                            />
                          )}
                          {m.itemA.outflow > 0 && (
                            <rect
                              x={outX}
                              y={outY}
                              width={barWidth}
                              height={outHeight}
                              fill="#ef4444"
                              rx="1"
                            />
                          )}
                          <text
                            x={xCenter}
                            y="195"
                            fontSize="9"
                            textAnchor="middle"
                            fill="#475569"
                            fontWeight="500"
                          >
                            {monthShort}
                          </text>
                        </g>
                      );
                    }
                  })}
                </svg>
              </div>
            </div>
          </div>
        ) : (
          /* ===========================================
             VIEW 1: Group / Subgroup / Ledger Breakdown Table
             =========================================== */
          <div className="overflow-x-auto">
            <table className="w-full border-collapse min-w-[1000px] table-fixed">
              {isCompareActive ? (
                viewType === 'inout' ? (
                  <colgroup>
                    <col className="w-[28%]" />
                    <col className="w-[12%]" />
                    <col className="w-[12%]" />
                    <col className="w-[12%]" />
                    <col className="w-[12%]" />
                    <col className="w-[12%]" />
                    <col className="w-[12%]" />
                  </colgroup>
                ) : (
                  <colgroup>
                    <col className="w-[40%]" />
                    <col className="w-[20%]" />
                    <col className="w-[20%]" />
                    <col className="w-[20%]" />
                  </colgroup>
                )
              ) : (
                viewType === 'inout' ? (
                  <colgroup>
                    <col className="w-[50%]" />
                    <col className="w-[25%]" />
                    <col className="w-[25%]" />
                  </colgroup>
                ) : (
                  <colgroup>
                    <col className="w-[70%]" />
                    <col className="w-[30%]" />
                  </colgroup>
                )
              )}
              <thead>
                {isCompareActive ? (
                  viewType === 'inout' ? (
                    <tr className="select-none bg-[#f1f5f9] text-xxs font-bold text-tally-muted uppercase tracking-[0.8px]">
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-left">Particulars</th>
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-right">Period A Inflow</th>
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-right">Period B Inflow</th>
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-right">Var % (Inflow)</th>
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-right">Period A Outflow</th>
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-right">Period B Outflow</th>
                      <th className="p-3 border-b border-[#e3e8ee] text-right">Var % (Outflow)</th>
                    </tr>
                  ) : (
                    <tr className="select-none bg-[#f1f5f9] text-xxs font-bold text-tally-muted uppercase tracking-[0.8px]">
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-left">Particulars</th>
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-right">Period A Nett Flow</th>
                      <th className="p-3 border-b border-[#e3e8ee] border-r border-slate-300 text-right">Period B Nett Flow</th>
                      <th className="p-3 border-b border-[#e3e8ee] text-right">Var %</th>
                    </tr>
                  )
                ) : (
                  viewType === 'inout' ? (
                    <>
                      <tr className="select-none">
                        <th rowSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-left align-middle">Particulars</th>
                        <th colSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-center">Transactions</th>
                      </tr>
                      <tr className="select-none">
                        <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 border-b border-[#e3e8ee] text-right">Inflow</th>
                        <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 border-b border-[#e3e8ee] text-right">Outflow</th>
                      </tr>
                    </>
                  ) : (
                    <tr className="select-none">
                      <th className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-left">Particulars</th>
                      <th className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-right">Nett Flow</th>
                    </tr>
                  )
                )}
              </thead>
              <tbody>
                {alignedBreakdown.map((item, i) => (
                  <tr
                    key={i}
                    onClick={() => handleGroupItemClick(item)}
                    className="hover:bg-[#f6f9fc] transition-colors duration-100 ease-in-out cursor-pointer"
                  >
                    <td className={`p-4 text-sm font-semibold border-b border-[#e3e8ee] text-tally-slate ${isCompareActive ? 'border-r border-[#e3e8ee]' : ''}`}>
                      {item.name}
                      {item.is_group && (
                        <span className="ml-2 font-normal text-xxs bg-[#f1f5f9] text-[#475569] border border-[#cbd5e1] rounded px-1 py-0.5 select-none uppercase">Group</span>
                      )}
                    </td>
                    {isCompareActive ? (
                      viewType === 'inout' ? (
                        <>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-emerald font-semibold">
                            {item.inflowA > 0 ? formatTallyNumber(item.inflowA) : '—'}
                          </td>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 font-semibold">
                            {item.inflowB > 0 ? formatTallyNumber(item.inflowB) : '—'}
                          </td>
                          <td className={`p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] ${getVariance(item.inflowA, item.inflowB).className}`}>
                            {getVariance(item.inflowA, item.inflowB).text}
                          </td>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-rose font-semibold">
                            {item.outflowA > 0 ? formatTallyNumber(item.outflowA) : '—'}
                          </td>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 font-semibold">
                            {item.outflowB > 0 ? formatTallyNumber(item.outflowB) : '—'}
                          </td>
                          <td className={`p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] ${getVariance(item.outflowA, item.outflowB).className}`}>
                            {getVariance(item.outflowA, item.outflowB).text}
                          </td>
                        </>
                      ) : (
                        <>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-[#475569] font-semibold">
                            {formatNettFlow(item.netFlowA)}
                          </td>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] border-r border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 font-semibold">
                            {formatNettFlow(item.netFlowB)}
                          </td>
                          <td className={`p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] ${getVariance(item.netFlowA, item.netFlowB).className}`}>
                            {getVariance(item.netFlowA, item.netFlowB).text}
                          </td>
                        </>
                      )
                    ) : (
                      viewType === 'inout' ? (
                        <>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-emerald font-semibold">
                            {item.inflowA > 0 ? formatTallyNumber(item.inflowA) : ''}
                          </td>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-rose font-semibold">
                            {item.outflowA > 0 ? formatTallyNumber(item.outflowA) : ''}
                          </td>
                        </>
                      ) : (
                        <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-[#475569] font-semibold">
                          {formatNettFlow(item.netFlowA)}
                        </td>
                      )
                    )}
                  </tr>
                ))}

                {alignedBreakdown.length === 0 && (
                  <tr>
                    <td colSpan={isCompareActive ? (viewType === 'inout' ? 7 : 4) : (viewType === 'inout' ? 3 : 2)} className="text-center text-tally-muted py-8 font-normal">
                      No cash flow activities recorded in this group.
                    </td>
                  </tr>
                )}

                {/* Grand Total Row */}
                <tr className="border-t-2 border-b-[3px] border-[#e3e8ee] font-semibold cursor-default bg-[#f6f9fc]">
                  <td className={`p-4 text-sm text-tally-slate ${isCompareActive ? 'border-r border-[#e3e8ee]' : ''}`}>Grand Total</td>
                  {isCompareActive ? (
                    viewType === 'inout' ? (
                      <>
                        <td className="p-4 text-sm text-right font-sans border-r border-[#e3e8ee] tabular-nums tracking-[-0.2px] text-tally-emerald">
                          {formatTallyNumber(totalInflow)}
                        </td>
                        <td className="p-4 text-sm text-right font-sans border-r border-[#e3e8ee] tabular-nums tracking-[-0.2px] text-sky-600">
                          {formatTallyNumber(compareTotalInflow)}
                        </td>
                        <td className={`p-4 text-sm text-right font-sans border-r border-[#e3e8ee] tabular-nums tracking-[-0.2px] ${getVariance(totalInflow, compareTotalInflow).className}`}>
                          {getVariance(totalInflow, compareTotalInflow).text}
                        </td>
                        <td className="p-4 text-sm text-right font-sans border-r border-[#e3e8ee] tabular-nums tracking-[-0.2px] text-tally-rose">
                          {formatTallyNumber(totalOutflow)}
                        </td>
                        <td className="p-4 text-sm text-right font-sans border-r border-[#e3e8ee] tabular-nums tracking-[-0.2px] text-sky-600">
                          {formatTallyNumber(compareTotalOutflow)}
                        </td>
                        <td className={`p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] ${getVariance(totalOutflow, compareTotalOutflow).className}`}>
                          {getVariance(totalOutflow, compareTotalOutflow).text}
                        </td>
                      </>
                    ) : (
                      <>
                        <td className="p-4 text-sm text-right font-sans border-r border-[#e3e8ee] tabular-nums tracking-[-0.2px] text-[#475569]">
                          {formatNettFlow(totalNetFlow)}
                        </td>
                        <td className="p-4 text-sm text-right font-sans border-r border-[#e3e8ee] tabular-nums tracking-[-0.2px] text-sky-600">
                          {formatNettFlow(compareTotalNetFlow)}
                        </td>
                        <td className={`p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] ${getVariance(totalNetFlow, compareTotalNetFlow).className}`}>
                          {getVariance(totalNetFlow, compareTotalNetFlow).text}
                        </td>
                      </>
                    )
                  ) : (
                    viewType === 'inout' ? (
                      <>
                        <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-tally-emerald">
                          {formatTallyNumber(totalInflow)}
                        </td>
                        <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-tally-rose">
                          {formatTallyNumber(totalOutflow)}
                        </td>
                      </>
                    ) : (
                      <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-[#475569]">
                        {formatNettFlow(totalNetFlow)}
                      </td>
                    )
                  )}
                </tr>
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
