import { useState, useEffect, useCallback, useRef, createContext, useContext } from 'react';
import { useSearchParams } from 'react-router-dom';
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

/**
 * Helper to convert any string to a clean URL slug (e.g. "Current Assets" -> "current-assets")
 */
export function slugify(str) {
  if (!str) return '';
  return str
    .toLowerCase()
    .trim()
    .replace(/&/g, 'and')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

export function DashboardProvider({ children }) {
  const [searchParams, setSearchParams] = useSearchParams();

  // Company state
  const [companies, setCompanies] = useState([]);
  const [isCompaniesLoading, setIsCompaniesLoading] = useState(true);
  const [selectedCompany, setSelectedCompanyState] = useState(null);

  const setSelectedCompany = (company) => {
    if (selectedCompany && company && selectedCompany.company_id !== company.company_id) {
      api.clearClientCache();
    }
    const isSameCompany = selectedCompany && company && selectedCompany.company_id === company.company_id;
    setSelectedCompanyState(company);
    setLoading(company ? true : false);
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
    if (isSameCompany) {
      fetchAll();
    }
  };

  // Period state - check query params first for fy (e.g. fy=25-26) or from/to
  const urlFy = searchParams.get('fy');
  const urlFrom = searchParams.get('from');
  const urlTo = searchParams.get('to');

  let initialFrom = '2025-04-01';
  let initialTo = '2026-03-31';
  let initialPreset = 'FY 25-26';

  if (urlFy === '25-26' || urlFy === '2025-26') {
    initialFrom = '2025-04-01';
    initialTo = '2026-03-31';
    initialPreset = 'FY 25-26';
  } else if (urlFy === '24-25' || urlFy === '2024-25') {
    initialFrom = '2024-04-01';
    initialTo = '2025-03-31';
    initialPreset = 'FY 24-25';
  } else if (urlFy === '23-24' || urlFy === '2023-24') {
    initialFrom = '2023-04-01';
    initialTo = '2024-03-31';
    initialPreset = 'FY 23-24';
  } else if (urlFy === '22-23' || urlFy === '2022-23') {
    initialFrom = '2022-04-01';
    initialTo = '2023-03-31';
    initialPreset = 'FY 22-23';
  } else if (urlFrom && urlTo) {
    initialFrom = urlFrom;
    initialTo = urlTo;
    initialPreset = 'Custom';
  }

  const [fromDate, setFromDate] = useState(initialFrom);
  const [toDate, setToDate] = useState(initialTo);
  const [activePreset, setActivePreset] = useState(initialPreset);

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

  // Helper to match company by slug or ID
  const matchCompanyBySlug = (data, searchParam) => {
    if (!searchParam) return null;
    const cleanSearch = slugify(searchParam);
    return data.find((c) => 
      c.company_id === searchParam || 
      c.company_id.startsWith(searchParam) ||
      slugify(c.name) === cleanSearch ||
      slugify(c.name).includes(cleanSearch)
    );
  };

  // Load companies on mount & apply company from URL query param if present
  useEffect(() => {
    setIsCompaniesLoading(true);
    api.fetchCompanies()
      .then((data) => {
        setCompanies(data);
        setIsCompaniesLoading(false);
        const urlCompanyParam = searchParams.get('company');
        const found = matchCompanyBySlug(data, urlCompanyParam);
        if (found) {
          setSelectedCompanyState(found);
          return;
        }
        const savedCompanyId = localStorage.getItem('selectedCompanyId');
        if (savedCompanyId) {
          const foundSaved = data.find((c) => c.company_id === savedCompanyId);
          if (foundSaved) {
            setSelectedCompanyState(foundSaved);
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

      // STAGE 1 & STAGE 2: Guaranteed Full Warmup (Core Cards + Modal Drilldowns Pre-cached)
      const warmupPromise = api.fetchWorkspaceWarmup(companyId, fromDate, toDate);
      const prewarmPromise = api.fetchPrewarmDrilldowns(companyId, fromDate, toDate);

      const compWarmupPromise = isCompareActive ? api.fetchWorkspaceWarmup(companyId, compareFromDate, compareToDate) : null;
      const compPrewarmPromise = isCompareActive ? api.fetchPrewarmDrilldowns(companyId, compareFromDate, compareToDate) : null;

      const [warmupData, prewarmData, compWarmupData, compPrewarmData] = await Promise.all([
        warmupPromise,
        prewarmPromise,
        compWarmupPromise,
        compPrewarmPromise
      ]);

      if (warmupData) {
        setTrading(warmupData.trading || { sales_accounts: 0, purchase_accounts: 0, direct_expenses: 0, gross_profit: 0, net_profit: 0 });
        setCashFlow(warmupData.cash_flow || { inflow: 0, outflow: 0, net_flow: 0 });
        setAssetsLiab(warmupData.assets_liabilities || { current_assets: 0, current_liabilities: 0, cash_in_hand: 0, bank_accounts: 0 });
        setTrends(warmupData.trends || []);
        setRatios(warmupData.ratios || {});
      }

      if (isCompareActive && compWarmupData) {
        setCompareTrading(compWarmupData.trading);
        setCompareCashFlow(compWarmupData.cash_flow);
        setCompareAssetsLiab(compWarmupData.assets_liabilities);
        setCompareRatios(compWarmupData.ratios);
      } else {
        setCompareTrading(null);
        setCompareCashFlow(null);
        setCompareAssetsLiab(null);
        setCompareRatios(null);
      }

      console.log(`[PERF PROOF] Workspace & All Modals 100% Cached at: ${new Date().toLocaleTimeString()}.${new Date().getMilliseconds()}ms`);

      // Hide workspace loading screen ONLY after 100% of modals are guaranteed cached in client memory! (~2.0s total)
      setLoading(false);
      setIsRefreshing(false);
      setIsCompareLoading(false);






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

  const getCurrentYearDates = useCallback(() => {
    let refDate = new Date();
    if (selectedCompany && selectedCompany.latest_voucher_date) {
      const parsed = new Date(selectedCompany.latest_voucher_date);
      if (!isNaN(parsed.getTime())) {
        refDate = parsed;
      }
    } else if (selectedCompany && selectedCompany.last_sync_time) {
      const parsed = new Date(selectedCompany.last_sync_time);
      if (!isNaN(parsed.getTime())) {
        refDate = parsed;
      }
    }

    const year = refDate.getFullYear();
    const month = refDate.getMonth() + 1; // 1-12
    const day = refDate.getDate();

    const fyStartYear = month >= 4 ? year : year - 1;
    const fromDate = `${fyStartYear}-04-01`;

    const daysInRefMonth = new Date(year, month, 0).getDate();
    let targetMonthDate;

    if (day >= daysInRefMonth) {
      targetMonthDate = new Date(year, month, 0);
    } else {
      targetMonthDate = new Date(year, month - 1, 0);
    }

    const yyyy = targetMonthDate.getFullYear();
    const mm = String(targetMonthDate.getMonth() + 1).padStart(2, '0');
    const dd = String(targetMonthDate.getDate()).padStart(2, '0');
    let toDate = `${yyyy}-${mm}-${dd}`;

    if (toDate < fromDate) {
      toDate = `${fyStartYear}-04-30`;
    }

    return { fromDate, toDate };
  }, [selectedCompany]);

  // Period presets
  const setPreset = useCallback((preset) => {
    setActivePreset(preset);
    switch (preset) {
      case 'Current Year': {
        const { fromDate: cFrom, toDate: cTo } = getCurrentYearDates();
        setFromDate(cFrom);
        setToDate(cTo);
        break;
      }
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
  }, [getCurrentYearDates]);

  const setCustomDates = useCallback((from, to) => {
    setActivePreset(null);
    setFromDate(from);
    setToDate(to);
  }, []);

  // Comparison presets
  const setComparePreset = useCallback((preset) => {
    setCompareActivePreset(preset);
    switch (preset) {
      case 'Current Year': {
        const { fromDate: cFrom, toDate: cTo } = getCurrentYearDates();
        setCompareFromDate(cFrom);
        setCompareToDate(cTo);
        break;
      }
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

  const buildContextUrl = useCallback((basePath, extraParams = {}) => {
    const params = new URLSearchParams();
    if (selectedCompany) {
      params.set('company', slugify(selectedCompany.name));
    }
    if (activePreset && activePreset !== 'Custom') {
      const fySlug = activePreset.replace('FY ', '').replace('20', '');
      params.set('fy', fySlug.toLowerCase());
    } else {
      if (fromDate) params.set('from', fromDate);
      if (toDate) params.set('to', toDate);
    }
    Object.entries(extraParams).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') {
        params.set(k, v);
      }
    });
    const qs = params.toString();
    return qs ? `${basePath}?${qs}` : basePath;
  }, [selectedCompany, activePreset, fromDate, toDate]);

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
    buildContextUrl,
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
