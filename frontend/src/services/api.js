const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

// Client-side in-memory cache map for SWR (Stale-While-Revalidate)
const clientCache = new Map();
const companySyncTimestamps = new Map();
const lastSyncCheckTime = new Map();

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
  const compId = params.company_id;

  // Periodically check if company's sync version updated on backend
  if (isGet && compId && endpoint !== '/analytics/sync-version') {
    const lastChecked = lastSyncCheckTime.get(compId) || 0;
    if (Date.now() - lastChecked > 2000) { // Check every 2 seconds
      lastSyncCheckTime.set(compId, Date.now());
      try {
        const syncUrl = new URL(`${BASE_URL}/analytics/sync-version`);
        syncUrl.searchParams.append('company_id', compId);
        const syncRes = await fetch(syncUrl.toString(), { credentials: 'include' });
        if (syncRes.ok) {
          const syncData = await syncRes.json();
          const serverLastSync = syncData?.last_sync_time;
          const knownLastSync = companySyncTimestamps.get(compId);
          if (knownLastSync !== undefined && serverLastSync && knownLastSync !== serverLastSync) {
            console.log(`⚡ [NEW SYNC DETECTED] Purging client cache for company ${compId}`);
            clientCache.clear();
          }
          if (serverLastSync) {
            companySyncTimestamps.set(compId, serverLastSync);
          }
        }
      } catch (e) {
        // Silently catch network errors during sync check
      }
    }
  }


  const isAgentEndpoint = endpoint.startsWith('/agent/');

  // Return cached result instantly (0ms) for main workspace cards and modal drilldowns
  if (isGet && !isAgentEndpoint && clientCache.has(urlString)) {
    const cachedEntry = clientCache.get(urlString);
    const isEmptyArray = Array.isArray(cachedEntry?.data) && cachedEntry.data.length === 0;
    if (!isEmptyArray) {
      console.log(`⚡ [0ms INSTANT CLIENT CACHE HIT] ${endpoint} served at: ${new Date().toLocaleTimeString()}.${new Date().getMilliseconds()}ms`);
      // Trigger silent background revalidation
      fetch(urlString, {
        ...options,
        credentials: 'include',
        headers: { 'Content-Type': 'application/json', ...options.headers },
      })
        .then((res) => (res.ok ? res.json() : null))
        .then((data) => {
          if (data && !(Array.isArray(data) && data.length === 0)) {
            clientCache.set(urlString, { data, timestamp: Date.now() });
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
  
  // Detect server restarts via X-Server-Boot-ID header and purge clientCache automatically
  const bootId = response.headers.get('X-Server-Boot-ID');
  if (bootId) {
    if (currentBootId && currentBootId !== bootId) {
      console.log('🔄 Server restart detected! Automatically purging client cache...');
      clientCache.clear();
    }
    currentBootId = bootId;
  }
  
  // For HTTP 204 No Content, return null instead of trying to parse JSON
  if (response.status === 204) {
    return null;
  }
  
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Network error' }));
    throw new Error(error.detail || `API Error: ${response.status}`);
  }

  const data = await response.json();
  const isEmptyData = Array.isArray(data) && data.length === 0;
  if (isGet && !isAgentEndpoint && data && !isEmptyData) {
    clientCache.set(urlString, { data, timestamp: Date.now() });
  }
  return data;
}

let currentBootId = null;

export function clearClientCache() {
  clientCache.clear();
  console.log('⚡ [CLIENT CACHE CLEARED]');
}

// --- Analytics Endpoints ---

export function fetchSyncVersion(companyId) {
  return request('/analytics/sync-version', { company_id: companyId });
}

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

export function primeClientCache(endpoint, params, data) {
  if (!data) return;
  const url = new URL(`${BASE_URL}${endpoint}`);
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null) {
      url.searchParams.append(key, value);
    }
  });
  clientCache.set(url.toString(), { data, timestamp: Date.now() });
}

