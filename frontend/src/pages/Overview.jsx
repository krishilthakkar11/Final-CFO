import { useState } from 'react';
import { useDashboard, formatINR, formatDrCr, formatCrDr } from '../hooks/useDashboardData';
import MetricCard from '../components/MetricCard';
import TrendChart from '../components/TrendChart';
import CashFlowChart from '../components/CashFlowChart';
import DrillDownModal from '../components/DrillDownModal';
import CashFlowDrillDownModal from '../components/CashFlowDrillDownModal';
import ProfitLossModal from '../components/ProfitLossModal';
import ReceivablesPerformanceModal from '../components/ReceivablesPerformanceModal';
import BalanceSheetModal from '../components/BalanceSheetModal';

export default function Overview() {
  const {
    trading,
    cashFlow,
    assetsLiab,
    trends,
    ratios,
    loading,
    isRefreshing,
    error,
    isCompareActive,
    compareTrading,
    compareCashFlow,
    compareAssetsLiab,
    compareRatios,
  } = useDashboard();

  const [drillGroup, setDrillGroup] = useState(null);
  const [drillLedger, setDrillLedger] = useState(null);
  const [isCashFlowOpen, setIsCashFlowOpen] = useState(false);
  const [isPLOpen, setIsPLOpen] = useState(false);
  const [isReceivablesOpen, setIsReceivablesOpen] = useState(false);
  const [isBSOpen, setIsBSOpen] = useState(false);

  const getVarianceCell = (valA, valB) => {
    if (valB === 0 || valB === null || valB === undefined) {
      if (valA === 0 || valA === null || valA === undefined) {
        return { text: '—', className: 'text-slate-400 font-medium' };
      }
      const diff = valA;
      const sign = diff >= 0 ? '+' : '-';
      return {
        text: `${sign}${formatINR(Math.abs(diff), 0)} (New)`,
        className: diff >= 0 ? 'text-emerald-600 font-bold' : 'text-rose-600 font-bold'
      };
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

  const getCompareRow = (label, valA, valB, formatFn = formatINR, decimals = 2, action = null, group = null) => {
    if (!isCompareActive) {
      return {
        label,
        value: formatFn(valA, decimals),
        _action: action,
        _group: group
      };
    }

    const varCell = getVarianceCell(valA, valB || 0);
    return {
      label,
      values: [
        formatFn(valA, decimals),
        formatFn(valB || 0, decimals),
        varCell.text
      ],
      valueClasses: [
        'text-tally-slate font-medium',
        'text-sky-600 font-normal',
        varCell.className
      ],
      _action: action,
      _group: group
    };
  };

  const getCompareRatioRow = (label, key, suffix = '', action = null) => {
    if (!isCompareActive || !compareRatios) {
      const val = ratios ? ratios[key] : '—';
      return {
        label,
        value: suffix ? `${val} ${suffix}` : val,
        _action: action
      };
    }

    const valA = ratios ? ratios[key] : 0;
    const valB = compareRatios ? compareRatios[key] : 0;

    const parseNum = (v) => {
      if (typeof v === 'string') {
        const clean = v.split(':')[0].trim();
        return parseFloat(clean) || 0;
      }
      return parseFloat(v) || 0;
    };

    const numA = parseNum(valA);
    const numB = parseNum(valB);
    const varCell = getVarianceCell(numA, numB);

    return {
      label,
      values: [
        suffix ? `${valA} ${suffix}` : valA,
        suffix ? `${valB} ${suffix}` : valB,
        varCell.text
      ],
      valueClasses: [
        'text-tally-slate font-medium',
        'text-sky-600 font-normal',
        varCell.className
      ],
      _action: action
    };
  };

  if (error) {
    return (
      <div className="bg-white rounded-lg border border-red-200 shadow-[0_1px_3px_rgba(0,55,112,0.08)] p-12 text-center text-red-500">
        <p className="text-base font-medium">⚠ Failed to load dashboard data</p>
        <p className="text-xs text-tally-muted mt-2">{error}</p>
      </div>
    );
  }

  if (loading || !trading) {
    return (
      <div className="flex flex-col gap-6">
        {[1, 2, 3].map((row) => (
          <div key={row} className="grid grid-cols-4 gap-4">
            {[1, 2, 3, 4].map((col) => (
              <div key={col} className="bg-white rounded-lg border border-[#e3e8ee] p-6 shadow-[0_1px_3px_rgba(0,55,112,0.08)]">
                <div className="animate-pulse bg-[#e2e8f0] h-4 rounded w-3/5" />
                <div className="animate-pulse bg-[#e2e8f0] h-24 rounded mt-3" />
              </div>
            ))}
          </div>
        ))}
      </div>
    );
  }

  const row12GridClass = isCompareActive
    ? "grid grid-cols-1 lg:grid-cols-2 gap-6 min-w-0"
    : "grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4 min-w-0";

  const row3GridClass = isCompareActive
    ? "grid grid-cols-1 lg:grid-cols-2 gap-6 min-w-0"
    : "grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4 min-w-0";

  return (
    <>
      {/* Centered Floating Glass Loading Badge */}
      {isRefreshing && (
        <div className="fixed inset-0 pointer-events-none z-[100] flex items-center justify-center">
          <div className="bg-[#0d253d]/90 text-white px-5 py-2.5 rounded-full shadow-2xl backdrop-blur-md flex items-center gap-3 border border-slate-700/50 animate-pulse">
            <span className="w-2.5 h-2.5 rounded-full bg-sky-400 animate-ping" />
            <span className="text-xs font-semibold tracking-wide">Updating Period Data...</span>
          </div>
        </div>
      )}

      <div className={`flex flex-col gap-6 transition-all duration-300 ${isRefreshing ? 'opacity-40 blur-[0.5px] pointer-events-none' : 'opacity-100'}`}>
        {/* ============ ROW 1: Trend Charts ============ */}
        <div className={row12GridClass}>
          {/* Sales Trend */}
          <MetricCard title="Sales Trend" dotColor="indigo">
            {isCompareActive && compareTrading && (
              <div className="mb-3 bg-slate-50 border border-slate-200/60 p-2.5 rounded-lg select-none">
                <div className="flex justify-between items-baseline">
                  <span className="text-[10px] font-bold text-slate-500 uppercase">Period A Sales</span>
                  <span className="text-sm font-bold text-tally-slate font-sans tabular-nums">{formatINR(trading.sales_accounts)}</span>
                </div>
                <div className="flex justify-between items-baseline mt-1">
                  <span className="text-[10px] font-bold text-sky-600 uppercase">Period B Sales</span>
                  <span className="text-xs font-semibold text-sky-600 font-sans tabular-nums">{formatINR(compareTrading.sales_accounts)}</span>
                </div>
                <div className="flex justify-between items-baseline mt-1 pt-1 border-t border-dashed border-slate-200">
                  <span className="text-[10px] font-bold text-slate-500 uppercase">Variance</span>
                  {(() => {
                    const varCell = getVarianceCell(trading.sales_accounts, compareTrading.sales_accounts);
                    return <span className={`text-xs font-bold font-sans tabular-nums ${varCell.className}`}>{varCell.text}</span>;
                  })()}
                </div>
              </div>
            )}
            <TrendChart data={trends} dataKey="sales" color="#1d4ed8" label="Net Transactions (Lakhs)" />
            <div className="text-center mt-2 select-none">
              <span className="text-xs text-tally-muted">● Net Transactions (Lakhs)</span>
            </div>
          </MetricCard>

          {/* Purchase Trend */}
          <MetricCard title="Purchase Trend" dotColor="ruby">
            {isCompareActive && compareTrading && (
              <div className="mb-3 bg-slate-50 border border-slate-200/60 p-2.5 rounded-lg select-none">
                <div className="flex justify-between items-baseline">
                  <span className="text-[10px] font-bold text-slate-500 uppercase">Period A Purchases</span>
                  <span className="text-sm font-bold text-tally-slate font-sans tabular-nums">{formatINR(trading.purchase_accounts)}</span>
                </div>
                <div className="flex justify-between items-baseline mt-1">
                  <span className="text-[10px] font-bold text-sky-600 uppercase">Period B Purchases</span>
                  <span className="text-xs font-semibold text-sky-600 font-sans tabular-nums">{formatINR(compareTrading.purchase_accounts)}</span>
                </div>
                <div className="flex justify-between items-baseline mt-1 pt-1 border-t border-dashed border-slate-200">
                  <span className="text-[10px] font-bold text-slate-500 uppercase">Variance</span>
                  {(() => {
                    const varCell = getVarianceCell(trading.purchase_accounts, compareTrading.purchase_accounts);
                    return <span className={`text-xs font-bold font-sans tabular-nums ${varCell.className}`}>{varCell.text}</span>;
                  })()}
                </div>
              </div>
            )}
            <TrendChart data={trends} dataKey="purchase" color="#ea2261" label="Net Transactions (Lakhs)" />
            <div className="text-center mt-2 select-none">
              <span className="text-xs text-tally-muted">● Net Transactions (Lakhs)</span>
            </div>
          </MetricCard>

          {/* Cash In/Out Flow */}
          <MetricCard title="Cash In/Out Flow" dotColor="success" onClick={() => setIsCashFlowOpen(true)}>
            {isCompareActive ? (
              <div className="flex flex-col gap-2 py-1 select-none">
                <table className="table-fixed w-full border-collapse">
                  <thead>
                    <tr>
                      <th className="text-xs font-normal text-tally-muted text-left pb-2 px-2 w-[35%] border-b border-[#cbd5e1]">Flow Type</th>
                      <th className="text-xs font-normal text-tally-muted text-right pb-2 px-2 w-[25%] border-l border-r border-[#cbd5e1] border-b border-[#cbd5e1]">Period A</th>
                      <th className="text-xs font-normal text-tally-muted text-right pb-2 px-2 w-[25%] border-r border-[#cbd5e1] border-b border-[#cbd5e1]">Period B</th>
                      <th className="text-xs font-normal text-tally-muted text-right pb-2 px-2 w-[15%] border-b border-[#cbd5e1]">Var %</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(() => {
                      const flowRows = [
                        { label: 'Inflow', valA: cashFlow.inflow, valB: compareCashFlow?.inflow || 0, color: '#10b981' },
                        { label: 'Outflow', valA: cashFlow.outflow, valB: compareCashFlow?.outflow || 0, color: '#ef4444' },
                        { label: 'Net Flow', valA: cashFlow.net_flow, valB: compareCashFlow?.net_flow || 0, color: '#2563eb' }
                      ];
                      return flowRows.map((fr, idx) => {
                        const varCell = getVarianceCell(fr.valA, fr.valB);
                        return (
                          <tr key={idx} className="hover:bg-[#f6f9fc]">
                            <td className="py-2 px-2 border-b border-[#e2e8f0] text-sm text-tally-slate font-medium flex items-center gap-1.5 truncate" title={fr.label}>
                              <span className="w-1.5 h-1.5 rounded-full shrink-0" style={{ backgroundColor: fr.color }} />
                              <span className="truncate">{fr.label}</span>
                            </td>
                            <td className="py-2 px-2 border-b border-[#e2e8f0] text-right font-sans text-sm font-medium tabular-nums text-tally-slate border-l border-r border-[#cbd5e1] truncate" title={formatINR(fr.valA)}>{formatINR(fr.valA)}</td>
                            <td className="py-2 px-2 border-b border-[#e2e8f0] text-right font-sans text-sm font-medium tabular-nums text-sky-600 border-r border-[#cbd5e1] truncate" title={formatINR(fr.valB)}>{formatINR(fr.valB)}</td>
                            <td className={`py-2 px-2 border-b border-[#e2e8f0] text-right font-sans text-sm font-medium tabular-nums ${varCell.className} truncate`} title={varCell.text}>{varCell.text}</td>
                          </tr>
                        );
                      });
                    })()}
                  </tbody>
                </table>
              </div>
            ) : (
              <CashFlowChart
                inflow={cashFlow.inflow}
                outflow={cashFlow.outflow}
                net={cashFlow.net_flow}
              />
            )}
          </MetricCard>

          {/* Trading Details */}
          <MetricCard
            title="Trading Details"
            dotColor="warning"
            columns={isCompareActive ? ['Particulars', 'Period A', 'Period B', 'Variance'] : ['Particulars', 'Amount']}
            rows={[
              getCompareRow('Net Profit/Loss', trading.net_profit, compareTrading?.net_profit, formatINR, 2, 'pl'),
              getCompareRow('Sales Accounts', trading.sales_accounts, compareTrading?.sales_accounts, formatINR, 2, 'group', 'Sales Accounts'),
              getCompareRow('Purchase Accounts', trading.purchase_accounts, compareTrading?.purchase_accounts, formatINR, 2, 'group', 'Purchase Accounts'),
              getCompareRow('Gross Profit', trading.gross_profit, compareTrading?.gross_profit, formatINR, 2, 'pl'),
            ]}
            onRowClick={(row) => {
              if (row._action === 'pl') {
                setIsPLOpen(true);
              } else if (row._action === 'group') {
                setDrillGroup(row._group);
              }
            }}
          />
        </div>

        {/* ============ ROW 2: Balance Sheets ============ */}
        <div className={row12GridClass}>
          {/* Assets / Liabilities */}
          <MetricCard
            title="Assets / Liabilities"
            dotColor="indigo"
            columns={isCompareActive ? ['Type', 'Period A', 'Period B', 'Variance'] : ['Type', 'Closing Balance']}
            rows={[
              getCompareRow('Current Assets', assetsLiab.current_assets, compareAssetsLiab?.current_assets, formatDrCr, 2, null, 'Current Assets'),
              getCompareRow('Current Liabilities', assetsLiab.current_liabilities, compareAssetsLiab?.current_liabilities, formatCrDr, 2, null, 'Current Liabilities'),
            ]}
            onRowClick={(row) => row._group && setDrillGroup(row._group)}
          />

          {/* Receivables / Payables */}
          <MetricCard
            title="Receivables / Payables"
            dotColor="success"
            columns={isCompareActive ? ['Account', 'Period A', 'Period B', 'Variance'] : ['Account', 'Closing Balance']}
            rows={[
              getCompareRow('Sundry Debtors', getDebtorsBalance(assetsLiab), getDebtorsBalance(compareAssetsLiab), formatDrCr, 2, null, 'Sundry Debtors'),
              getCompareRow('Sundry Creditors', getCreditorsBalance(assetsLiab), getCreditorsBalance(compareAssetsLiab), formatCrDr, 2, null, 'Sundry Creditors'),
            ]}
            onRowClick={(row) => row._group && setDrillGroup(row._group)}
          />

          {/* Cash / Bank Accounts */}
          <MetricCard
            title="Cash / Bank Accounts"
            dotColor="success"
            columns={isCompareActive ? ['Registry', 'Period A', 'Period B', 'Variance'] : ['Registry', 'Balance']}
            rows={[
              getCompareRow('Cash-in-Hand', assetsLiab.cash_in_hand, compareAssetsLiab?.cash_in_hand, formatDrCr, 2, null, 'Cash-in-Hand'),
              getCompareRow('Bank Accounts', assetsLiab.bank_accounts, compareAssetsLiab?.bank_accounts, formatDrCr, 2, null, 'Bank Accounts'),
            ]}
            onRowClick={(row) => row._group && setDrillGroup(row._group)}
          />

          {/* Top Bank Accounts */}
          <MetricCard
            title="Top Bank Accounts"
            dotColor="indigo"
            columns={isCompareActive ? ['Ledger', 'Period A', 'Period B', 'Variance'] : ['Ledger', 'Balance']}
            rows={[
              isCompareActive
                ? { label: 'View bank ledgers for A →', values: ['', '', ''] }
                : { label: 'View all bank ledgers →', value: '' }
            ]}
            onRowClick={() => setDrillGroup('Bank Accounts')}
          />
        </div>

        {/* ============ ROW 3: Ratios & Metrics ============ */}
        <div className={row3GridClass}>
          {/* Accounting Ratios */}
          <MetricCard
            title="Accounting Ratios"
            dotColor="indigo"
            columns={isCompareActive ? ['Ratio Name', 'Period A', 'Period B', 'Variance'] : ['Ratio Name', 'Value']}
            rows={ratios ? [
              getCompareRatioRow('Current Ratio', 'current_ratio', ': 1', 'balancesheet'),
              getCompareRatioRow('Debt/Equity Ratio', 'debt_equity_ratio', '', 'balancesheet'),
              getCompareRatioRow('Quick Ratio', 'quick_ratio', ': 1', 'balancesheet'),
              getCompareRatioRow('Inventory Turnover', 'inventory_turnover', '', 'profitloss'),
              getCompareRatioRow('Receivable Days', 'receivable_days', 'days', 'receivables'),
            ] : []}
            onRowClick={(row) => {
              if (row._action === 'receivables') {
                setIsReceivablesOpen(true);
              } else if (row._action === 'balancesheet') {
                setIsBSOpen(true);
              } else if (row._action === 'profitloss') {
                setIsPLOpen(true);
              }
            }}
          />

          {/* Inventory Details */}
          <MetricCard
            title="Inventory Details"
            dotColor="warning"
            columns={isCompareActive ? ['Particulars', 'Period A', 'Period B', 'Variance'] : ['Particulars', 'Value']}
            rows={[
              getCompareRow('Opening Stock', trading.opening_stock, compareTrading?.opening_stock, formatINR, 2),
              getCompareRow('Closing Stock', trading.closing_stock, compareTrading?.closing_stock, formatINR, 2),
              getCompareRow('Direct Expenses', trading.direct_expenses, compareTrading?.direct_expenses, formatINR, 2),
            ]}
          />

          {/* Quick Metrics */}
          <MetricCard title="Quick Metrics" dotColor="success">
            <div className="flex gap-4 justify-between mt-2">
              <QuickMetric
                label="Net Profit"
                value={trading.net_profit}
                compareValue={compareTrading?.net_profit}
                isCompareActive={isCompareActive}
                color="#2563eb"
                max={Math.max(
                  Math.abs(trading.net_profit),
                  Math.abs(trading.purchase_accounts),
                  Math.abs(trading.sales_accounts),
                  compareTrading ? Math.abs(compareTrading.net_profit) : 0
                )}
                getVarianceCell={getVarianceCell}
              />
              <QuickMetric
                label="Purchase A/C"
                value={trading.purchase_accounts}
                compareValue={compareTrading?.purchase_accounts}
                isCompareActive={isCompareActive}
                color="#ea2261"
                max={Math.max(
                  Math.abs(trading.net_profit),
                  Math.abs(trading.purchase_accounts),
                  Math.abs(trading.sales_accounts),
                  compareTrading ? Math.abs(compareTrading.purchase_accounts) : 0
                )}
                getVarianceCell={getVarianceCell}
              />
              <QuickMetric
                label="Sales A/C"
                value={trading.sales_accounts}
                compareValue={compareTrading?.sales_accounts}
                isCompareActive={isCompareActive}
                color="#10b981"
                max={Math.max(
                  Math.abs(trading.net_profit),
                  Math.abs(trading.purchase_accounts),
                  Math.abs(trading.sales_accounts),
                  compareTrading ? Math.abs(compareTrading.sales_accounts) : 0
                )}
                getVarianceCell={getVarianceCell}
              />
            </div>
          </MetricCard>
        </div>
      </div>

      {/* General drill-down modal */}
      <DrillDownModal
        isOpen={drillGroup !== null || drillLedger !== null}
        onClose={() => {
          setDrillGroup(null);
          setDrillLedger(null);
        }}
        groupName={drillGroup}
        ledgerName={drillLedger}
      />

      {/* Cash Flow Drill-Down Modal */}
      <CashFlowDrillDownModal
        isOpen={isCashFlowOpen}
        onClose={() => setIsCashFlowOpen(false)}
      />

      {/* Profit & Loss Statement Modal */}
      <ProfitLossModal
        isOpen={isPLOpen}
        onClose={() => setIsPLOpen(false)}
        onDrillGroup={(groupName) => setDrillGroup(groupName)}
        onDrillLedger={(ledgerName) => setDrillLedger(ledgerName)}
      />

      {/* Receivables Payment Performance Modal */}
      <ReceivablesPerformanceModal
        isOpen={isReceivablesOpen}
        onClose={() => setIsReceivablesOpen(false)}
        onDrillLedger={(ledgerName) => setDrillLedger(ledgerName)}
      />

      {/* Balance Sheet Modal */}
      <BalanceSheetModal
        isOpen={isBSOpen}
        onClose={() => setIsBSOpen(false)}
        onDrillGroup={(groupName) => setDrillGroup(groupName)}
        onDrillLedger={(ledgerName) => setDrillLedger(ledgerName)}
      />
    </>
  );
}


function QuickMetric({ label, value, compareValue, isCompareActive, color, max, getVarianceCell }) {
  const pct = max > 0 ? (Math.abs(value) / max) * 100 : 0;
  const compPct = max > 0 && compareValue ? (Math.abs(compareValue) / max) * 100 : 0;

  return (
    <div className="flex flex-col items-center gap-1 flex-1 select-none">
      {isCompareActive ? (
        <div className="w-full flex flex-col gap-1.5">
          <div className="w-full h-1.5 rounded-[2px] bg-[#e3e8ee] overflow-hidden">
            <div className="h-full rounded-[2px]" style={{ width: `${pct}%`, backgroundColor: color }} />
          </div>
          <div className="w-full h-1 rounded-[2px] bg-[#e3e8ee] overflow-hidden">
            <div className="h-full rounded-[2px] opacity-40" style={{ width: `${compPct}%`, backgroundColor: color }} />
          </div>
        </div>
      ) : (
        <div className="w-full h-1 rounded-[2px] bg-[#e3e8ee] overflow-hidden">
          <div className="h-full rounded-[2px]" style={{ width: `${pct}%`, backgroundColor: color }} />
        </div>
      )}

      <span className="text-xxs font-normal uppercase text-tally-muted text-center mt-1">{label}</span>
      
      {isCompareActive ? (
        <div className="flex flex-col items-center mt-0.5">
          <span className="text-xs font-bold font-sans tabular-nums text-tally-slate">{formatINR(value, 0)}</span>
          <span className="text-[10px] font-sans tabular-nums text-sky-600">vs {formatINR(compareValue, 0)}</span>
          {(() => {
            const varCell = getVarianceCell(value, compareValue);
            return <span className={`text-[10px] font-sans font-bold mt-0.5 ${varCell.className}`}>{varCell.text}</span>;
          })()}
        </div>
      ) : (
        <span className="text-sm font-medium font-sans tabular-nums text-tally-slate">{formatINR(value, 0)}</span>
      )}
    </div>
  );
}

// Helper to extract debtor/creditor balances from assets/liabilities response
function getDebtorsBalance(al) {
  return al?.sundry_debtors || 0;
}

function getCreditorsBalance(al) {
  return al?.sundry_creditors || 0;
}
