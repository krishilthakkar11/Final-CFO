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

export default function BalanceSheetModal({ isOpen, onClose, onDrillGroup, onDrillLedger }) {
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

    const primaryPromise = api.fetchBalanceSheet(selectedCompany.company_id, fromDate, toDate);
    const comparisonPromise = isCompareActive
      ? api.fetchBalanceSheet(selectedCompany.company_id, compareFromDate, compareToDate)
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
    ? `PERIOD A: AS AT ${formatTallyDate(toDate)} | PERIOD B: AS AT ${formatTallyDate(compareToDate)}`
    : `AS AT ${formatTallyDate(toDate)}`;

  const toggleExpand = (name) => {
    setExpanded((prev) => ({ ...prev, [name]: !prev[name] }));
  };

  const handleItemClick = (item) => {
    if (item.is_group) {
      onDrillGroup(item.name);
    } else {
      onDrillLedger(item.name);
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

  const sortActiveTop = (list, valKey = 'closing_balance') => {
    if (!list) return [];
    return [...list].sort((a, b) => {
      const valA = Math.abs(a[valKey] !== undefined ? a[valKey] : (a.total_value || 0));
      const valB = Math.abs(b[valKey] !== undefined ? b[valKey] : (b.total_value || 0));
      const hasA = valA > 0 ? 1 : 0;
      const hasB = valB > 0 ? 1 : 0;
      if (hasA !== hasB) return hasB - hasA;
      return (a.name || '').localeCompare(b.name || '');
    });
  };

  const renderSection = (section, isLiabilities = true) => {
    const isExpanded = !!expanded[section.name];
    const sortedEntries = sortActiveTop(section.entries, 'closing_balance');
    const hasChildren = sortedEntries.length > 0;

    // Find comparison matching section
    let compareSection = null;
    if (isCompareActive && compareData) {
      const matchSide = isLiabilities ? compareData.liabilities : compareData.assets;
      compareSection = matchSide.find((s) => s.name === section.name);
    }

    const valA = section.total_value;
    const valB = compareSection ? compareSection.total_value : 0;
    const varCell = getVariance(valA, valB);

    return (
      <div key={section.name} className="mb-1">
        {/* Group Header */}
        <div 
          className={`grid grid-cols-12 py-2 px-2 text-sm font-semibold rounded cursor-pointer transition-colors duration-200 ${
            hasChildren ? 'hover:bg-[#f1f5f9]' : ''
          } text-[#0d253d]`}
          onClick={() => {
            if (hasChildren) toggleExpand(section.name);
            onDrillGroup(section.name);
          }}
        >
          <span className={`${isCompareActive ? 'col-span-4 border-r border-[#e3e8ee]/60 pr-2' : 'col-span-8'} flex items-center gap-1.5 min-w-0`}>
            {hasChildren && (
              <span 
                className="text-xxs text-tally-muted transition-transform duration-100 p-1 hover:text-indigo-600 shrink-0" 
                style={{ transform: isExpanded ? 'rotate(90deg)' : 'rotate(0deg)' }}
                onClick={(e) => {
                  e.stopPropagation();
                  toggleExpand(section.name);
                }}
              >
                ▶
              </span>
            )}
            <span className="truncate hover:text-indigo-600 hover:underline" title={section.name}>
              {section.name}
            </span>
          </span>
          {isCompareActive ? (
            <>
              <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums whitespace-nowrap overflow-hidden text-ellipsis border-r border-[#e3e8ee]/60 pr-2">{formatTallyNumber(valA)}</span>
              <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums text-sky-600 whitespace-nowrap overflow-hidden text-ellipsis border-r border-[#e3e8ee]/60 pr-2">{formatTallyNumber(valB)}</span>
              <span className={`col-span-2 text-right font-sans text-xs sm:text-sm tabular-nums ${varCell.className} whitespace-nowrap overflow-hidden text-ellipsis`}>{varCell.text}</span>
            </>
          ) : (
            <span className="col-span-4 text-right font-sans tabular-nums">
              {formatTallyNumber(valA)}
            </span>
          )}
        </div>

        {/* Sub-entries if expanded */}
        {isExpanded && (
          <div className="pl-6 border-l border-dashed border-[#e3e8ee] ml-3.5 my-1">
            {sortedEntries.map((entry, eIdx) => {
              let entryValB = 0;
              if (isCompareActive && compareSection) {
                const match = compareSection.entries.find((e) => e.name === entry.name);
                if (match) entryValB = match.closing_balance;
              }
              const entryVar = getVariance(entry.closing_balance, entryValB);

              return (
                <div 
                  key={eIdx}
                  className="grid grid-cols-12 py-1.5 px-2 text-xs text-tally-slate hover:bg-[#f8fafc] rounded cursor-pointer hover:underline"
                  onClick={() => handleItemClick(entry)}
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
                Balance Sheet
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
              <div key={i} className="animate-pulse bg-[#e2e8f0] h-4 rounded mt-2" style={{ width: `${80 - i * 4}%` }} />
            ))}
          </div>
        ) : data ? (
          <div className="flex flex-col flex-1 border border-[#e3e8ee] rounded-lg overflow-x-auto bg-[#f8fafc]">
            <div className={`grid grid-cols-2 divide-x divide-[#e3e8ee] flex-1 ${isCompareActive ? 'min-w-[1350px]' : 'min-w-[1000px]'}`}>
              
              {/* LIABILITIES SIDE */}
              <div className="flex flex-col bg-white">
                <div className="grid grid-cols-12 bg-[#f1f5f9] px-4 py-2 border-b border-[#e3e8ee] select-none text-xxs font-bold text-tally-muted uppercase tracking-[0.8px]">
                  <div className={isCompareActive ? 'col-span-4 border-r border-slate-300 pr-2' : 'col-span-8'}>Liabilities</div>
                  {isCompareActive ? (
                    <>
                      <div className="col-span-3 text-right border-r border-slate-300 pr-2">Period A</div>
                      <div className="col-span-3 text-right border-r border-slate-300 pr-2">Period B</div>
                      <div className="col-span-2 text-right">Var %</div>
                    </>
                  ) : (
                    <div className="col-span-4 text-right">Closing Balance</div>
                  )}
                </div>

                <div className="flex-1 px-4 py-3 flex flex-col gap-1 min-h-[300px]">
                  {sortActiveTop(data.liabilities, 'total_value').map((section) => renderSection(section, true))}

                  {/* Profit & Loss A/c row */}
                  <div>
                    <div 
                      className="grid grid-cols-12 py-2 px-2 text-sm font-semibold rounded cursor-pointer hover:bg-[#f1f5f9] text-[#0d253d]"
                      onClick={() => toggleExpand('Profit & Loss A/c')}
                    >
                      <span className={`${isCompareActive ? 'col-span-4 border-r border-[#e3e8ee]/60 pr-2' : 'col-span-8'} flex items-center gap-1.5 min-w-0`}>
                        <span className="text-xxs text-tally-muted transition-transform duration-100 shrink-0" style={{ transform: !!expanded['Profit & Loss A/c'] ? 'rotate(90deg)' : 'rotate(0deg)' }}>
                          ▶
                        </span>
                        Profit & Loss A/c
                      </span>
                      {isCompareActive ? (
                        <>
                          <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums whitespace-nowrap overflow-hidden text-ellipsis border-r border-[#e3e8ee]/60 pr-2">
                            {formatTallyNumber(data.pl_details.closing_balance)}
                          </span>
                          <span className="col-span-3 text-right font-sans text-xs sm:text-sm tabular-nums text-sky-600 whitespace-nowrap overflow-hidden text-ellipsis border-r border-[#e3e8ee]/60 pr-2">
                            {compareData ? formatTallyNumber(compareData.pl_details.closing_balance) : '0.00'}
                          </span>
                          <span className={`col-span-2 text-right font-sans text-xs sm:text-sm tabular-nums whitespace-nowrap overflow-hidden text-ellipsis ${getVariance(data.pl_details.closing_balance, compareData ? compareData.pl_details.closing_balance : 0).className}`}>
                            {getVariance(data.pl_details.closing_balance, compareData ? compareData.pl_details.closing_balance : 0).text}
                          </span>
                        </>
                      ) : (
                        <span className="col-span-4 text-right font-sans tabular-nums">
                          {formatTallyNumber(data.pl_details.closing_balance)}
                        </span>
                      )}
                    </div>

                    {!!expanded['Profit & Loss A/c'] && (
                      <div className="pl-6 border-l border-dashed border-[#e3e8ee] ml-3.5 my-1">
                        <div className="grid grid-cols-12 py-1.5 px-2 text-xs text-tally-slate">
                          <span className={isCompareActive ? 'col-span-4 border-r border-[#e3e8ee]/30 pr-2 truncate' : 'col-span-8'}>Opening Balance</span>
                          {isCompareActive ? (
                            <>
                              <span className="col-span-3 text-right font-sans tabular-nums whitespace-nowrap overflow-hidden text-ellipsis border-r border-[#e3e8ee]/30 pr-2">{formatTallyNumber(data.pl_details.opening_balance)}</span>
                              <span className="col-span-3 text-right font-sans tabular-nums text-sky-600 whitespace-nowrap overflow-hidden text-ellipsis border-r border-[#e3e8ee]/30 pr-2">{compareData ? formatTallyNumber(compareData.pl_details.opening_balance) : '0.00'}</span>
                              <span className={`col-span-2 text-right font-sans tabular-nums whitespace-nowrap overflow-hidden text-ellipsis ${getVariance(data.pl_details.opening_balance, compareData ? compareData.pl_details.opening_balance : 0).className}`}>
                                {getVariance(data.pl_details.opening_balance, compareData ? compareData.pl_details.opening_balance : 0).text}
                              </span>
                            </>
                          ) : (
                            <span className="col-span-4 text-right font-sans tabular-nums">{formatTallyNumber(data.pl_details.opening_balance)}</span>
                          )}
                        </div>
                        <div className="grid grid-cols-12 py-1.5 px-2 text-xs text-tally-slate font-medium bg-[#f8fafc]">
                          <span className={isCompareActive ? 'col-span-4 border-r border-[#e3e8ee]/30 pr-2 truncate' : 'col-span-8'}>Current Period (Net Profit)</span>
                          {isCompareActive ? (
                            <>
                              <span className="col-span-3 text-right font-sans tabular-nums text-tally-emerald whitespace-nowrap overflow-hidden text-ellipsis border-r border-[#e3e8ee]/30 pr-2">{formatTallyNumber(data.pl_details.current_period)}</span>
                              <span className="col-span-3 text-right font-sans tabular-nums text-sky-600 whitespace-nowrap overflow-hidden text-ellipsis border-r border-[#e3e8ee]/30 pr-2">{compareData ? formatTallyNumber(compareData.pl_details.current_period) : '0.00'}</span>
                              <span className={`col-span-2 text-right font-sans tabular-nums whitespace-nowrap overflow-hidden text-ellipsis ${getVariance(data.pl_details.current_period, compareData ? compareData.pl_details.current_period : 0).className}`}>
                                {getVariance(data.pl_details.current_period, compareData ? compareData.pl_details.current_period : 0).text}
                              </span>
                            </>
                          ) : (
                            <span className="col-span-4 text-right font-sans tabular-nums text-tally-emerald">{formatTallyNumber(data.pl_details.current_period)}</span>
                          )}
                        </div>
                        <div className="grid grid-cols-12 py-1.5 px-2 text-xs text-tally-slate">
                          <span className={isCompareActive ? 'col-span-4 border-r border-[#e3e8ee]/30 pr-2 truncate' : 'col-span-8'}>Less: Transferred</span>
                          {isCompareActive ? (
                            <>
                              <span className="col-span-3 text-right font-sans tabular-nums whitespace-nowrap overflow-hidden text-ellipsis border-r border-[#e3e8ee]/30 pr-2">{formatTallyNumber(data.pl_details.less_transferred)}</span>
                              <span className="col-span-3 text-right font-sans tabular-nums text-sky-600 whitespace-nowrap overflow-hidden text-ellipsis border-r border-[#e3e8ee]/30 pr-2">{compareData ? formatTallyNumber(compareData.pl_details.less_transferred) : '0.00'}</span>
                              <span className={`col-span-2 text-right font-sans tabular-nums whitespace-nowrap overflow-hidden text-ellipsis ${getVariance(data.pl_details.less_transferred, compareData ? compareData.pl_details.less_transferred : 0).className}`}>
                                {getVariance(data.pl_details.less_transferred, compareData ? compareData.pl_details.less_transferred : 0).text}
                              </span>
                            </>
                          ) : (
                            <span className="col-span-4 text-right font-sans tabular-nums">{formatTallyNumber(data.pl_details.less_transferred)}</span>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                </div>

                {/* Liabilities Total */}
                <div className="grid grid-cols-12 bg-[#f1f5f9] border-t border-[#e3e8ee] px-4 py-2.5 font-bold text-sm text-[#0d253d] select-none rounded-bl-lg">
                  <span className={isCompareActive ? 'col-span-4 border-r border-slate-300/40 pr-2' : 'col-span-8'}>Total</span>
                  {isCompareActive ? (
                    <>
                      <span className="col-span-3 text-right font-sans text-xs sm:text-sm border-b-4 border-double border-[#0d253d] border-r border-slate-300/40 pr-2 pb-0.5 tabular-nums whitespace-nowrap overflow-hidden text-ellipsis">{formatTallyNumber(data.total_liabilities)}</span>
                      <span className="col-span-3 text-right font-sans text-xs sm:text-sm text-sky-600 border-r border-slate-300/40 pr-2 pb-0.5 tabular-nums whitespace-nowrap overflow-hidden text-ellipsis">{compareData ? formatTallyNumber(compareData.total_liabilities) : '0.00'}</span>
                      <span className={`col-span-2 text-right font-sans text-xs sm:text-sm border-b-4 border-double border-[#0d253d] pb-0.5 tabular-nums whitespace-nowrap overflow-hidden text-ellipsis ${getVariance(data.total_liabilities, compareData ? compareData.total_liabilities : 0).className}`}>
                        {getVariance(data.total_liabilities, compareData ? compareData.total_liabilities : 0).text}
                      </span>
                    </>
                  ) : (
                    <span className="col-span-4 text-right font-sans border-b-4 border-double border-[#0d253d] pb-0.5 tabular-nums">{formatTallyNumber(data.total_liabilities)}</span>
                  )}
                </div>
              </div>

              {/* ASSETS SIDE */}
              <div className="flex flex-col bg-white">
                <div className="grid grid-cols-12 bg-[#f1f5f9] px-4 py-2 border-b border-[#e3e8ee] select-none text-xxs font-bold text-tally-muted uppercase tracking-[0.8px]">
                  <div className={isCompareActive ? 'col-span-4 border-r border-slate-300 pr-2' : 'col-span-8'}>Assets</div>
                  {isCompareActive ? (
                    <>
                      <div className="col-span-3 text-right border-r border-slate-300 pr-2">Period A</div>
                      <div className="col-span-3 text-right border-r border-slate-300 pr-2">Period B</div>
                      <div className="col-span-2 text-right">Var %</div>
                    </>
                  ) : (
                    <div className="col-span-4 text-right">Closing Balance</div>
                  )}
                </div>

                <div className="flex-1 px-4 py-3 flex flex-col gap-1 min-h-[300px]">
                  {sortActiveTop(data.assets, 'total_value').map((section) => renderSection(section, false))}
                </div>

                {/* Assets Total */}
                <div className="grid grid-cols-12 bg-[#f1f5f9] border-t border-[#e3e8ee] px-4 py-2.5 font-bold text-sm text-[#0d253d] select-none rounded-br-lg">
                  <span className={isCompareActive ? 'col-span-4 border-r border-slate-300/40 pr-2' : 'col-span-8'}>Total</span>
                  {isCompareActive ? (
                    <>
                      <span className="col-span-3 text-right font-sans text-xs sm:text-sm border-b-4 border-double border-[#0d253d] border-r border-slate-300/40 pr-2 pb-0.5 tabular-nums whitespace-nowrap overflow-hidden text-ellipsis">{formatTallyNumber(data.total_assets)}</span>
                      <span className="col-span-3 text-right font-sans text-xs sm:text-sm text-sky-600 border-r border-slate-300/40 pr-2 pb-0.5 tabular-nums whitespace-nowrap overflow-hidden text-ellipsis">{compareData ? formatTallyNumber(compareData.total_assets) : '0.00'}</span>
                      <span className={`col-span-2 text-right font-sans text-xs sm:text-sm border-b-4 border-double border-[#0d253d] pb-0.5 tabular-nums whitespace-nowrap overflow-hidden text-ellipsis ${getVariance(data.total_assets, compareData ? compareData.total_assets : 0).className}`}>
                        {getVariance(data.total_assets, compareData ? compareData.total_assets : 0).text}
                      </span>
                    </>
                  ) : (
                    <span className="col-span-4 text-right font-sans border-b-4 border-double border-[#0d253d] pb-0.5 tabular-nums">{formatTallyNumber(data.total_assets)}</span>
                  )}
                </div>
              </div>

            </div>
          </div>
        ) : (
          <div className="text-center text-tally-muted py-8 font-normal">
            No Balance Sheet data available for this company.
          </div>
        )}
      </div>
    </div>
  );
}
