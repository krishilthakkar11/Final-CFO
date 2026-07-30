import { useState, useCallback } from 'react';
import { useNavigate, useLocation, useParams } from 'react-router-dom';
import { useDashboard, slugify, formatINR, formatDrCr, formatCrDr } from '../hooks/useDashboardData';
import { useTallyKeyboardShortcuts } from '../hooks/useTallyKeyboardShortcuts';
import MetricCard from '../components/MetricCard';
import TrendChart from '../components/TrendChart';
import CashFlowChart from '../components/CashFlowChart';
import DrillDownModal from '../components/DrillDownModal';
import CashFlowDrillDownModal from '../components/CashFlowDrillDownModal';
import ProfitLossModal from '../components/ProfitLossModal';
import ReceivablesPerformanceModal from '../components/ReceivablesPerformanceModal';
import BalanceSheetModal from '../components/BalanceSheetModal';

const COMMON_GROUPS = [
  '1 BHK Raw House (Including Shop)', 'ADVANCE FOR LAND (KOTAMBI)', 'ADv To Suppller', 'Abc Group Ca',
  'Adavance Received  From Custmore', 'Adv For Land Sales 78 &79', 'Adv Received', 'Adv to Land Owner for Surey No.78&79',
  'Adv to Supplier', 'Advamce to Suppliers', 'Advance From Custmore', 'Advance From Customer',
  'Advance From Debtors', 'Advance From Exps', 'Advance From Other', "Advance From Suppier's & Exp",
  "Advance From Supplier's", 'Advance I.T Tax & T.D.S', 'Advance I.T.Tax & T.D.S', 'Advance I.T.Tax & T.D.S.(F.Y.16-17)',
  'Advance Member of Cancelation', 'Advance Receipt From Members', 'Advance Received From Custmore', 'Advance TO Suppliers',
  'Advance for Supplier / Exp.', 'Advance to Exp', 'Advance to Suplier & Exp.', 'Advance to Supplier',
  'Advance to Suppliers', 'Advance to Supplyers', 'Advetisement Expence', 'Aum Infra',
  'Bank Accounts', 'Bank OD A/c', 'Branch / Divisions', 'CAR EXP',
  'Cancel Member', 'Capital Account', 'Carting and Fright Exp.', 'Cash Credit A/C',
  'Cash-in-Hand', 'Cash-in-hand', 'Cgst', 'Construction Income',
  'Consumable Store Exp.', 'Cran Hire Charges', 'Current Assets', 'Current Liabilities',
  'Deposit Received (Rental)', 'Deposits (Asset)', 'Direct Expenses', 'Direct Incomes',
  'Dis Allouse Exp', 'Discount A/c', 'Dividend Income', 'Duplex',
  'Duplex Members', 'Duties & Taxes', 'FD', 'FF SHOP',
  'Fixed Assets', 'Flat Members', 'GF Shop', 'GOLD',
  'GST', 'GST CONTROL A/C', 'GST CONTROL AC', 'GST CREDIT',
  'GST CREDIT ACCOUNT', 'GST CREDIT LEDGER', 'GST Control', 'GST Control A/c',
  'GST Credit  A/c', 'GST Credit Ledger', 'Gst Control Account', 'Indirect Expenses',
  'Indirect Incomes', 'Insurance Expanses', 'Insurance Exps', 'Interest on Loan',
  'Investments', 'Kotambi Assets Unit -II', 'LAND OWNER', 'Labour Expenses',
  'Land Owner', 'Land Owner PUDA Block Survey No 225 Khata No 315', 'Land Owner PUDA Survey No.226 Khata No.210', 'Land Owner Puda Block Survey No.226 Khata No.210',
  'Land Owner Puda Survey No 225 Khata No 315', 'Land Tatarpura', 'Loan and Advances', 'Loan and Advances (Manjalpur Survey No. 70 Saraswat',
  'Loans & Advances (Asset)', 'Loans (Liability)', 'MEMBER RECEIPT AFTER COMPLITION', 'Manjalpur Land',
  'Mediclaim', 'Misc. Expenses (ASSET)', 'Mobile', 'Office Buliding',
  'Office Expenses', 'Omkara Planet', 'Plant & Machinery', 'Primary',
  'Printing & Stationery Expanses', 'Provisions', 'Purchase Accounts', 'Rent Expanses',
  'Rent Income', 'Rental (Deposit)', 'Rental Deposit', 'Repair & Maintanance',
  'Reserves & Surplus', 'SALARY', 'SHOP Members', 'SUNDERY CREDITORS FOR EXPENSES',
  'SUNDRY CR FOR SALARY', 'Salary A/c Unit - II', 'Sales A/c -  Kotambi Unit-II', 'Sales A/c -  Samlaya Unit-I',
  'Sales Accounts', 'Samlaya Assets Unit - I', 'Sayajipura Land Omkara', 'Secured Loans',
  'Share Capital', 'Software Expense', 'Staff Loan A/c', 'Staff Welfare Expanses',
  'Stock-in-Hand', 'Stock-in-hand', 'Sundary Creditor for Labour', 'Sundary Creditors for House',
  'Sundery Cr for Exp', 'Sundray Creditors For Salary', 'Sundray Creditors For Transport', 'Sundray Creditors for Exps',
  'Sundray Creditors for Salary', 'Sundray Credtors For Exps', 'Sundry  Creditors for Exps', 'Sundry Cr For Labour',
  'Sundry Cr For Land Block No .611', 'Sundry Cr For Land Block No .78 & 79', 'Sundry Cr For Member Cancel', 'Sundry Cr for Exp',
  'Sundry Cr for Exps', 'Sundry Cr for Fees', 'Sundry Cr for Flat Member', 'Sundry Cr for Land',
  'Sundry Cr for Land Bhayali', 'Sundry Cr for Land Khatamba  108', 'Sundry Cr for Land Manjalpur S No -70', 'Sundry Cr for Land Owner',
  'Sundry Cr for Land Sayajipura (553 to 559 & 564)', 'Sundry Cr for Land Sayajipura 553 to 559 &564', 'Sundry Cr for Land Sayajipura 553 to 559 ,564', 'Sundry Cr for Land Timbi - POR-42',
  'Sundry Cr for Land Vadadla 441/1& 441/2', 'Sundry Cr for Land Varnama B 1051', 'Sundry Cr for Land Zanzad Block No.1110', 'Sundry Cr for Omkara Land (D Mart)',
  'Sundry Cr for Pro.Fees', 'Sundry Cr for Proffesional Fees', 'Sundry Cr for Salary', 'Sundry Cr for Salary Exps',
  'Sundry Cr for Sayajipura Land (553 to 559,564)', 'Sundry Cr for Sayajipura Land 553 to 559 & 564', 'Sundry Cr for Transport', 'Sundry Cr for Wages',
  'Sundry Cr for Wages & Salary', 'Sundry Cr. Exps', 'Sundry Cr. for Exp', 'Sundry Cr. for Exps',
  'Sundry Cr. for Labour', 'Sundry Cr.for Exp', 'Sundry Creditor  for Land Varnama Block No 1051', 'Sundry Creditor Fo Land Vadu S.N. 242 Paiki',
  'Sundry Creditor for Exp', 'Sundry Creditor for Halol Plot', 'Sundry Creditor for Labour', 'Sundry Creditor for Member',
  'Sundry Creditor for Salary', 'Sundry Creditor for Sevasi Land', 'Sundry Creditor for Wages (Other)', 'Sundry Creditors',
  'Sundry Creditors  for Proffesinal Fees', 'Sundry Creditors (Geet Reality)', 'Sundry Creditors For Exp', 'Sundry Creditors For Labour',
  'Sundry Creditors For Labour Exp', 'Sundry Creditors For Land', 'Sundry Creditors For Land Pavelepur  Block No 31', 'Sundry Creditors For Land Tatarpura',
  'Sundry Creditors For Land Varnama', 'Sundry Creditors For Land Varnama Block Up No 845', 'Sundry Creditors For Manjalpur  Land Plot .2 FP 159', 'Sundry Creditors For Manjalpur Plot-2 FP 159',
  'Sundry Creditors For Salary', 'Sundry Creditors Land Owner', 'Sundry Creditors Land Varnama', 'Sundry Creditors for  Muzar Gamdi Land',
  'Sundry Creditors for Advertisement', 'Sundry Creditors for Advertisment', 'Sundry Creditors for Bunglows Members',
  'Sundry Creditors for Cement', 'Sundry Creditors for Exp', 'Sundry Creditors for Exps', 'Sundry Creditors for Fees',
  'Sundry Creditors for Labour', 'Sundry Creditors for Land Owner', 'Sundry Creditors for Land Pavalepur', 'Sundry Creditors for Land Sangama',
  'Sundry Creditors for Land Sherkhi Block No .77', 'Sundry Creditors for Land Sherkhi Block No 77', 'Sundry Creditors for Land Survey No.70 Manjalpur', 'Sundry Creditors for Land Tatarpura',
  'Sundry Creditors for Material', 'Sundry Creditors for Materieal', 'Sundry Creditors for Member', 'Sundry Creditors for Members',
  'Sundry Creditors for Mrg. Exp', 'Sundry Creditors for Muzar Gamdi Land', 'Sundry Creditors for Pavlepur Land', 'Sundry Creditors for Por Timbi Land',
  'Sundry Creditors for Professional Fees', 'Sundry Creditors for Proffessional Fees', 'Sundry Creditors for Sagma 111 Paiki Land', 'Sundry Creditors for Sagma Land',
  'Sundry Creditors for Salary', 'Sundry Creditors for Sangma Land', 'Sundry Creditors for Steel', 'Sundry Creditors for Still',
  'Sundry Creditors for Thuvavi 1488', 'Sundry Creditors for Transport', 'Sundry Creditors for Varnama Land Surve No 845', 'Sundry Creditors for Wages',
  'Sundry Creditors for Wages Exps', 'Sundry Creditors for Zanzad', 'Sundry Creditors for Zanzad Block No. 1113', 'Sundry Creditors of Labour',
  'Sundry Creditorsfor Labour', 'Sundry Credtors for Transport', 'Sundry Debtors', 'Sundry Debtors For Omakara Sayajipura Dmart Land',
  'Sundry Dr for Tatarpura Land', 'Supplier For Expense', 'Suspense A/c', 'T.D.S',
  'T.D.S  2014-15', 'T.D.S.', 'TDS', 'TDS  Receiable',
  'TDS & TCS (FY 2018-19)', 'TDS FY 2018-19', 'TDS FY 2019-20', 'TDS Payable',
  'TDS Receiable', 'TOWER A', 'TOWER B', 'TOWER C',
  'TOWER D', 'TOWER E', 'TOWER F', 'Tower A',
  'Tower C', 'Tower-B', 'Unsecured Loans', 'VAT(Gujarat)',
  'Wages'
];

