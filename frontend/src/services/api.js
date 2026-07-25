const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

// Client-side in-memory cache map for SWR (Stale-While-Revalidate)
const clientCache = new Map();

// Hydrate clientCache from sessionStorage if available
try {
  const stored = sessionStorage.getItem('cfo_client_cache');
  if (stored) {
    const parsed = JSON.parse(stored);
    const now = Date.now();
    const SIX_HOURS_MS = 6 * 60 * 60 * 1000;
    Object.entries(parsed).forEach(([url, entry]) => {
      if (entry && entry.timestamp && (now - entry.timestamp < SIX_HOURS_MS)) {
        clientCache.set(url, entry);
      }
    });
  }
} catch (e) {
  // Ignore parsing or storage issues silently
}

function persistCache() {
  try {
    const cacheObj = {};
    // Keep up to 100 recent entries to stay well within sessionStorage limit
    const entries = Array.from(clientCache.entries()).slice(-100);
    entries.forEach(([url, entry]) => {
      cacheObj[url] = entry;
    });
    sessionStorage.setItem('cfo_client_cache', JSON.stringify(cacheObj));
  } catch (e) {
    // Ignore quota errors
  }
}

/**
 * Generic fetch wrapper with error handling & SWR client caching.
 */
async function request(endpoint, params = {}, options = {}) {
  const url = new URL(`${BASE_URL}${endpoint}`);
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null) {
      url.searchParams.append(key, value);
    }
  });

  const urlString = url.toString();
  const isGet = !options.method || options.method.toUpperCase() === 'GET';

  // Return cached result instantly (0ms) if fresh within 6 hours (21,600,000 ms), then revalidate in background
  const SIX_HOURS_MS = 6 * 60 * 60 * 1000;
  if (isGet && clientCache.has(urlString)) {
    const cachedEntry = clientCache.get(urlString);
    if (Date.now() - cachedEntry.timestamp < SIX_HOURS_MS) {
      // Trigger silent background revalidation
      fetch(urlString, {
        ...options,
        credentials: 'include',
        headers: { 'Content-Type': 'application/json', ...options.headers },
      })
        .then((res) => (res.ok ? res.json() : null))
        .then((data) => {
          if (data) {
            clientCache.set(urlString, { data, timestamp: Date.now() });
            persistCache();
          }
        })
        .catch(() => {});

      return cachedEntry.data;
    }
  }

  const fetchOptions = {
    ...options,
    credentials: 'include', // Include credentials like cookies
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  };

  const response = await fetch(urlString, fetchOptions);
  
  // For HTTP 204 No Content, return null instead of trying to parse JSON
  if (response.status === 204) {
    return null;
  }
  
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Network error' }));
    throw new Error(error.detail || `API Error: ${response.status}`);
  }

  const data = await response.json();
  if (isGet && data) {
    clientCache.set(urlString, { data, timestamp: Date.now() });
    persistCache();
  }
  return data;
}

// --- Analytics Endpoints ---

export function fetchTradingDetails(companyId, fromDate, toDate) {
  return request('/analytics/trading-details', {
    company_id: companyId,
    from_date: fromDate,
    to_date: toDate,
  });
}

export function fetchCashFlow(companyId, fromDate, toDate) {
  return request('/analytics/cash-flow', {
    company_id: companyId,
    from_date: fromDate,
    to_date: toDate,
  });
}

export function fetchAssetsLiabilities(companyId, fromDate, toDate) {
  return request('/analytics/assets-liabilities', {
    company_id: companyId,
    from_date: fromDate,
    to_date: toDate,
  });
}

export function fetchTrends(companyId, fromDate, toDate) {
  return request('/analytics/sales-purchase-trends', {
    company_id: companyId,
    from_date: fromDate,
    to_date: toDate,
  });
}

export function fetchRatios(companyId, fromDate, toDate) {
  return request('/analytics/ratios', {
    company_id: companyId,
    from_date: fromDate,
    to_date: toDate,
  });
}

// --- Drill-Down Endpoints ---