export async function fetchWorkspaceWarmup(companyId, fromDate, toDate) {

  const data = await request('/analytics/workspace-warmup', {
    company_id: companyId,
    from_date: fromDate,
    to_date: toDate,
  });

  if (data) {
    primeClientCache('/analytics/trading', { company_id: companyId, from_date: fromDate, to_date: toDate }, data.trading);
    primeClientCache('/analytics/cash-flow', { company_id: companyId, from_date: fromDate, to_date: toDate }, data.cash_flow);
    primeClientCache('/analytics/assets-liabilities', { company_id: companyId, from_date: fromDate, to_date: toDate }, data.assets_liabilities);
    primeClientCache('/analytics/sales-purchase-trends', { company_id: companyId, from_date: fromDate, to_date: toDate }, data.trends);
    primeClientCache('/analytics/ratios', { company_id: companyId, from_date: fromDate, to_date: toDate }, data.ratios);

    primeClientCache('/drill-down/balance-sheet', { company_id: companyId, from_date: fromDate, to_date: toDate }, data.balance_sheet);
    primeClientCache('/drill-down/profit-loss', { company_id: companyId, from_date: fromDate, to_date: toDate }, data.profit_loss);

    if (data.group_breakdowns) {
      Object.entries(data.group_breakdowns).forEach(([groupName, groupData]) => {
        primeClientCache('/drill-down/group-breakdown', { company_id: companyId, group_name: groupName, from_date: fromDate, to_date: toDate }, groupData);
      });
    }

    primeClientCache('/drill-down/cash-flow-breakdown', { company_id: companyId, group_name: null, from_date: fromDate, to_date: toDate }, data.cash_flow_breakdown);
    primeClientCache('/drill-down/receivables-payment-performance', { company_id: companyId, from_date: fromDate, to_date: toDate }, data.receivables_performance);
  }

  return data;
}


// --- Drill-Down Endpoints ---

export function fetchCompanies() {
  return request('/drill-down/companies');
}

