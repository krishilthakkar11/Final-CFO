import { useState, useEffect } from 'react';
import { useDashboard } from '../hooks/useDashboardData';
import * as api from '../services/api';

/**
 * Format numbers with Indian formatting (2 decimal places)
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

export default function ProfitLossModal({ isOpen, onClose, onDrillGroup, onDrillLedger }) {
  const { 
    selectedCompany, 
    fromDate, 
    toDate,
    isCompareActive,
    compareFromDate,
    compareToDate
  } = useDashboard();
  
  const [data, setData] = useState(null);
  const [compareData, setCompareData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [expanded, setExpanded] = useState({});

  useEffect(() => {
    if (!isOpen || !selectedCompany) {
      setData(null);
      setCompareData(null);
      setExpanded({});
      return;
    }
    setLoading(true);
    setData(null);
    setCompareData(null);
    setExpanded({});

    const primaryPromise = api.fetchProfitLossBreakdown(selectedCompany.company_id, fromDate, toDate);
    const comparisonPromise = isCompareActive
      ? api.fetchProfitLossBreakdown(selectedCompany.company_id, compareFromDate, compareToDate)
      : Promise.resolve(null);

    Promise.all([primaryPromise, comparisonPromise])
      .then(([resPrimary, resCompare]) => {
        setData(resPrimary);
        setCompareData(resCompare);
      })
      .catch(() => {
        setData(null);
        setCompareData(null);
      })
      .finally(() => setLoading(false));
  }, [isOpen, selectedCompany, fromDate, toDate, isCompareActive, compareFromDate, compareToDate]);

  if (!isOpen) return null;

  const dateRangeLabel = isCompareActive
    ? `PERIOD A: ${formatTallyDate(fromDate)} TO ${formatTallyDate(toDate)} | PERIOD B: ${formatTallyDate(compareFromDate)} TO ${formatTallyDate(compareToDate)}`
    : `${formatTallyDate(fromDate)} TO ${formatTallyDate(toDate)}`;

  const toggleExpand = (name) => {
    setExpanded((prev) => ({ ...prev, [name]: !prev[name] }));
  };

  const handleItemClick = (item) => {
    if (item.is_group) {
      onDrillGroup(item.name);
    } else {
      if (onDrillLedger) {
        onDrillLedger(item.name);
      } else {
        onDrillGroup(item.name);
      }
    }
  };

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

  // Calculations for Balancing Totals
  let tradingLeftTotal = 0;
  let tradingRightTotal = 0;
  let plLeftTotal = 0;
  let plRightTotal = 0;

  // Comparison Calculations
  let compTradingLeftTotal = 0;
  let compTradingRightTotal = 0;
  let compPlLeftTotal = 0;
  let compPlRightTotal = 0;

  if (data) {
    const openingStock = data.opening_stock.total_value;
    const purchaseAccounts = data.purchase_accounts.total_value;
    const directExpenses = data.direct_expenses.total_value;
    const salesAccounts = data.sales_accounts.total_value;
    const closingStock = data.closing_stock.total_value;
    const grossProfit = data.gross_profit;
    const indirectExpenses = data.indirect_expenses.total_value;
    const indirectIncomes = data.indirect_incomes.total_value;
    const netProfit = data.net_profit;

    tradingLeftTotal = openingStock + purchaseAccounts + directExpenses + (grossProfit >= 0 ? grossProfit : 0);
    tradingRightTotal = salesAccounts + closingStock + (grossProfit < 0 ? Math.abs(grossProfit) : 0);
    plLeftTotal = (grossProfit < 0 ? Math.abs(grossProfit) : 0) + indirectExpenses + (netProfit >= 0 ? netProfit : 0);
    plRightTotal = (grossProfit >= 0 ? grossProfit : 0) + indirectIncomes + (netProfit < 0 ? Math.abs(netProfit) : 0);

    if (isCompareActive && compareData) {
      const cOpeningStock = compareData.opening_stock.total_value;
      const cPurchaseAccounts = compareData.purchase_accounts.total_value;
      const cDirectExpenses = compareData.direct_expenses.total_value;
      const cSalesAccounts = compareData.sales_accounts.total_value;
      const cClosingStock = compareData.closing_stock.total_value;
      const cGrossProfit = compareData.gross_profit;
      const cIndirectExpenses = compareData.indirect_expenses.total_value;
      const cIndirectIncomes = compareData.indirect_incomes.total_value;
      const cNetProfit = compareData.net_profit;

      compTradingLeftTotal = cOpeningStock + cPurchaseAccounts + cDirectExpenses + (cGrossProfit >= 0 ? cGrossProfit : 0);
      compTradingRightTotal = cSalesAccounts + cClosingStock + (cGrossProfit < 0 ? Math.abs(cGrossProfit) : 0);
      compPlLeftTotal = (cGrossProfit < 0 ? Math.abs(cGrossProfit) : 0) + cIndirectExpenses + (cNetProfit >= 0 ? cNetProfit : 0);
      compPlRightTotal = (cGrossProfit >= 0 ? cGrossProfit : 0) + cIndirectIncomes + (cNetProfit < 0 ? Math.abs(cNetProfit) : 0);
    }
  }

  const renderSection = (group, displayName) => {
    const isExpanded = !!expanded[group.name];
    const hasChildren = group.entries.length > 0;

    // Find matching comparison group if active
    let compareGroup = null;
    if (isCompareActive && compareData) {
      const matchKeys = [
        'opening_stock', 'closing_stock', 'purchase_accounts',
        'sales_accounts', 'direct_expenses', 'direct_incomes',
        'indirect_expenses', 'indirect_incomes'
      ];
      for (const k of matchKeys) {
        if (compareData[k] && compareData[k].name === group.name) {
          compareGroup = compareData[k];
          break;
        }
      }
    }

    const valA = group.total_value;
    const valB = compareGroup ? compareGroup.total_value : 0;
    const varCell = getVariance(valA, valB);

    return (
      <div className="mb-1 select-none">
        <div 
          className={`grid grid-cols-12 py-2 px-2 text-sm font-semibold rounded cursor-pointer transition-colors duration-200 ${
            hasChildren ? 'hover:bg-[#f1f5f9]' : ''
          } text-[#0d253d]`}
          onClick={() => {
            if (hasChildren) toggleExpand(group.name);
            onDrillGroup(group.name);
          }}
        >
          <span className={`${isCompareActive ? 'col-span-4 border-r border-[#e3e8ee]/60 pr-2' : 'col-span-8'} flex items-center gap-1.5 min-w-0`}>
            {hasChildren && (
              <span 
                className="text-xxs text-tally-muted transition-transform duration-100 shrink-0 p-1 hover:text-indigo-600" 
                style={{ transform: isExpanded ? 'rotate(90deg)' : 'rotate(0deg)' }}
                onClick={(e) => {
                  e.stopPropagation();
                  toggleExpand(group.name);
                }}
              >
                ▶
              </span>
            )}
            <span className="truncate hover:text-indigo-600 hover:underline" title={displayName || group.name}>
              {displayName || group.name}
            </span>
          </span>
          {isCompareActive ? (
            <>
              <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums whitespace-nowrap overflow-hidden text-ellipsis border-r border-[#e3e8ee]/60 pr-2">{formatTallyNumber(valA)}</span>
              <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums text-sky-600 whitespace-nowrap overflow-hidden text-ellipsis border-r border-[#e3e8ee]/60 pr-2">{formatTallyNumber(valB)}</span>
              <span className={`col-span-2 text-right font-sans text-xs sm:text-sm tabular-nums ${varCell.className} whitespace-nowrap overflow-hidden text-ellipsis`}>{varCell.text}</span>
            </>
          ) : (
            <span className="col-span-4 text-right font-sans tabular-nums truncate">
              {formatTallyNumber(valA)}
            </span>
          )}
        </div>

        {isExpanded && (
          <div className="pl-6 border-l border-dashed border-[#e3e8ee] ml-3.5 my-1">
            {group.entries.map((entry, idx) => {
              // Find matching entry balance in comparison list
              let entryValB = 0;
              if (isCompareActive && compareGroup) {
                const match = compareGroup.entries.find((e) => e.name === entry.name);
                if (match) entryValB = match.closing_balance;
              }
              const entryVar = getVariance(entry.closing_balance, entryValB);

              return (
                <div 
                  key={idx}
                  className="grid grid-cols-12 py-1.5 px-2 text-xs text-tally-slate hover:bg-[#f8fafc] rounded cursor-pointer hover:underline"
                  onClick={() => handleItemClick({ name: entry.name, is_group: entry.is_group })}
                >
                  <span className={isCompareActive ? 'col-span-4 border-r border-[#e3e8ee]/30 pr-2 truncate' : 'col-span-8'}>{entry.name}</span>
                  {isCompareActive ? (
                    <>
                      <span className="col-span-3 text-right font-sans tabular-nums whitespace-nowrap overflow-hidden text-ellipsis border-r border-[#e3e8ee]/30 pr-2">{formatTallyNumber(entry.closing_balance)}</span>
                      <span className="col-span-3 text-right font-sans tabular-nums text-sky-600 whitespace-nowrap overflow-hidden text-ellipsis border-r border-[#e3e8ee]/30 pr-2">{formatTallyNumber(entryValB)}</span>
                      <span className={`col-span-2 text-right font-sans tabular-nums ${entryVar.className} whitespace-nowrap overflow-hidden text-ellipsis`}>{entryVar.text}</span>
                    </>
                  ) : (
                    <span className="col-span-4 text-right font-sans tabular-nums">{formatTallyNumber(entry.closing_balance)}</span>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="fixed top-0 left-[88px] right-0 bottom-0 bg-[#f8fafc] z-40 flex justify-center overflow-y-auto pt-16 pb-8" onClick={onClose}>
      <div className="w-full max-w-[1600px] bg-white min-h-[calc(100vh-120px)] h-fit mx-6 rounded-lg border border-[#e3e8ee] shadow-lg py-6 px-8 flex flex-col" onClick={(e) => e.stopPropagation()}>
        
        {/* Header Block */}
        <div className="flex items-center justify-between mb-6 border-b border-[#e3e8ee] pb-4 select-none">
          <div className="flex items-center gap-4">
            <button className="w-8 h-8 rounded-full border border-[#e3e8ee] bg-white text-tally-slate cursor-pointer flex items-center justify-center text-base transition-all duration-150 ease-in-out hover:bg-[#f6f9fc] hover:border-primary-soft" onClick={onClose}>
              ←
            </button>
            <div>
              <span className="text-[10px] font-semibold text-tally-muted uppercase tracking-[0.5px] mb-0.5 block">
                {selectedCompany?.name || 'Company'} / REPORT
              </span>
              <h2 className="text-base font-semibold tracking-[0.5px] uppercase text-[#0d253d] flex items-center gap-2">
                Profit & Loss A/c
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
              <div key={i} className="animate-pulse bg-[#e2e8f0] h-4 rounded mt-2" style={{ width: `${85 - i * 5}%` }} />
            ))}
          </div>
        ) : data ? (
          <div className="flex flex-col border border-[#e3e8ee] rounded-lg overflow-x-auto bg-[#f8fafc]">
            <div className={`flex flex-col ${isCompareActive ? 'min-w-[1350px]' : 'min-w-[1000px]'} bg-white`}>
              
              {/* ================= SECTION 1: TRADING ACCOUNT ================= */}
              <div className="grid grid-cols-2 divide-x divide-[#e3e8ee] border-b border-[#e3e8ee]">
                
                {/* Left Side: Trading Debits */}
                <div className="flex flex-col bg-white">
                  <div className="grid grid-cols-12 bg-[#f1f5f9] px-4 py-2 border-b border-[#e3e8ee] select-none text-xxs font-bold text-tally-muted uppercase tracking-[0.8px]">
                    <div className={isCompareActive ? 'col-span-4 border-r border-slate-300 pr-2' : 'col-span-8'}>Particulars (Debit / Expenses)</div>
                    {isCompareActive ? (
                      <>
                        <div className="col-span-3 text-right border-r border-slate-300 pr-2">Period A</div>
                        <div className="col-span-3 text-right border-r border-slate-300 pr-2">Period B</div>
                        <div className="col-span-2 text-right">Var %</div>
                      </>
                    ) : (
                      <div className="col-span-4 text-right">Amount</div>
                    )}
                  </div>
                  <div className="px-4 py-3 flex flex-col gap-1 min-h-[160px] pb-6">
                    {renderSection(data.opening_stock, "Opening Stock")}
                    {renderSection(data.purchase_accounts)}
                    {renderSection(data.direct_expenses)}

                    {/* Gross Profit c/o */}
                    {data.gross_profit >= 0 && (
                      <div className="grid grid-cols-12 py-2 px-2 text-sm font-semibold rounded text-tally-emerald select-none mt-auto">
                        <span className={isCompareActive ? 'col-span-4 border-r border-slate-100/60 pr-2' : 'col-span-8'}>Gross Profit c/o</span>
                        {isCompareActive ? (
                          <>
                            <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums whitespace-nowrap overflow-hidden text-ellipsis border-r border-slate-100/60 pr-2">{formatTallyNumber(data.gross_profit)}</span>
                            <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums text-sky-600 whitespace-nowrap overflow-hidden text-ellipsis border-r border-slate-100/60 pr-2">
                              {compareData ? formatTallyNumber(compareData.gross_profit >= 0 ? compareData.gross_profit : 0) : '0.00'}
                            </span>
                            <span className={`col-span-2 text-right font-sans text-xs sm:text-sm tabular-nums ${getVariance(data.gross_profit, compareData ? (compareData.gross_profit >= 0 ? compareData.gross_profit : 0) : 0).className} whitespace-nowrap overflow-hidden text-ellipsis`}>
                              {getVariance(data.gross_profit, compareData ? (compareData.gross_profit >= 0 ? compareData.gross_profit : 0) : 0).text}
                            </span>
                          </>
                        ) : (
                          <span className="col-span-4 text-right font-sans tabular-nums">{formatTallyNumber(data.gross_profit)}</span>
                        )}
                      </div>
                    )}
                  </div>
                </div>

                {/* Right Side: Trading Credits */}
                <div className="flex flex-col bg-white">
                  <div className="grid grid-cols-12 bg-[#f1f5f9] px-4 py-2 border-b border-[#e3e8ee] select-none text-xxs font-bold text-tally-muted uppercase tracking-[0.8px]">
                    <div className={isCompareActive ? 'col-span-4 border-r border-slate-300 pr-2' : 'col-span-8'}>Particulars (Credit / Incomes)</div>
                    {isCompareActive ? (
                      <>
                        <div className="col-span-3 text-right border-r border-slate-300 pr-2">Period A</div>
                        <div className="col-span-3 text-right border-r border-slate-300 pr-2">Period B</div>
                        <div className="col-span-2 text-right">Var %</div>
                      </>
                    ) : (
                      <div className="col-span-4 text-right">Amount</div>
                    )}
                  </div>
                  <div className="px-4 py-3 flex flex-col gap-1 min-h-[160px] pb-6">
                    {renderSection(data.sales_accounts)}
                    {renderSection(data.closing_stock, "Closing Stock")}

                    {/* Gross Loss c/o */}
                    {data.gross_profit < 0 && (
                      <div className="grid grid-cols-12 py-2 px-2 text-sm font-semibold rounded text-tally-rose select-none mt-auto">
                        <span className={isCompareActive ? 'col-span-4 border-r border-slate-100/60 pr-2' : 'col-span-8'}>Gross Loss c/o</span>
                        {isCompareActive ? (
                          <>
                            <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums whitespace-nowrap overflow-hidden text-ellipsis border-r border-slate-100/60 pr-2">{formatTallyNumber(data.gross_profit)}</span>
                            <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums text-sky-600 whitespace-nowrap overflow-hidden text-ellipsis border-r border-slate-100/60 pr-2">
                              {compareData ? formatTallyNumber(compareData.gross_profit < 0 ? compareData.gross_profit : 0) : '0.00'}
                            </span>
                            <span className={`col-span-2 text-right font-sans text-xs sm:text-sm tabular-nums ${getVariance(Math.abs(data.gross_profit), compareData ? (compareData.gross_profit < 0 ? Math.abs(compareData.gross_profit) : 0) : 0).className} whitespace-nowrap overflow-hidden text-ellipsis`}>
                              {getVariance(Math.abs(data.gross_profit), compareData ? (compareData.gross_profit < 0 ? Math.abs(compareData.gross_profit) : 0) : 0).text}
                            </span>
                          </>
                        ) : (
                          <span className="col-span-4 text-right font-sans tabular-nums">{formatTallyNumber(data.gross_profit)}</span>
                        )}
                      </div>
                    )}
                  </div>
                </div>

              </div>

              {/* ================= TRADING TOTALS ROW ================= */}
              <div className="grid grid-cols-2 divide-x divide-[#e3e8ee] border-b border-[#e3e8ee] bg-[#f8fafc]">
                
                {/* Left Trading Total */}
                <div className="grid grid-cols-12 px-4 py-2.5 font-bold text-sm text-[#0d253d] select-none">
                  <span className={isCompareActive ? 'col-span-4 border-r border-slate-300/40 pr-2' : 'col-span-8'}>Total</span>
                  {isCompareActive ? (
                    <>
                      <span className="col-span-3 text-right font-sans text-xs sm:text-sm border-r border-slate-300/40 pr-2 tabular-nums whitespace-nowrap overflow-hidden text-ellipsis">{formatTallyNumber(tradingLeftTotal)}</span>
                      <span className="col-span-3 text-right font-sans text-xs sm:text-sm text-sky-600 border-r border-slate-300/40 pr-2 tabular-nums whitespace-nowrap overflow-hidden text-ellipsis">{formatTallyNumber(compTradingLeftTotal)}</span>
                      <span className={`col-span-2 text-right font-sans text-xs sm:text-sm tabular-nums whitespace-nowrap overflow-hidden text-ellipsis ${getVariance(tradingLeftTotal, compTradingLeftTotal).className}`}>
                        {getVariance(tradingLeftTotal, compTradingLeftTotal).text}
                      </span>
                    </>
                  ) : (
                    <span className="col-span-4 text-right font-sans tabular-nums">{formatTallyNumber(tradingLeftTotal)}</span>
                  )}
                </div>

                {/* Right Trading Total */}
                <div className="grid grid-cols-12 px-4 py-2.5 font-bold text-sm text-[#0d253d] select-none">
                  <span className={isCompareActive ? 'col-span-4 border-r border-slate-300/40 pr-2' : 'col-span-8'}>Total</span>
                  {isCompareActive ? (
                    <>
                      <span className="col-span-3 text-right font-sans text-xs sm:text-sm border-r border-slate-300/40 pr-2 tabular-nums whitespace-nowrap overflow-hidden text-ellipsis">{formatTallyNumber(tradingRightTotal)}</span>
                      <span className="col-span-3 text-right font-sans text-xs sm:text-sm text-sky-600 border-r border-slate-300/40 pr-2 tabular-nums whitespace-nowrap overflow-hidden text-ellipsis">{formatTallyNumber(compTradingRightTotal)}</span>
                      <span className={`col-span-2 text-right font-sans text-xs sm:text-sm tabular-nums whitespace-nowrap overflow-hidden text-ellipsis ${getVariance(tradingRightTotal, compTradingRightTotal).className}`}>
                        {getVariance(tradingRightTotal, compTradingRightTotal).text}
                      </span>
                    </>
                  ) : (
                    <span className="col-span-4 text-right font-sans tabular-nums">{formatTallyNumber(tradingRightTotal)}</span>
                  )}
                </div>

              </div>

              {/* ================= SECTION 2: PROFIT & LOSS ACCOUNT ================= */}
              <div className="grid grid-cols-2 divide-x divide-[#e3e8ee] border-b border-[#e3e8ee]">
                
                {/* Left Side: P&L Expenses */}
                <div className="flex flex-col bg-white">
                  <div className="px-4 py-3 flex flex-col gap-1 min-h-[160px] pb-6">
                    {/* Gross Loss b/f */}
                    {data.gross_profit < 0 && (
                      <div className="grid grid-cols-12 py-2 px-2 text-sm font-semibold rounded text-tally-rose select-none">
                        <span className={isCompareActive ? 'col-span-4 border-r border-slate-100/60 pr-2' : 'col-span-8'}>Gross Loss b/f</span>
                        {isCompareActive ? (
                          <>
                            <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums whitespace-nowrap overflow-hidden text-ellipsis border-r border-slate-100/60 pr-2">{formatTallyNumber(data.gross_profit)}</span>
                            <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums text-sky-600 whitespace-nowrap overflow-hidden text-ellipsis border-r border-slate-100/60 pr-2">
                              {compareData ? formatTallyNumber(compareData.gross_profit < 0 ? compareData.gross_profit : 0) : '0.00'}
                            </span>
                            <span className={`col-span-2 text-right font-sans text-xs sm:text-sm tabular-nums ${getVariance(Math.abs(data.gross_profit), compareData ? (compareData.gross_profit < 0 ? Math.abs(compareData.gross_profit) : 0) : 0).className} whitespace-nowrap overflow-hidden text-ellipsis`}>
                              {getVariance(Math.abs(data.gross_profit), compareData ? (compareData.gross_profit < 0 ? Math.abs(compareData.gross_profit) : 0) : 0).text}
                            </span>
                          </>
                        ) : (
                          <span className="col-span-4 text-right font-sans tabular-nums">{formatTallyNumber(data.gross_profit)}</span>
                        )}
                      </div>
                    )}

                    {renderSection(data.indirect_expenses)}

                    {/* Nett Profit */}
                    {data.net_profit >= 0 && (
                      <div className="grid grid-cols-12 py-2 px-2 text-sm font-bold rounded text-tally-emerald select-none mt-auto">
                        <span className={isCompareActive ? 'col-span-4 border-r border-slate-100/60 pr-2' : 'col-span-8'}>Nett Profit</span>
                        {isCompareActive ? (
                          <>
                            <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums whitespace-nowrap overflow-hidden text-ellipsis border-r border-slate-100/60 pr-2">{formatTallyNumber(data.net_profit)}</span>
                            <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums text-sky-600 whitespace-nowrap overflow-hidden text-ellipsis border-r border-slate-100/60 pr-2">
                              {compareData ? formatTallyNumber(compareData.net_profit >= 0 ? compareData.net_profit : 0) : '0.00'}
                            </span>
                            <span className={`col-span-2 text-right font-sans text-xs sm:text-sm tabular-nums ${getVariance(data.net_profit, compareData ? (compareData.net_profit >= 0 ? compareData.net_profit : 0) : 0).className} whitespace-nowrap overflow-hidden text-ellipsis`}>
                              {getVariance(data.net_profit, compareData ? (compareData.net_profit >= 0 ? compareData.net_profit : 0) : 0).text}
                            </span>
                          </>
                        ) : (
                          <span className="col-span-4 text-right font-sans tabular-nums">{formatTallyNumber(data.net_profit)}</span>
                        )}
                      </div>
                    )}
                  </div>
                </div>

                {/* Right Side: P&L Incomes */}
                <div className="flex flex-col bg-white">
                  <div className="px-4 py-3 flex flex-col gap-1 min-h-[160px] pb-6">
                    {/* Gross Profit b/f */}
                    {data.gross_profit >= 0 && (
                      <div className="grid grid-cols-12 py-2 px-2 text-sm font-semibold rounded text-tally-emerald select-none">
                        <span className={isCompareActive ? 'col-span-4 border-r border-slate-100/60 pr-2' : 'col-span-8'}>Gross Profit b/f</span>
                        {isCompareActive ? (
                          <>
                            <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums whitespace-nowrap overflow-hidden text-ellipsis border-r border-slate-100/60 pr-2">{formatTallyNumber(data.gross_profit)}</span>
                            <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums text-sky-600 whitespace-nowrap overflow-hidden text-ellipsis border-r border-slate-100/60 pr-2">
                              {compareData ? formatTallyNumber(compareData.gross_profit >= 0 ? compareData.gross_profit : 0) : '0.00'}
                            </span>
                            <span className={`col-span-2 text-right font-sans text-xs sm:text-sm tabular-nums ${getVariance(data.gross_profit, compareData ? (compareData.gross_profit >= 0 ? compareData.gross_profit : 0) : 0).className} whitespace-nowrap overflow-hidden text-ellipsis`}>
                              {getVariance(data.gross_profit, compareData ? (compareData.gross_profit >= 0 ? compareData.gross_profit : 0) : 0).text}
                            </span>
                          </>
                        ) : (
                          <span className="col-span-4 text-right font-sans tabular-nums">{formatTallyNumber(data.gross_profit)}</span>
                        )}
                      </div>
                    )}

                    {renderSection(data.indirect_incomes)}

                    {/* Nett Loss */}
                    {data.net_profit < 0 && (
                      <div className="grid grid-cols-12 py-2 px-2 text-sm font-bold rounded text-tally-rose select-none mt-auto">
                        <span className={isCompareActive ? 'col-span-4 border-r border-slate-100/60 pr-2' : 'col-span-8'}>Nett Loss</span>
                        {isCompareActive ? (
                          <>
                            <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums whitespace-nowrap overflow-hidden text-ellipsis border-r border-slate-100/60 pr-2">{formatTallyNumber(data.net_profit)}</span>
                            <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums text-sky-600 whitespace-nowrap overflow-hidden text-ellipsis border-r border-slate-100/60 pr-2">
                              {compareData ? formatTallyNumber(compareData.net_profit < 0 ? compareData.net_profit : 0) : '0.00'}
                            </span>
                            <span className={`col-span-2 text-right font-sans text-xs sm:text-sm tabular-nums ${getVariance(Math.abs(data.net_profit), compareData ? (compareData.net_profit < 0 ? Math.abs(compareData.net_profit) : 0) : 0).className} whitespace-nowrap overflow-hidden text-ellipsis`}>
                              {getVariance(Math.abs(data.net_profit), compareData ? (compareData.net_profit < 0 ? Math.abs(compareData.net_profit) : 0) : 0).text}
                            </span>
                          </>
                        ) : (
                          <span className="col-span-4 text-right font-sans tabular-nums">{formatTallyNumber(data.net_profit)}</span>
                        )}
                      </div>
                    )}
                  </div>
                </div>

              </div>

              {/* ================= P&L TOTALS ROW ================= */}
              <div className="grid grid-cols-2 divide-x divide-[#e3e8ee] bg-[#f1f5f9] rounded-b-lg">
                
                {/* Left P&L Total */}
                <div className="grid grid-cols-12 px-4 py-2.5 font-bold text-sm text-[#0d253d] select-none">
                  <span className={isCompareActive ? 'col-span-4 border-r border-slate-300/40 pr-2' : 'col-span-8'}>Total</span>
                  {isCompareActive ? (
                    <>
                      <span className="col-span-3 text-right font-sans text-xs sm:text-sm border-b-4 border-double border-[#0d253d] border-r border-slate-300/40 pr-2 pb-0.5 tabular-nums whitespace-nowrap overflow-hidden text-ellipsis">{formatTallyNumber(plLeftTotal)}</span>
                      <span className="col-span-3 text-right font-sans text-xs sm:text-sm text-sky-600 border-r border-slate-300/40 pr-2 pb-0.5 tabular-nums whitespace-nowrap overflow-hidden text-ellipsis">{formatTallyNumber(compPlLeftTotal)}</span>
                      <span className={`col-span-2 text-right font-sans text-xs sm:text-sm border-b-4 border-double border-[#0d253d] pb-0.5 tabular-nums whitespace-nowrap overflow-hidden text-ellipsis ${getVariance(plLeftTotal, compPlLeftTotal).className}`}>
                        {getVariance(plLeftTotal, compPlLeftTotal).text}
                      </span>
                    </>
                  ) : (
                    <span className="col-span-4 text-right font-sans border-b-4 border-double border-[#0d253d] pb-0.5 tabular-nums">{formatTallyNumber(plLeftTotal)}</span>
                  )}
                </div>

                {/* Right P&L Total */}
                <div className="grid grid-cols-12 px-4 py-2.5 font-bold text-sm text-[#0d253d] select-none">
                  <span className={isCompareActive ? 'col-span-4 border-r border-slate-300/40 pr-2' : 'col-span-8'}>Total</span>
                  {isCompareActive ? (
                    <>
                      <span className="col-span-3 text-right font-sans text-xs sm:text-sm border-b-4 border-double border-[#0d253d] border-r border-slate-300/40 pr-2 pb-0.5 tabular-nums whitespace-nowrap overflow-hidden text-ellipsis">{formatTallyNumber(plRightTotal)}</span>
                      <span className="col-span-3 text-right font-sans text-xs sm:text-sm text-sky-600 border-r border-slate-300/40 pr-2 pb-0.5 tabular-nums whitespace-nowrap overflow-hidden text-ellipsis">{formatTallyNumber(compPlRightTotal)}</span>
                      <span className={`col-span-2 text-right font-sans text-xs sm:text-sm border-b-4 border-double border-[#0d253d] pb-0.5 tabular-nums whitespace-nowrap overflow-hidden text-ellipsis ${getVariance(plRightTotal, compPlRightTotal).className}`}>
                        {getVariance(plRightTotal, compPlRightTotal).text}
                      </span>
                    </>
                  ) : (
                    <span className="col-span-4 text-right font-sans border-b-4 border-double border-[#0d253d] pb-0.5 tabular-nums">{formatTallyNumber(plRightTotal)}</span>
                  )}
                </div>

              </div>

            </div>
          </div>
        ) : (
          <div className="text-center text-tally-muted py-8 font-normal">
            No P&L details available.
          </div>
        )}

      </div>
    </div>
  );
}