export function fetchCompanies() {
  return request('/drill-down/companies');
}

export function fetchGroupBreakdown(companyId, groupName, fromDate, toDate) {
  return request('/drill-down/group-breakdown', {
    company_id: companyId,
    group_name: groupName,
    from_date: fromDate,
    to_date: toDate,
  });
}

export function fetchLedgerVouchers(companyId, ledgerName, fromDate, toDate) {
  return request('/drill-down/ledger-vouchers', {
    company_id: companyId,
    ledger_name: ledgerName,
    from_date: fromDate,
    to_date: toDate,
  });
}

export function fetchLedgerMonthlySummary(companyId, ledgerName, fromDate, toDate) {
  return request('/drill-down/ledger-monthly-summary', {
    company_id: companyId,
    ledger_name: ledgerName,
    from_date: fromDate,
    to_date: toDate,
  });
}

export function fetchReceivablesPayables(companyId, toDate) {
  return request('/drill-down/receivables-payables', {
    company_id: companyId,
    to_date: toDate,
  });
}

export function fetchBankAccounts(companyId, toDate) {
  return request('/drill-down/bank-accounts', {
    company_id: companyId,
    to_date: toDate,
  });
}

export function fetchInventoryDetails(companyId, fromDate, toDate) {
  return request('/drill-down/inventory-details', {
    company_id: companyId,
    from_date: fromDate,
    to_date: toDate,
  });
}

export function fetchCashFlowMonthly(companyId, fromDate, toDate) {
  return request('/drill-down/cash-flow-monthly', {
    company_id: companyId,
    from_date: fromDate,
    to_date: toDate,
  });
}

export function fetchCashFlowBreakdown(companyId, groupName, fromDate, toDate) {
  return request('/drill-down/cash-flow-breakdown', {
    company_id: companyId,
    group_name: groupName,
    from_date: fromDate,
    to_date: toDate,
  });
}

export function fetchLedgerCashFlowMonthly(companyId, ledgerName, fromDate, toDate) {
  return request('/drill-down/ledger-cash-flow-monthly', {
    company_id: companyId,
    ledger_name: ledgerName,
    from_date: fromDate,
    to_date: toDate,
  });
}

export function fetchReceivablesPaymentPerformance(companyId, fromDate, toDate) {
  return request('/drill-down/receivables-payment-performance', {
    company_id: companyId,
    from_date: fromDate,
    to_date: toDate,
  });
}

export function fetchBalanceSheet(companyId, fromDate, toDate) {
  return request('/drill-down/balance-sheet', {
    company_id: companyId,
    from_date: fromDate,
    to_date: toDate,
  });
}

export function fetchProfitLossBreakdown(companyId, fromDate, toDate) {
  return request('/drill-down/profit-loss-breakdown', {
    company_id: companyId,
    from_date: fromDate,
    to_date: toDate,
  });
}

export function login(username, password) {
  return request('/auth/login', {}, {
    method: 'POST',
    body: JSON.stringify({ username, password })
  });
}

export function logout() {
  return request('/auth/logout', {}, { method: 'POST' });
}

export function fetchMe() {
  return request('/auth/me');
}

export function forgotPassword(email) {
  return request('/auth/forgot-password', {}, {
    method: 'POST',
    body: JSON.stringify({ email }),
  });
}

export function resetPassword(token, password) {
  return request('/auth/reset-password', {}, {
    method: 'POST',
    body: JSON.stringify({ token, password }),
  });
}

export function fetchUsers() {
  return request('/users');
}

export function createUser(userData) {
  return request('/users', {}, {
    method: 'POST',
    body: JSON.stringify(userData)
  });
}

export function deleteUser(userId) {
  return request(`/users/${userId}`, {}, { method: 'DELETE' });
}

export function updateUserCompanies(userId, companyIds) {
  return request(`/users/${userId}/companies`, {}, {
    method: 'POST',
    body: JSON.stringify({ company_ids: companyIds })
  });
}

export function fetchUserCompanies(userId) {
  return request(`/users/${userId}/companies`);
}
