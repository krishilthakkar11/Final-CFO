import { useNavigate } from 'react-router-dom';
import { useDashboard, formatINR } from '../hooks/useDashboardData';
import { useTallyKeyboardShortcuts } from '../hooks/useTallyKeyboardShortcuts';

export default function Ratios() {
  const navigate = useNavigate();
  const { trading, ratios, assetsLiab, loading } = useDashboard();

  useTallyKeyboardShortcuts({ onEscape: () => navigate(-1) });

  if (loading || !ratios || !trading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
        {[1, 2, 3, 4, 5].map((i) => (
          <div key={i} className="bg-white rounded-lg border border-[#e3e8ee] p-6 shadow-[0_1px_3px_rgba(0,55,112,0.08)]">
            <div className="animate-pulse bg-[#e2e8f0] h-4 rounded w-1/2" />
            <div className="animate-pulse bg-[#e2e8f0] h-4 rounded w-4/5 mt-3" />
            <div className="animate-pulse bg-[#e2e8f0] h-4 rounded w-3/5 mt-2" />
          </div>
        ))}
      </div>
    );
  }

  const closingStock = trading.closing_stock || 0;
  const totalCA = (assetsLiab?.current_assets || 0) + closingStock;
  const totalCL = assetsLiab?.current_liabilities || 0;

  const ratioCards = [
    {
      name: 'Current Ratio',
      value: `${ratios.current_ratio} : 1`,
      formula: 'Current Assets ÷ Current Liabilities',
      detail: `₹ ${formatINR(totalCA)} ÷ ₹ ${formatINR(totalCL)}`,
      color: ratios.current_ratio >= 1.5 ? '#10b981' : ratios.current_ratio >= 1 ? '#f59e0b' : '#ef4444',
      status: ratios.current_ratio >= 1.5 ? 'Healthy' : ratios.current_ratio >= 1 ? 'Moderate' : 'Critical',
    },
    {
      name: 'Quick Ratio',
      value: `${ratios.quick_ratio} : 1`,
      formula: '(Current Assets − Stock) ÷ Current Liabilities',
      detail: `₹ ${formatINR(totalCA - closingStock)} ÷ ₹ ${formatINR(totalCL)}`,
      color: ratios.quick_ratio >= 1 ? '#10b981' : '#f59e0b',
      status: ratios.quick_ratio >= 1 ? 'Healthy' : 'Low',
    },
    {
      name: 'Debt/Equity Ratio',
      value: ratios.debt_equity_ratio,
      formula: 'Total Loans ÷ (Capital + Net Profit)',
      detail: '',
      color: '#2563eb', // Vibrant Blue instead of #533afd
      status: '',
    },
    {
      name: 'Inventory Turnover',
      value: `${ratios.inventory_turnover}x`,
      formula: 'Sales Accounts ÷ Closing Stock',
      detail: `₹ ${formatINR(trading.sales_accounts)} ÷ ₹ ${formatINR(closingStock)}`,
      color: '#2563eb', // Vibrant Blue instead of #533afd
      status: '',
    },
    {
      name: 'Receivable Days',
      value: `${ratios.receivable_days} days`,
      formula: '(Sundry Debtors ÷ Gross Credit Sales) × Days in Period',
      detail: '',
      color: ratios.receivable_days <= 90 ? '#10b981' : ratios.receivable_days <= 180 ? '#f59e0b' : '#ef4444',
      status: ratios.receivable_days <= 90 ? 'Healthy' : ratios.receivable_days <= 180 ? 'Slow' : 'Critical',
    },
    {
      name: 'Gross Profit Margin',
      value: `${trading.sales_accounts > 0 ? ((trading.gross_profit / trading.sales_accounts) * 100).toFixed(1) : 0}%`,
      formula: 'Gross Profit ÷ Sales × 100',
      detail: `₹ ${formatINR(trading.gross_profit)} ÷ ₹ ${formatINR(trading.sales_accounts)}`,
      color: '#10b981',
      status: '',
    },
    {
      name: 'Net Profit Margin',
      value: `${trading.sales_accounts > 0 ? ((trading.net_profit / trading.sales_accounts) * 100).toFixed(1) : 0}%`,
      formula: 'Net Profit ÷ Sales × 100',
      detail: `₹ ${formatINR(trading.net_profit)} ÷ ₹ ${formatINR(trading.sales_accounts)}`,
      color: trading.net_profit >= 0 ? '#10b981' : '#ef4444',
      status: '',
    },
  ];

  return (
    <>
      <div className="mb-6 select-none">
        <h2 className="text-lg font-semibold mb-1 text-[#0d253d]">Financial Ratios</h2>
        <p className="text-xs text-tally-muted font-normal">All ratios are calculated from your live Tally data.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
        {ratioCards.map((r) => (
          <div key={r.name} className="bg-white rounded-lg border border-[#e3e8ee] shadow-[0_1px_3px_rgba(0,55,112,0.08)] p-6 hover:shadow-[0_8px_24px_rgba(0,55,112,0.08),_0_2px_6px_rgba(0,55,112,0.04)] transition-shadow duration-200 ease-in-out">
            <div className="flex items-start justify-between mb-4">
              <div>
                <div className="text-xs text-tally-muted font-normal mb-1">{r.name}</div>
                <div className="font-sans text-2xl font-semibold tracking-tight tabular-nums" style={{ color: r.color }}>
                  {r.value}
                </div>
              </div>
              {r.status && (
                <span
                  className="inline-flex items-center text-xxs font-medium py-0.5 px-2 rounded-pill select-none"
                  style={{
                    backgroundColor: `${r.color}20`,
                    color: r.color,
                  }}
                >
                  {r.status}
                </span>
              )}
            </div>

            <div className="border-t border-[#e3e8ee] pt-3 mt-4">
              <div className="text-xxs text-tally-muted font-normal mb-1 select-none">Formula</div>
              <div className="text-xs text-tally-slate font-normal">{r.formula}</div>
              {r.detail && (
                <div className="font-sans text-xxs font-normal text-tally-muted mt-1 tabular-nums">
                  {r.detail}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </>
  );
}