function resolveGroupName(slugOrName) {
  if (!slugOrName) return null;
  let decoded = slugOrName;
  try {
    decoded = decodeURIComponent(slugOrName);
  } catch {
    decoded = slugOrName;
  }
  const found = COMMON_GROUPS.find(g => slugify(g) === slugify(decoded) || g.toLowerCase() === decoded.toLowerCase());
  if (found) return found;
  return decoded.includes('-') ? decoded.replace(/-/g, ' ') : decoded;
}

function resolveLedgerName(slugOrName) {
  if (!slugOrName) return null;
  try {
    return decodeURIComponent(slugOrName);
  } catch {
    return slugOrName;
  }
}

export default function Overview({ activeModal }) {
  const navigate = useNavigate();
  const location = useLocation();
  const params = useParams();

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
    buildContextUrl,
  } = useDashboard();

  // Smart Close Navigation Handler for Drilldown Modals
  const handleDrilldownModalClose = useCallback(() => {
    if (location.key !== 'default') {
      navigate(-1);
    } else {
      if (location.pathname.startsWith('/cash-flow')) {
        navigate(buildContextUrl('/cash-flow'));
      } else if (location.pathname.startsWith('/profit-loss')) {
        navigate(buildContextUrl('/profit-loss'));
      } else if (location.pathname.startsWith('/balance-sheet')) {
        navigate(buildContextUrl('/balance-sheet'));
      } else if (location.pathname.startsWith('/receivables')) {
        navigate(buildContextUrl('/receivables'));
      } else {
        navigate(buildContextUrl('/'));
      }
    }
  }, [location.key, location.pathname, navigate, buildContextUrl]);

  // Base Modal Close Handler (returns to main Overview dashboard)
  const handleBaseModalClose = useCallback(() => {
    if (location.key !== 'default') {
      navigate(-1);
    } else {
      navigate(buildContextUrl('/'));
    }
  }, [location.key, navigate, buildContextUrl]);

  // Tally-style ESC Key handler (Back button)
  const handleEscapeKey = useCallback(() => {
    if (activeModal) {
      if (activeModal.includes('drilldown') || activeModal.includes('ledger') || activeModal.includes('group')) {
        handleDrilldownModalClose();
      } else {
        handleBaseModalClose();
      }
    } else {
      if (location.key !== 'default') {
        navigate(-1);
      }
    }
  }, [activeModal, handleDrilldownModalClose, handleBaseModalClose, location.key, navigate]);

  useTallyKeyboardShortcuts({ onEscape: handleEscapeKey, activeModal });

  // Decode URI params safely for group and ledger drilldowns
  const cfGroup = activeModal === 'cf-group-drilldown' && params.groupSlug
    ? resolveGroupName(params.groupSlug)
    : null;

  const cfLedger = activeModal === 'cf-ledger-drilldown' && params.ledgerSlug
    ? resolveLedgerName(params.ledgerSlug)
    : null;

  const drillGroup = (activeModal === 'group-drilldown' || activeModal === 'pl-group-drilldown' || activeModal === 'bs-group-drilldown') && params.groupSlug 
    ? resolveGroupName(params.groupSlug) 
    : null;
    
  const drillLedger = (activeModal === 'ledger-drilldown' || activeModal === 'pl-ledger-drilldown' || activeModal === 'bs-ledger-drilldown' || activeModal === 'rec-ledger-drilldown') && params.ledgerSlug 
    ? resolveLedgerName(params.ledgerSlug) 
    : null;

  const isCashFlowOpen = activeModal === 'cash-flow' || activeModal === 'cf-group-drilldown' || activeModal === 'cf-ledger-drilldown';
  const isPLOpen = activeModal === 'profit-loss' || activeModal === 'pl-group-drilldown' || activeModal === 'pl-ledger-drilldown';
  const isBSOpen = activeModal === 'balance-sheet' || activeModal === 'bs-group-drilldown' || activeModal === 'bs-ledger-drilldown';
  const isReceivablesOpen = activeModal === 'receivables' || activeModal === 'rec-ledger-drilldown';

  const handleDrillGroup = (groupName) => {
    if (groupName) {
      navigate(buildContextUrl(`/groups/${slugify(groupName)}`), { replace: true });
    }
  };

  const handleDrillLedger = (ledgerName) => {
    if (ledgerName) {
      navigate(buildContextUrl(`/ledgers/${encodeURIComponent(ledgerName)}`), { replace: true });
    }
  };

  const handleCFDrillGroup = (groupName) => {
    if (groupName) {
      navigate(buildContextUrl(`/cash-flow/groups/${slugify(groupName)}`), { replace: true });
    }
  };

  const handleCFDrillLedger = (ledgerName) => {
    if (ledgerName) {
      navigate(buildContextUrl(`/cash-flow/ledgers/${encodeURIComponent(ledgerName)}`), { replace: true });
    }
  };

  const handlePLDrillGroup = (groupName) => {
    if (groupName) {
      navigate(buildContextUrl(`/profit-loss/groups/${slugify(groupName)}`), { replace: true });
    }
  };

  const handlePLDrillLedger = (ledgerName) => {
    if (ledgerName) {
      navigate(buildContextUrl(`/profit-loss/ledgers/${encodeURIComponent(ledgerName)}`), { replace: true });
    }
  };

  const handleBSDrillGroup = (groupName) => {
    if (groupName) {
      navigate(buildContextUrl(`/balance-sheet/groups/${slugify(groupName)}`), { replace: true });
    }
  };

  const handleBSDrillLedger = (ledgerName) => {
    if (ledgerName) {
      navigate(buildContextUrl(`/balance-sheet/ledgers/${encodeURIComponent(ledgerName)}`), { replace: true });
    }
  };

  const handleRecDrillLedger = (ledgerName) => {
    if (ledgerName) {
      navigate(buildContextUrl(`/receivables/ledgers/${encodeURIComponent(ledgerName)}`));
    }
  };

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
      {isRefreshing && (
        <div className="fixed inset-0 pointer-events-none z-[100] flex items-center justify-center">
          <div className="bg-[#0d253d]/90 text-white px-5 py-2.5 rounded-full shadow-2xl backdrop-blur-md flex items-center gap-3 border border-slate-700/50 animate-pulse">
            <span className="w-2.5 h-2.5 rounded-full bg-sky-400 animate-ping" />
            <span className="text-xs font-semibold tracking-wide">Updating Period Data...</span>
          </div>
        </div>
      )}

      <div className={`flex flex-col gap-6 transition-all duration-300 ${isRefreshing ? 'opacity-40 blur-[0.5px] pointer-events-none' : 'opacity-100'}`}>
        <div className={row12GridClass}>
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

          <MetricCard title="Cash In/Out Flow" dotColor="success" onHeaderClick={() => navigate(buildContextUrl('/cash-flow'))}>
            {isCompareActive ? (
              <div className="flex flex-col gap-2 py-1 select-none">
                <table className="table-fixed w-full border-collapse cursor-pointer" onClick={() => navigate(buildContextUrl('/cash-flow'))}>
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
              <div className="cursor-pointer" onClick={() => navigate(buildContextUrl('/cash-flow'))}>
                <CashFlowChart
                  inflow={cashFlow.inflow}
                  outflow={cashFlow.outflow}
                  net={cashFlow.net_flow}
                />
              </div>
            )}
          </MetricCard>

          <MetricCard
            title="Trading Details"
            dotColor="warning"
            onHeaderClick={() => navigate(buildContextUrl('/profit-loss'))}
            columns={isCompareActive ? ['Particulars', 'Period A', 'Period B', 'Variance'] : ['Particulars', 'Amount']}
            rows={[
              getCompareRow(trading.gross_profit < 0 ? 'Gross Loss' : 'Gross Profit', trading.gross_profit, compareTrading?.gross_profit, formatINR, 2, 'pl'),
              getCompareRow(trading.net_profit < 0 ? 'Net Loss' : 'Net Profit', trading.net_profit, compareTrading?.net_profit, formatINR, 2, 'pl'),
              getCompareRow('Sales Accounts', trading.sales_accounts, compareTrading?.sales_accounts, formatINR, 2, 'group', 'Sales Accounts'),
              getCompareRow('Purchase Accounts', trading.purchase_accounts, compareTrading?.purchase_accounts, formatINR, 2, 'group', 'Purchase Accounts'),
            ]}
            onRowClick={(row) => {
              if (row._action === 'pl') {
                navigate(buildContextUrl('/profit-loss'));
              } else if (row._action === 'group') {
                handleDrillGroup(row._group);
              }
            }}
          />
        </div>

        <div className={row12GridClass}>
          <MetricCard
            title="Assets / Liabilities"
            dotColor="indigo"
            onHeaderClick={() => navigate(buildContextUrl('/balance-sheet'))}
            columns={isCompareActive ? ['Type', 'Period A', 'Period B', 'Variance'] : ['Type', 'Closing Balance']}
            rows={[
              getCompareRow('Current Assets', assetsLiab.current_assets, compareAssetsLiab?.current_assets, formatDrCr, 2, null, 'Current Assets'),
              getCompareRow('Current Liabilities', assetsLiab.current_liabilities, compareAssetsLiab?.current_liabilities, formatCrDr, 2, null, 'Current Liabilities'),
            ]}
            onRowClick={(row) => row._group && handleDrillGroup(row._group)}
          />

          <MetricCard
            title="Receivables / Payables"
            dotColor="success"
            onHeaderClick={() => navigate(buildContextUrl('/receivables'))}
            columns={isCompareActive ? ['Account', 'Period A', 'Period B', 'Variance'] : ['Account', 'Closing Balance']}
            rows={[
              getCompareRow('Sundry Debtors', getDebtorsBalance(assetsLiab), getDebtorsBalance(compareAssetsLiab), formatDrCr, 2, null, 'Sundry Debtors'),
              getCompareRow('Sundry Creditors', getCreditorsBalance(assetsLiab), getCreditorsBalance(compareAssetsLiab), formatCrDr, 2, null, 'Sundry Creditors'),
            ]}
            onRowClick={(row) => row._group && handleDrillGroup(row._group)}
          />

          <MetricCard
            title="Cash / Bank Accounts"
            dotColor="success"
            columns={isCompareActive ? ['Registry', 'Period A', 'Period B', 'Variance'] : ['Registry', 'Balance']}
            rows={[
              getCompareRow('Cash-in-Hand', assetsLiab.cash_in_hand, compareAssetsLiab?.cash_in_hand, formatDrCr, 2, null, 'Cash-in-Hand'),
              getCompareRow('Bank Accounts', assetsLiab.bank_accounts, compareAssetsLiab?.bank_accounts, formatDrCr, 2, null, 'Bank Accounts'),
            ]}
            onRowClick={(row) => row._group && handleDrillGroup(row._group)}
          />

          <MetricCard
            title="Top Bank Accounts"
            dotColor="indigo"
            columns={isCompareActive ? ['Ledger', 'Period A', 'Period B', 'Variance'] : ['Ledger', 'Balance']}
            rows={[
              isCompareActive
                ? { label: 'View bank ledgers for A →', values: ['', '', ''] }
                : { label: 'View all bank ledgers →', value: '' }
            ]}
            onRowClick={() => handleDrillGroup('Bank Accounts')}
          />
        </div>

        <div className={row3GridClass}>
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
                navigate(buildContextUrl('/receivables'));
              } else if (row._action === 'balancesheet') {
                navigate(buildContextUrl('/balance-sheet'));
              } else if (row._action === 'profitloss') {
                navigate(buildContextUrl('/profit-loss'));
              }
            }}
          />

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

          <MetricCard title="Quick Metrics" dotColor="success">
            <div className="flex gap-4 justify-between mt-2">
              <QuickMetric
                label={trading.net_profit < 0 ? "Net Loss" : "Net Profit"}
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

      {/* General drill-down modal (stacks over base modals) */}
      <DrillDownModal
        isOpen={drillGroup !== null || drillLedger !== null}
        onClose={handleDrilldownModalClose}
        groupName={drillGroup}
        ledgerName={drillLedger}
        onDrillGroup={isBSOpen ? handleBSDrillGroup : (isPLOpen ? handlePLDrillGroup : handleDrillGroup)}
        onDrillLedger={isBSOpen ? handleBSDrillLedger : (isPLOpen ? handlePLDrillLedger : handleDrillLedger)}
      />

      {/* Cash Flow Drill-Down Modal */}
      <CashFlowDrillDownModal
        isOpen={isCashFlowOpen}
        onClose={handleBaseModalClose}
        groupName={cfGroup}
        ledgerName={cfLedger}
        onDrillGroup={handleCFDrillGroup}
        onDrillLedger={handleCFDrillLedger}
      />

      {/* Profit & Loss Statement Modal */}
      <ProfitLossModal
        isOpen={isPLOpen}
        onClose={handleBaseModalClose}
        onDrillGroup={handlePLDrillGroup}
        onDrillLedger={handlePLDrillLedger}
      />

      {/* Receivables Payment Performance Modal */}
      <ReceivablesPerformanceModal
        isOpen={isReceivablesOpen}
        onClose={handleBaseModalClose}
        onDrillLedger={handleRecDrillLedger}
      />

      {/* Balance Sheet Modal */}
      <BalanceSheetModal
        isOpen={isBSOpen}
        onClose={handleBaseModalClose}
        onDrillGroup={handleBSDrillGroup}
        onDrillLedger={handleBSDrillLedger}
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
