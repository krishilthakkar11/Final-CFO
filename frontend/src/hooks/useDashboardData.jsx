import { useState, useEffect, useCallback, createContext, useContext } from 'react';
import * as api from '../services/api';

const DashboardContext = createContext(null);

/**
 * Format a number as Indian currency (₹ X,XX,XXX.XX)
 */
export function formatINR(value, decimals = 2) {
  if (value === null || value === undefined || isNaN(value)) return '—';
  const abs = Math.abs(value);
  const formatted = abs.toLocaleString('en-IN', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
  return value < 0 ? `-${formatted}` : formatted;
}

/**
 * Format with Dr/Cr suffix
 */
export function formatDrCr(value, decimals = 2) {
  if (value === null || value === undefined || isNaN(value)) return '—';
  const abs = Math.abs(value);
  const formatted = abs.toLocaleString('en-IN', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
  const suffix = value >= 0 ? 'Dr' : 'Cr';
  return `${formatted} ${suffix}`;
}

/**
 * Format with Cr/Dr suffix (for Liabilities / Creditors)
 */
export function formatCrDr(value, decimals = 2) {
  if (value === null || value === undefined || isNaN(value)) return '—';
  const abs = Math.abs(value);
  const formatted = abs.toLocaleString('en-IN', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
  const suffix = value >= 0 ? 'Cr' : 'Dr';
  return `${formatted} ${suffix}`;
}

/**
 * Get short month label from YYYY-MM
 */
export function shortMonth(yyyymm) {
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const parts = yyyymm.split('-');
  return months[parseInt(parts[1], 10) - 1] || yyyymm;
}

export function DashboardProvider({ children }) {
  // Company state
  const [companies, setCompanies] = useState([]);
  const [selectedCompany, setSelectedCompanyState] = useState(null);

  const setSelectedCompany = (company) => {
    setSelectedCompanyState(company);
    if (company) {
      localStorage.setItem('selectedCompanyId', company.company_id);
    } else {
      localStorage.removeItem('selectedCompanyId');
    }
  };

  // Period state
  const [fromDate, setFromDate] = useState('2024-04-01');
  const [toDate, setToDate] = useState('2025-03-31');
  const [activePreset, setActivePreset] = useState('FY 24-25');

  // Comparison period state
  const [isCompareActive, setIsCompareActive] = useState(false);
  const [compareFromDate, setCompareFromDate] = useState('2023-04-01');
  const [compareToDate, setCompareToDate] = useState('2024-03-31');
  const [compareActivePreset, setCompareActivePreset] = useState('FY 23-24');

  // Data state
  const [trading, setTrading] = useState(null);
  const [cashFlow, setCashFlow] = useState(null);
  const [assetsLiab, setAssetsLiab] = useState(null);
  const [trends, setTrends] = useState([]);
  const [ratios, setRatios] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Comparison data state
  const [compareTrading, setCompareTrading] = useState(null);
  const [compareCashFlow, setCompareCashFlow] = useState(null);
  const [compareAssetsLiab, setCompareAssetsLiab] = useState(null);
  const [compareRatios, setCompareRatios] = useState(null);
  const [isCompareLoading, setIsCompareLoading] = useState(false);

  // Load companies on mount
  useEffect(() => {
    api.fetchCompanies()
      .then((data) => {
        setCompanies(data);
        const savedCompanyId = localStorage.getItem('selectedCompanyId');
        if (savedCompanyId) {
          const found = data.find((c) => c.company_id === savedCompanyId);
          if (found) {
            setSelectedCompanyState(found);
            return;
          }
        }
        setSelectedCompanyState(null);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, []);

  // Fetch all dashboard data when company or period changes
  const fetchAll = useCallback(async () => {
    if (!selectedCompany) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setIsCompareLoading(isCompareActive);
    setError(null);

    try {
      const companyId = selectedCompany.company_id;

      // Build primary promises to warm all dashboard cards, modals, and statements
      const primaryPromises = [
        api.fetchTradingDetails(companyId, fromDate, toDate),
        api.fetchCashFlow(companyId, fromDate, toDate),
        api.fetchAssetsLiabilities(companyId, fromDate, toDate),
        api.fetchTrends(companyId, fromDate, toDate),
        api.fetchRatios(companyId, fromDate, toDate),
        api.fetchBalanceSheet(companyId, fromDate, toDate),
        api.fetchProfitLossBreakdown(companyId, fromDate, toDate),
      ];

      // Build comparison promises if comparison is active
      const comparisonPromises = isCompareActive ? [
        api.fetchTradingDetails(companyId, compareFromDate, compareToDate),
        api.fetchCashFlow(companyId, compareFromDate, compareToDate),
        api.fetchAssetsLiabilities(companyId, compareFromDate, compareToDate),
        api.fetchRatios(companyId, compareFromDate, compareToDate),
      ] : [];

      const results = await Promise.all([
        ...primaryPromises,
        ...comparisonPromises
      ]);

      const tradingData = results[0];
      const cashData = results[1];
      const alData = results[2];
      const trendData = results[3];
      const ratioData = results[4];

      setTrading(tradingData);
      setCashFlow(cashData);
      setAssetsLiab(alData);
      setTrends(trendData);
      setRatios(ratioData);

      if (isCompareActive && results.length >= 11) {
        setCompareTrading(results[7]);
        setCompareCashFlow(results[8]);
        setCompareAssetsLiab(results[9]);
        setCompareRatios(results[10]);
      } else {
        setCompareTrading(null);
        setCompareCashFlow(null);
        setCompareAssetsLiab(null);
        setCompareRatios(null);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setIsCompareLoading(false);

      // Option B: Silent background pre-fetch for Previous and Next Financial Years
      if (selectedCompany) {
        const compId = selectedCompany.company_id;
        const fromD = fromDate;
        setTimeout(() => {
          const curStartYear = parseInt(fromD.split('-')[0], 10);
          if (!isNaN(curStartYear)) {
            const prevFrom = `${curStartYear - 1}-04-01`;
            const prevTo = `${curStartYear}-03-31`;
            const nextFrom = `${curStartYear + 1}-04-01`;
            const nextTo = `${curStartYear + 2}-03-31`;

            [{ from: prevFrom, to: prevTo }, { from: nextFrom, to: nextTo }].forEach((period) => {
              api.fetchTradingDetails(compId, period.from, period.to).catch(() => {});
              api.fetchCashFlow(compId, period.from, period.to).catch(() => {});
              api.fetchAssetsLiabilities(compId, period.to, period.from).catch(() => {});
              api.fetchTrends(compId, period.from, period.to).catch(() => {});
              api.fetchRatios(compId, period.from, period.to).catch(() => {});
              api.fetchBalanceSheet(compId, period.from, period.to).catch(() => {});
              api.fetchProfitLossBreakdown(compId, period.from, period.to).catch(() => {});
            });
          }
        }, 300);
      }
    }
  }, [selectedCompany, fromDate, toDate, isCompareActive, compareFromDate, compareToDate]);

  useEffect(() => {
    if (!selectedCompany) {
      setLoading(false);
    } else {
      fetchAll();
    }
  }, [selectedCompany, fetchAll]);

  // Period presets
  const setPreset = useCallback((preset) => {
    setActivePreset(preset);
    switch (preset) {
      case 'FY 25-26':
        setFromDate('2025-04-01');
        setToDate('2026-03-31');
        break;
      case 'FY 24-25':
        setFromDate('2024-04-01');
        setToDate('2025-03-31');
        break;
      case 'FY 23-24':
        setFromDate('2023-04-01');
        setToDate('2024-03-31');
        break;
      case 'FY 22-23':
        setFromDate('2022-04-01');
        setToDate('2023-03-31');
        break;
      case 'FY 21-22':
        setFromDate('2021-04-01');
        setToDate('2022-03-31');
        break;
      case 'FY 20-21':
        setFromDate('2020-04-01');
        setToDate('2021-03-31');
        break;
      default:
        break;
    }
  }, []);

  const setCustomDates = useCallback((from, to) => {
    setActivePreset(null);
    setFromDate(from);
    setToDate(to);
  }, []);

  // Comparison presets
  const setComparePreset = useCallback((preset) => {
    setCompareActivePreset(preset);
    switch (preset) {
      case 'FY 25-26':
        setCompareFromDate('2025-04-01');
        setCompareToDate('2026-03-31');
        break;
      case 'FY 24-25':
        setCompareFromDate('2024-04-01');
        setCompareToDate('2025-03-31');
        break;
      case 'FY 23-24':
        setCompareFromDate('2023-04-01');
        setCompareToDate('2024-03-31');
        break;
      case 'FY 22-23':
        setCompareFromDate('2022-04-01');
        setCompareToDate('2023-03-31');
        break;
      case 'FY 21-22':
        setCompareFromDate('2021-04-01');
        setCompareToDate('2022-03-31');
        break;
      case 'FY 20-21':
        setCompareFromDate('2020-04-01');
        setCompareToDate('2021-03-31');
        break;
      default:
        break;
    }
  }, []);

  const setCompareCustomDates = useCallback((from, to) => {
    setCompareActivePreset(null);
    setCompareFromDate(from);
    setCompareToDate(to);
  }, []);

  const value = {
    companies,
    selectedCompany,
    setSelectedCompany,
    fromDate,
    toDate,
    activePreset,
    setPreset,
    setCustomDates,
    
    // Comparison values
    isCompareActive,
    setIsCompareActive,
    compareFromDate,
    compareToDate,
    compareActivePreset,
    setComparePreset,
    setCompareCustomDates,
    
    trading,
    cashFlow,
    assetsLiab,
    trends,
    ratios,
    
    compareTrading,
    compareCashFlow,
    compareAssetsLiab,
    compareRatios,
    
    loading,
    isCompareLoading,
    error,
    refresh: fetchAll,
  };

  return (
    <DashboardContext.Provider value={value}>
      {children}
    </DashboardContext.Provider>
  );
}

export function useDashboard() {
  const ctx = useContext(DashboardContext);
  if (!ctx) throw new Error('useDashboard must be used within DashboardProvider');
  return ctx;
}
