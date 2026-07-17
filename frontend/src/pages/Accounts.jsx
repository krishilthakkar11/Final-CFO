import { useState, useEffect } from 'react';
import { useDashboard, formatINR } from '../hooks/useDashboardData';
import * as api from '../services/api';
import DrillDownModal from '../components/DrillDownModal';

const ACCOUNT_GROUPS = [
  { name: 'Capital Account', icon: '🏦' },
  { name: 'Current Assets', icon: '📈' },
  { name: 'Current Liabilities', icon: '📉' },
  { name: 'Fixed Assets', icon: '🏗️' },
  { name: 'Investments', icon: '💰' },
  { name: 'Loans (Liability)', icon: '🏷️' },
  { name: 'Branch / Divisions', icon: '🏢' },
  { name: 'Suspense A/c', icon: '❓' },
  { name: 'Sales Accounts', icon: '💵' },
  { name: 'Purchase Accounts', icon: '🛒' },
  { name: 'Direct Expenses', icon: '⚡' },
  { name: 'Direct Incomes', icon: '✨' },
  { name: 'Indirect Expenses', icon: '📋' },
  { name: 'Indirect Incomes', icon: '📊' },
];

export default function Accounts() {
  const { selectedCompany, fromDate, toDate } = useDashboard();
  const [drillGroup, setDrillGroup] = useState(null);
  const [groupBalances, setGroupBalances] = useState({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!selectedCompany) return;
    setLoading(true);

    // Fetch breakdown for each group to show total balance
    const promises = ACCOUNT_GROUPS.map(async (g) => {
      try {
        const data = await api.fetchGroupBreakdown(
          selectedCompany.company_id,
          g.name,
          fromDate,
          toDate
        );
        const total = data.reduce((sum, item) => sum + item.closing_balance, 0);
        return { name: g.name, total, count: data.length };
      } catch {
        return { name: g.name, total: 0, count: 0 };
      }
    });

    Promise.all(promises).then((results) => {
      const balances = {};
      results.forEach((r) => {
        balances[r.name] = { total: r.total, count: r.count };
      });
      setGroupBalances(balances);
      setLoading(false);
    });
  }, [selectedCompany, fromDate, toDate]);

  return (
    <>
      <div className="mb-6 select-none">
        <h2 className="text-lg font-semibold mb-1 text-[#0d253d]">Chart of Accounts</h2>
        <p className="text-xs text-tally-muted font-normal">Click any group to drill down into its ledgers and vouchers.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
        {ACCOUNT_GROUPS.map((group) => {
          const bal = groupBalances[group.name] || { total: 0, count: 0 };
          const isPositive = bal.total >= 0;

          return (
            <div
              key={group.name}
              className="bg-white rounded-lg border border-[#e3e8ee] shadow-[0_1px_3px_rgba(0,55,112,0.08)] p-5 hover:shadow-[0_8px_24px_rgba(0,55,112,0.08),_0_2px_6px_rgba(0,55,112,0.04)] transition-shadow duration-200 ease-in-out cursor-pointer"
              onClick={() => setDrillGroup(group.name)}
            >
              <div className="flex items-center gap-3">
                <span className="text-2xl select-none">{group.icon}</span>
                <div className="flex-1">
                  <div className="text-sm font-semibold text-tally-slate mb-0.5">
                    {group.name}
                  </div>
                  <div className="text-xs text-tally-muted font-normal">
                    {loading ? (
                      <span className="animate-pulse bg-[#e2e8f0] h-3 w-12 rounded inline-block" />
                    ) : (
                      `${bal.count} ledgers`
                    )}
                  </div>
                </div>
                <div className="text-right">
                  {loading ? (
                    <span className="animate-pulse bg-[#e2e8f0] h-4 w-16 rounded inline-block" />
                  ) : (
                    <>
                      <div className="font-sans text-[15px] font-medium text-tally-slate tabular-nums">
                        {formatINR(Math.abs(bal.total))}
                      </div>
                      <div className={`text-[11px] font-semibold ${isPositive ? 'text-emerald-500' : 'text-red-500'}`}>
                        {isPositive ? 'Dr' : 'Cr'}
                      </div>
                    </>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <DrillDownModal
        isOpen={!!drillGroup}
        onClose={() => setDrillGroup(null)}
        groupName={drillGroup}
      />
    </>
  );
}
