import { useState, useEffect } from 'react';
import { useDashboard } from '../hooks/useDashboardData';
import * as api from '../services/api';

/**
 * Format simple numbers for columns without suffixes
 */
function formatTallyNumber(value) {
  if (value === null || value === undefined || value === 0) return '0.00';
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

export default function ReceivablesPerformanceModal({ isOpen, onClose, onDrillLedger }) {
  const { 
    selectedCompany, 
    fromDate, 
    toDate,
    isCompareActive,
    compareFromDate,
    compareToDate
  } = useDashboard();
  
  const [data, setData] = useState([]);
  const [compareData, setCompareData] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!isOpen || !selectedCompany) return;

    if (!data || data.length === 0) {
      setLoading(true);
    }

    const primary = api.fetchReceivablesPaymentPerformance(selectedCompany.company_id, fromDate, toDate);
    const comparison = isCompareActive
      ? api.fetchReceivablesPaymentPerformance(selectedCompany.company_id, compareFromDate, compareToDate)
      : Promise.resolve([]);

    Promise.all([primary, comparison])
      .then(([resA, resB]) => {
        setData(resA || []);
        setCompareData(resB || []);
      })
      .catch(() => {
        setData([]);
        setCompareData([]);
      })
      .finally(() => setLoading(false));
  }, [isOpen, selectedCompany, fromDate, toDate, isCompareActive, compareFromDate, compareToDate]);

  if (!isOpen) return null;

  const dateRangeLabel = isCompareActive
    ? `PERIOD A: ${formatTallyDate(fromDate)} TO ${formatTallyDate(toDate)} | PERIOD B: ${formatTallyDate(compareFromDate)} TO ${formatTallyDate(compareToDate)}`
    : `${formatTallyDate(fromDate)} TO ${formatTallyDate(toDate)}`;

  // Compute Grand Totals for Period A
  const totalSalesA = data.reduce((sum, item) => sum + item.credit_sales, 0);
  const totalBalanceA = data.reduce((sum, item) => sum + item.closing_balance, 0);
  const daysInPeriodA = Math.round((new Date(toDate) - new Date(fromDate)) / (1000 * 60 * 60 * 24)) + 1;
  const groupPerformanceDaysA = totalSalesA > 0 ? (totalBalanceA / totalSalesA) * daysInPeriodA : 0.0;

  // Compute Grand Totals for Period B
  const totalSalesB = compareData.reduce((sum, item) => sum + item.credit_sales, 0);
  const totalBalanceB = compareData.reduce((sum, item) => sum + item.closing_balance, 0);
  const daysInPeriodB = isCompareActive ? Math.round((new Date(compareToDate) - new Date(compareFromDate)) / (1000 * 60 * 60 * 24)) + 1 : 1;
  const groupPerformanceDaysB = totalSalesB > 0 ? (totalBalanceB / totalSalesB) * daysInPeriodB : 0.0;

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

  const handleLedgerClick = (ledgerName) => {
    onDrillLedger(ledgerName);
  };

  const findCompareLedger = (name) => {
    return compareData.find((item) => item.name === name);
  };

  return (
    <div className="fixed top-0 left-[88px] right-0 bottom-0 bg-[#f8fafc] z-[60] flex justify-center overflow-y-auto pt-6 pb-8" onClick={onClose}>
      <div className="w-full max-w-[1600px] bg-white min-h-[calc(100vh-120px)] h-fit mx-6 rounded-lg border border-[#e3e8ee] shadow-lg py-6 px-8 flex flex-col" onClick={(e) => e.stopPropagation()}>
        
        {/* Header Block */}
        <div className="flex items-center justify-between mb-6 border-b border-[#e3e8ee] pb-4 select-none">
          <div className="flex items-center gap-4">
            <button className="w-8 h-8 rounded-full border border-[#e3e8ee] bg-white text-tally-slate cursor-pointer flex items-center justify-center text-base transition-all duration-150 ease-in-out hover:bg-[#f6f9fc] hover:border-primary-soft" onClick={onClose}>
              ←
            </button>
            <div>
              <span className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.5px] mb-0.5 block">
                {selectedCompany?.name || 'Company'} / SUNDRY DEBTORS
              </span>
              <h2 className="text-base font-semibold tracking-[0.5px] uppercase text-[#0d253d] flex items-center gap-2">
                Group Payment Performance
                {isCompareActive && (
                  <span className="text-[10px] font-bold text-slate-500 uppercase bg-slate-100 border border-slate-300 px-2 py-0.5 rounded normal-case font-sans tracking-normal ml-2">
                    Comparison Mode Active
                  </span>
                )}
              </h2>
            </div>
          </div>
          <div className="font-sans text-xs font-semibold tracking-[0.5px] text-tally-muted tabular-nums max-w-[50%] text-right leading-relaxed">
            {dateRangeLabel}
          </div>
        </div>

        {loading ? (
          <div className="mt-6">
            {[1, 2, 3, 4, 5].map((i) => (
              <div key={i} className="animate-pulse bg-[#e2e8f0] h-4 rounded mt-2" style={{ width: `${70 + i * 5}%` }} />
            ))}
          </div>
        ) : (
          <div className="w-full overflow-x-auto select-none">
            <table className={isCompareActive ? "table-fixed w-full border-collapse min-w-[1100px]" : "w-full border-collapse"}>
              <thead>
                {isCompareActive ? (
                  <>
                    <tr className="select-none">
                      <th rowSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/60 text-left align-middle w-[25%]">Particulars</th>
                      <th colSpan={3} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-2 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/60 text-center w-[27%]">Formula (Days)</th>
                      <th colSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-2 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/60 text-center w-[24%]">Closing Balance</th>
                      <th colSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-2 border-b border-[#e3e8ee] text-center w-[24%]">Credit Sales</th>
                    </tr>
                    <tr className="select-none">
                      <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 px-2 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/30 text-right">Period A</th>
                      <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 px-2 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/30 text-right">Period B</th>
                      <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 px-2 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/60 text-right">Var %</th>
                      <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 px-2 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/30 text-right">Period A</th>
                      <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 px-2 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/60 text-right">Period B</th>
                      <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 px-2 border-b border-[#e3e8ee] border-r border-[#e3e8ee]/30 text-right">Period A</th>
                      <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 px-2 border-b border-[#e3e8ee] text-right">Period B</th>
                    </tr>
                  </>
                ) : (
                  <>
                    <tr className="select-none">
                      <th rowSpan={2} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-left align-middle">Particulars</th>
                      <th colSpan={3} className="text-xxs font-semibold text-tally-muted uppercase tracking-[0.8px] p-3 border-b border-[#e3e8ee] text-center">Payment Performance</th>
                    </tr>
                    <tr className="select-none">
                      <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 border-b border-[#e3e8ee] text-right">Using Receivables Formula</th>
                      <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 border-b border-[#e3e8ee] text-right">Closing Balance</th>
                      <th className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.8px] py-2 border-b border-[#e3e8ee] text-right">Credit Sales</th>
                    </tr>
                  </>
                )}
              </thead>
              <tbody>
                {data.map((item, i) => {
                  const compItem = findCompareLedger(item.name);
                  const valB = compItem ? compItem.receivable_days : 0;
                  const varCell = getVariance(item.receivable_days, valB);

                  return (
                    <tr
                      key={i}
                      className="hover:bg-[#f6f9fc] transition-colors duration-100 ease-in-out cursor-default"
                    >
                      {/* Particulars (Ledger Name) */}
                      <td 
                        className="p-4 text-sm font-semibold border-b border-[#e3e8ee] text-tally-slate hover:text-primary-deep cursor-pointer hover:underline truncate border-r border-[#e3e8ee]/40"
                        title={item.name}
                        onClick={() => handleLedgerClick(item.name)}
                      >
                        {item.name}
                      </td>

                      {isCompareActive ? (
                        <>
                          {/* Formula Period A */}
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-[#475569] font-medium truncate border-r border-[#e3e8ee]/30">
                            {item.receivable_days !== null && item.receivable_days !== undefined ? `${item.receivable_days.toFixed(2)} days` : '—'}
                          </td>
                          {/* Formula Period B */}
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 font-medium truncate border-r border-[#e3e8ee]/30">
                            {compItem && compItem.receivable_days !== null && compItem.receivable_days !== undefined ? `${compItem.receivable_days.toFixed(2)} days` : '—'}
                          </td>
                          {/* Formula Variance */}
                          <td className={`p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] ${varCell.className} truncate border-r border-[#e3e8ee]/60`}>
                            {varCell.text}
                          </td>
                          {/* Balance Period A */}
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-[#0d253d] font-semibold truncate border-r border-[#e3e8ee]/30">
                            {formatTallyNumber(item.closing_balance)}
                          </td>
                          {/* Balance Period B */}
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 font-medium truncate border-r border-[#e3e8ee]/60">
                            {compItem ? formatTallyNumber(compItem.closing_balance) : '0.00'}
                          </td>
                          {/* Credit Sales Period A */}
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-emerald font-semibold truncate border-r border-[#e3e8ee]/30">
                            {formatTallyNumber(item.credit_sales)}
                          </td>
                          {/* Credit Sales Period B */}
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 font-medium truncate">
                            {compItem ? formatTallyNumber(compItem.credit_sales) : '0.00'}
                          </td>
                        </>
                      ) : (
                        <>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-[#475569] font-medium">
                            {item.receivable_days !== null && item.receivable_days !== undefined ? `${item.receivable_days.toFixed(2)} days` : '—'}
                          </td>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-[#0d253d] font-semibold">
                            {formatTallyNumber(item.closing_balance)}
                          </td>
                          <td className="p-4 text-sm border-b border-[#e3e8ee] text-right font-sans tabular-nums tracking-[-0.2px] text-tally-emerald font-semibold">
                            {formatTallyNumber(item.credit_sales)}
                          </td>
                        </>
                      )}
                    </tr>
                  );
                })}

                {data.length === 0 && (
                  <tr>
                    <td colSpan={isCompareActive ? 8 : 4} className="text-center text-tally-muted py-8 font-normal">
                      No payment performance data found for Sundry Debtors in this period.
                    </td>
                  </tr>
                )}

                {/* Grand Total Row */}
                <tr className="border-t-2 border-b-[3px] border-[#e3e8ee] font-semibold cursor-default bg-[#f6f9fc]">
                  <td className="p-4 text-sm text-tally-slate truncate border-r border-[#e3e8ee]/40">Performance for the Group</td>
                  {isCompareActive ? (
                    <>
                      <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-[#475569] truncate border-r border-[#e3e8ee]/30">
                        {groupPerformanceDaysA > 0 ? `${groupPerformanceDaysA.toFixed(2)} days` : '0.00 days'}
                      </td>
                      <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 truncate border-r border-[#e3e8ee]/30">
                        {groupPerformanceDaysB > 0 ? `${groupPerformanceDaysB.toFixed(2)} days` : '0.00 days'}
                      </td>
                      <td className={`p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] ${getVariance(groupPerformanceDaysA, groupPerformanceDaysB).className} truncate border-r border-[#e3e8ee]/60`}>
                        {getVariance(groupPerformanceDaysA, groupPerformanceDaysB).text}
                      </td>
                      <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-[#0d253d] truncate border-r border-[#e3e8ee]/30">
                        {formatTallyNumber(totalBalanceA)}
                      </td>
                      <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 truncate border-r border-[#e3e8ee]/60">
                        {formatTallyNumber(totalBalanceB)}
                      </td>
                      <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-tally-emerald truncate border-r border-[#e3e8ee]/30">
                        {formatTallyNumber(totalSalesA)}
                      </td>
                      <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-sky-600 truncate">
                        {formatTallyNumber(totalSalesB)}
                      </td>
                    </>
                  ) : (
                    <>
                      <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-[#475569]">
                        {groupPerformanceDaysA > 0 ? `${groupPerformanceDaysA.toFixed(2)} days` : '0.00 days'}
                      </td>
                      <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-[#0d253d]">
                        {formatTallyNumber(totalBalanceA)}
                      </td>
                      <td className="p-4 text-sm text-right font-sans tabular-nums tracking-[-0.2px] text-tally-emerald">
                        {formatTallyNumber(totalSalesA)}
                      </td>
                    </>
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
