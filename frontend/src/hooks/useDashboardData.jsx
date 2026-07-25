import { useState, useEffect, useCallback, useRef, createContext, useContext } from 'react';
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
  const [isCompaniesLoading, setIsCompaniesLoading] = useState(true);
  const [selectedCompany, setSelectedCompanyState] = useState(null);

  const setSelectedCompany = (company) => {
    setSelectedCompanyState(company);
    setLoading(true);
    setTrading(null);
    setCashFlow(null);
    setAssetsLiab(null);
    setTrends([]);
    setRatios(null);
    if (company) {
      localStorage.setItem('selectedCompanyId', company.company_id);
    } else {
      localStorage.removeItem('selectedCompanyId');
    }
  };

  // Period state
  const [fromDate, setFromDate] = useState('2025-04-01');
  const [toDate, setToDate] = useState('2026-03-31');
  const [activePreset, setActivePreset] = useState('FY 25-26');

  // Comparison period state
  const [isCompareActive, setIsCompareActive] = useState(false);
  const [compareFromDate, setCompareFromDate] = useState('2024-04-01');
  const [compareToDate, setCompareToDate] = useState('2025-03-31');
  const [compareActivePreset, setCompareActivePreset] = useState('FY 24-25');

  // Data state
  const [trading, setTrading] = useState(null);
  const [cashFlow, setCashFlow] = useState(null);
  const [assetsLiab, setAssetsLiab] = useState(null);
  const [trends, setTrends] = useState([]);
  const [ratios, setRatios] = useState(null);
  const [loading, setLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [error, setError] = useState(null);

  // Comparison data state
  const [compareTrading, setCompareTrading] = useState(null);
  const [compareCashFlow, setCompareCashFlow] = useState(null);
  const [compareAssetsLiab, setCompareAssetsLiab] = useState(null);
  const [compareRatios, setCompareRatios] = useState(null);
  const [isCompareLoading, setIsCompareLoading] = useState(false);

  // Load companies on mount
  useEffect(() => {
    setIsCompaniesLoading(true);
    api.fetchCompanies()
      .then((data) => {
        setCompanies(data);
        setIsCompaniesLoading(false);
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
        setIsCompaniesLoading(false);
        setLoading(false);
      });
  }, []);

  const currentCompanyIdRef = useRef(null);

  // Fetch all dashboard data when company or period changes
  const fetchAll = useCallback(async () => {
    if (!selectedCompany) {
      setLoading(false);
      setIsRefreshing(false);
      return;
    }

    const isCompanySwitch = currentCompanyIdRef.current !== selectedCompany.company_id;
    currentCompanyIdRef.current = selectedCompany.company_id;

    // Show full workspace loading screen on company switch or initial load
    if (isCompanySwitch || !trading) {
      setLoading(true);
    } else {
      setIsRefreshing(true);
    }
    setIsCompareLoading(isCompareActive);
    setError(null);

    try {
      const companyId = selectedCompany.company_id;

      // STAGE 1: Fast Core Dashboard Cards (~400ms execution)
      const corePromises = [
        api.fetchTradingDetails(companyId, fromDate, toDate),
        api.fetchCashFlow(companyId, fromDate, toDate),
        api.fetchAssetsLiabilities(companyId, fromDate, toDate),
        api.fetchTrends(companyId, fromDate, toDate),
        api.fetchRatios(companyId, fromDate, toDate),
      ];

      const compCorePromises = isCompareActive ? [
        api.fetchTradingDetails(companyId, compareFromDate, compareToDate),
        api.fetchCashFlow(companyId, compareFromDate, compareToDate),
        api.fetchAssetsLiabilities(companyId, compareFromDate, compareToDate),
        api.fetchRatios(companyId, compareFromDate, compareToDate),
      ] : [];

      const coreResults = await Promise.all([
        ...corePromises,
        ...compCorePromises
      ]);

      setTrading(coreResults[0]);
      setCashFlow(coreResults[1]);
      setAssetsLiab(coreResults[2]);
      setTrends(coreResults[3]);
      setRatios(coreResults[4]);

      if (isCompareActive && coreResults.length >= 9) {
        setCompareTrading(coreResults[5]);
        setCompareCashFlow(coreResults[6]);
        setCompareAssetsLiab(coreResults[7]);
        setCompareRatios(coreResults[8]);
      } else {
        setCompareTrading(null);
        setCompareCashFlow(null);
        setCompareAssetsLiab(null);
        setCompareRatios(null);
      }

      // Turn off loading indicators immediately so main dashboard cards update in ~400ms!
      setLoading(false);
      setIsRefreshing(false);
      setIsCompareLoading(false);

      // STAGE 2: Background pre-warming for modals & drilldowns (fires silently without blocking dashboard)
      setTimeout(() => {
        api.fetchBalanceSheet(companyId, fromDate, toDate);
        api.fetchProfitLossBreakdown(companyId, fromDate, toDate);
        api.fetchGroupBreakdown(companyId, 'Current Assets', fromDate, toDate);
        api.fetchGroupBreakdown(companyId, 'Current Liabilities', fromDate, toDate);
        api.fetchGroupBreakdown(companyId, 'Sundry Debtors', fromDate, toDate);
        api.fetchGroupBreakdown(companyId, 'Sundry Creditors', fromDate, toDate);
        api.fetchGroupBreakdown(companyId, 'Cash-in-Hand', fromDate, toDate);
        api.fetchGroupBreakdown(companyId, 'Bank Accounts', fromDate, toDate);
        api.fetchCashFlowBreakdown(companyId, null, fromDate, toDate);
        api.fetchReceivablesPaymentPerformance(companyId, fromDate, toDate);

        if (isCompareActive) {
          api.fetchBalanceSheet(companyId, compareFromDate, compareToDate);
          api.fetchProfitLossBreakdown(companyId, compareFromDate, compareToDate);
          api.fetchGroupBreakdown(companyId, 'Current Assets', compareFromDate, compareToDate);
          api.fetchGroupBreakdown(companyId, 'Current Liabilities', compareFromDate, compareToDate);
          api.fetchGroupBreakdown(companyId, 'Sundry Debtors', compareFromDate, compareToDate);
          api.fetchGroupBreakdown(companyId, 'Sundry Creditors', compareFromDate, compareToDate);
          api.fetchGroupBreakdown(companyId, 'Cash-in-Hand', compareFromDate, compareToDate);
          api.fetchGroupBreakdown(companyId, 'Bank Accounts', compareFromDate, compareToDate);
          api.fetchCashFlowBreakdown(companyId, null, compareFromDate, compareToDate);
          api.fetchReceivablesPaymentPerformance(companyId, compareFromDate, compareToDate);
        }
      }, 100);

    } catch (err) {
      setError(err.message);
      setLoading(false);
      setIsRefreshing(false);
      setIsCompareLoading(false);
    }
  }, [selectedCompany, fromDate, toDate, isCompareActive, compareFromDate, compareToDate]);

  useEffect(() => {
    if (!selectedCompany) {
      setLoading(false);
      setIsRefreshing(false);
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
    isCompaniesLoading,
    isRefreshing,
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