export function fetchGroupBreakdown(companyId, groupName, fromDate, toDate, includeZeroBalance = false) {
  return request('/drill-down/group-breakdown', {
    company_id: companyId,
    group_name: groupName,
    from_date: fromDate,
    to_date: toDate,
    include_zero_balance: includeZeroBalance,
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

export function fetchCashFlowBreakdown(companyId, groupName, fromDate, toDate, includeZeroBalance = false) {
  return request('/drill-down/cash-flow-breakdown', {
    company_id: companyId,
    group_name: groupName,
    from_date: fromDate,
    to_date: toDate,
    include_zero_balance: includeZeroBalance,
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

export async function fetchPrewarmDrilldowns(companyId, fromDate, toDate) {
  try {
    const data = await request('/drill-down/prewarm', {
      company_id: companyId,
      from_date: fromDate,
      to_date: toDate,
    });

    if (data) {
      primeClientCache('/drill-down/balance-sheet', { company_id: companyId, from_date: fromDate, to_date: toDate }, data.balance_sheet);
      primeClientCache('/drill-down/profit-loss-breakdown', { company_id: companyId, from_date: fromDate, to_date: toDate }, data.profit_loss);

      if (data.group_breakdowns) {
        Object.entries(data.group_breakdowns).forEach(([groupName, groupData]) => {
          primeClientCache('/drill-down/group-breakdown', { company_id: companyId, group_name: groupName, from_date: fromDate, to_date: toDate, include_zero_balance: false }, groupData);
        });
      }

      primeClientCache('/drill-down/cash-flow-breakdown', { company_id: companyId, group_name: null, from_date: fromDate, to_date: toDate, include_zero_balance: false }, data.cash_flow_breakdown);
    }

    return data;
  } catch (err) {
    console.warn('⚠️ Background drilldown prewarm skipped:', err?.message || err);
    return null;
  }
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

export function updateProfilePicture(avatarUrl) {
  return request('/auth/profile-picture', {}, {
    method: 'PUT',
    body: JSON.stringify({ avatar_url: avatarUrl }),
  });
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


// --- PDF Export Endpoints ---

/**
 * Trigger browser download from a blob response.
 */
function triggerBlobDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

/**
 * Export single-period PDF. Downloads directly.
 */
export async function exportPDF(companyId, fromDate, toDate) {
  const url = new URL(`${BASE_URL}/export/pdf`);
  url.searchParams.append('company_id', companyId);
  url.searchParams.append('from_date', fromDate);
  url.searchParams.append('to_date', toDate);

  const response = await fetch(url.toString(), {
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Export failed' }));
    throw new Error(error.detail || `Export Error: ${response.status}`);
  }

  const blob = await response.blob();
  const disposition = response.headers.get('Content-Disposition') || '';
  const filenameMatch = disposition.match(/filename="?(.+?)"?$/);
  const filename = filenameMatch ? filenameMatch[1] : 'Financial_Report.pdf';
  triggerBlobDownload(blob, filename);
}

/**
 * Export comparison PDF (Period A vs Period B).
 */
export async function exportComparePDF(companyId, fromA, toA, fromB, toB) {
  const url = new URL(`${BASE_URL}/export/pdf-compare`);
  url.searchParams.append('company_id', companyId);
  url.searchParams.append('from_date_a', fromA);
  url.searchParams.append('to_date_a', toA);
  url.searchParams.append('from_date_b', fromB);
  url.searchParams.append('to_date_b', toB);

  const response = await fetch(url.toString(), {
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Export failed' }));
    throw new Error(error.detail || `Export Error: ${response.status}`);
  }

  const blob = await response.blob();
  const disposition = response.headers.get('Content-Disposition') || '';
  const filenameMatch = disposition.match(/filename="?(.+?)"?$/);
  const filename = filenameMatch ? filenameMatch[1] : 'Comparison_Report.pdf';
  triggerBlobDownload(blob, filename);
}

/**
 * Export multiple periods as a ZIP (or single PDF if only one period).
 */
export async function exportMultiPDF(companyId, periods) {
  const response = await fetch(`${BASE_URL}/export/pdf-multi`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      company_id: companyId,
      periods: periods.map(p => ({ from_date: p.fromDate, to_date: p.toDate })),
    }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Export failed' }));
    throw new Error(error.detail || `Export Error: ${response.status}`);
  }

  const blob = await response.blob();
  const disposition = response.headers.get('Content-Disposition') || '';
  const filenameMatch = disposition.match(/filename="?(.+?)"?$/);
  const contentType = response.headers.get('Content-Type') || '';
  
  let filename;
  if (filenameMatch) {
    filename = filenameMatch[1];
  } else if (contentType.includes('zip')) {
    filename = 'Financial_Reports.zip';
  } else {
    filename = 'Financial_Report.pdf';
  }
  
  triggerBlobDownload(blob, filename);
}

// ─── Reports API ─────────────────────────────────────────────────────────────

export async function generateReport(companyId, reportType, fromDate, toDate, forceRegenerate = false) {
  return request('/reports/generate', {}, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      company_id: companyId,
      report_type: reportType,
      from_date: fromDate,
      to_date: toDate,
      force_regenerate: forceRegenerate,
    }),
  });
}

export async function listReports(companyId) {
  return request('/reports/list', { company_id: companyId });
}

export async function getReport(reportId) {
  return request(`/reports/${reportId}`);
}

export async function downloadReportPdf(reportId) {
  const url = `${BASE_URL}/reports/${reportId}/pdf`;
  const response = await fetch(url, { credentials: 'include' });
  if (!response.ok) throw new Error('Failed to download PDF');
  
  const blob = await response.blob();
  const disposition = response.headers.get('Content-Disposition') || '';
  const filenameMatch = disposition.match(/filename="?([^";]+)"?/);
  const filename = filenameMatch ? filenameMatch[1] : `Report_${reportId}.pdf`;
  
  triggerBlobDownload(blob, filename);
}

export async function deleteReport(reportId) {
  return request(`/reports/${reportId}`, {}, {
    method: 'DELETE',
  });
}

// ─── AI Agent API ────────────────────────────────────────────────────────────

export async function agentChat(companyId, prompt, agent = 'auto', conversationId = null, fileRefs = null, signal = null) {
  return request('/agent/chat', {}, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    signal,
    body: JSON.stringify({
      company_id: companyId,
      prompt,
      agent,
      conversation_id: conversationId,
      file_refs: fileRefs,
    }),
  });
}

export async function uploadAgentFile(companyId, file, conversationId = null) {
  const formData = new FormData();
  formData.append('file', file);
  if (companyId && companyId !== 'general') {
    formData.append('company_id', companyId);
  }
  if (conversationId) {
    formData.append('conversation_id', conversationId);
  }

  const res = await fetch(`${BASE_URL}/agent/upload`, {
    method: 'POST',
    body: formData,
    credentials: 'include',
  });

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || 'File upload failed');
  }

  return res.json();
}

export async function getAgentConversations(companyId) {
  const params = companyId && companyId !== 'general' ? { company_id: companyId } : {};
  return request('/agent/conversations', params);
}

export async function getAgentMessages(conversationId) {
  return request(`/agent/conversations/${conversationId}/messages`);
}

export async function updateAgentConversation(conversationId, title) {
  return request(`/agent/conversations/${conversationId}`, {}, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title }),
  });
}

export async function deleteAgentConversation(conversationId) {
  return request(`/agent/conversations/${conversationId}`, {}, {
    method: 'DELETE',
  });
}

export async function translateMessage(text, targetLang = 'gu') {
  return request('/agent/translate', {}, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, target_lang: targetLang }),
  });
}

export async function getAgentUsageStats() {
  return request('/agent/usage-stats');
}
