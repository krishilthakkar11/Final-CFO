import { BrowserRouter, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { ProtectedRoute, AdminRoute } from './components/ProtectedRoute';
import { DashboardProvider, useDashboard } from './hooks/useDashboardData';
import Sidebar from './components/Sidebar';
import HeaderBar from './components/HeaderBar';
import Overview from './pages/Overview';
import Accounts from './pages/Accounts';
import Ratios from './pages/Ratios';
import Reports from './pages/Reports';
import AgentPage from './pages/AgentPage';
import Login from './pages/Login';
import AdminPanel from './pages/AdminPanel';
import SelectCompany from './pages/SelectCompany';
import PresentationStudio from './pages/PresentationStudio';
import ForgotPassword from './pages/ForgotPassword';
import ResetPassword from './pages/ResetPassword';
import './index.css';

function MainAppLayout() {
  const { selectedCompany, loading, isCompaniesLoading } = useDashboard();
  const location = useLocation();
  const savedCompanyId = localStorage.getItem('selectedCompanyId');

  const isAgentPage = location.pathname.startsWith('/agent');

  // AI Agent Page supports General Mode (no company required)
  if (isAgentPage) {
    if (isCompaniesLoading) {
      return (
        <div className="min-h-screen bg-[#090d16] flex items-center justify-center">
          <div className="flex flex-col items-center gap-4">
            <svg className="animate-spin h-10 w-10 text-sky-400" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
            </svg>
            <span className="text-slate-400 text-sm font-semibold">Loading AI Agent...</span>
          </div>
        </div>
      );
    }
    return (
      <div className="flex h-screen bg-[#090d16] overflow-hidden">
        {selectedCompany && <Sidebar />}
        <div className={`${selectedCompany ? 'ml-[88px]' : 'ml-0'} flex-1 min-w-0 flex flex-col h-full transition-all duration-300`}>
          <Routes>
            <Route path="/agent" element={<AgentPage />} />
          </Routes>
        </div>
      </div>
    );
  }

  // For Financial Dashboard pages, require loading completion and selected company
  if (loading || isCompaniesLoading || (!selectedCompany && savedCompanyId)) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <svg className="animate-spin h-10 w-10 text-[#0d253d]" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
          </svg>
          <span className="text-slate-500 text-sm font-semibold">Loading your workspace...</span>
        </div>
      </div>
    );
  }

  // Force workspace selection if no company is selected and none saved
  if (!selectedCompany) {
    return <Navigate to="/select-company" replace />;
  }

  return (
    <div className="flex min-h-screen bg-[#f8fafc] relative overflow-x-hidden">
      {/* Ultra-Light Soft Ambient Background Glows */}
      <div className="absolute top-0 right-0 w-[600px] h-[600px] bg-sky-200/20 rounded-full filter blur-[160px] pointer-events-none z-0" />
      <div className="absolute top-[35%] left-[-60px] w-[550px] h-[550px] bg-indigo-100/25 rounded-full filter blur-[160px] pointer-events-none z-0" />
      <div className="absolute bottom-0 right-[15%] w-[600px] h-[600px] bg-sky-100/25 rounded-full filter blur-[160px] pointer-events-none z-0" />
      
      <Sidebar />
      <div className="ml-[88px] flex-1 min-w-0 flex flex-col relative z-10">
        <HeaderBar />
        <main className="p-6 md:p-8 flex-1 bg-gradient-to-b from-[#f5f9fd]/60 via-[#f0f6fc]/30 to-[#f8fafc]">
          <Routes>
            <Route path="/" element={<Overview />} />
            
            {/* Admin Management Panel */}
            <Route 
              path="/admin" 
              element={
                <AdminRoute>
                  <AdminPanel />
                </AdminRoute>
              } 
            />
            
            {/* Cash Flow Routes */}
            <Route path="/cash-flow" element={<Overview activeModal="cash-flow" />} />
            <Route path="/cash-flow/groups/:groupSlug" element={<Overview activeModal="cf-group-drilldown" />} />
            <Route path="/cash-flow/ledgers/:ledgerSlug" element={<Overview activeModal="cf-ledger-drilldown" />} />
            
            {/* Profit & Loss Routes */}
            <Route path="/profit-loss" element={<Overview activeModal="profit-loss" />} />
            <Route path="/profit-loss/groups/:groupSlug" element={<Overview activeModal="pl-group-drilldown" />} />
            <Route path="/profit-loss/ledgers/:ledgerSlug" element={<Overview activeModal="pl-ledger-drilldown" />} />
            
            {/* Balance Sheet Routes */}
            <Route path="/balance-sheet" element={<Overview activeModal="balance-sheet" />} />
            <Route path="/balance-sheet/groups/:groupSlug" element={<Overview activeModal="bs-group-drilldown" />} />
            <Route path="/balance-sheet/ledgers/:ledgerSlug" element={<Overview activeModal="bs-ledger-drilldown" />} />
            
            {/* Receivables Routes */}
            <Route path="/receivables" element={<Overview activeModal="receivables" />} />
            <Route path="/receivables/ledgers/:ledgerSlug" element={<Overview activeModal="rec-ledger-drilldown" />} />

            {/* Direct Group/Ledger Routes */}
            <Route path="/groups/:groupSlug" element={<Overview activeModal="group-drilldown" />} />
            <Route path="/ledgers/:ledgerSlug" element={<Overview activeModal="ledger-drilldown" />} />
            
            {/* Accounts Page Routes */}
            <Route path="/accounts" element={<Accounts />} />
            <Route path="/accounts/groups/:groupSlug" element={<Accounts activeModal="group-drilldown" />} />
            <Route path="/accounts/ledgers/:ledgerSlug" element={<Accounts activeModal="ledger-drilldown" />} />
            
            <Route path="/ratios" element={<Ratios />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/agent" element={<AgentPage />} />
            <Route path="/presentation-studio" element={<PresentationStudio />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Public login & recovery routes */}
          <Route path="/login" element={<Login />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/reset-password" element={<ResetPassword />} />
          
          {/* Guarded application routes */}
          <Route
            path="/*"
            element={
              <ProtectedRoute>
                <DashboardProvider>
                  <Routes>
                    <Route path="/select-company" element={<SelectCompany />} />
                    <Route path="/presentation-studio" element={<PresentationStudio />} />
                    <Route path="/*" element={<MainAppLayout />} />
                  </Routes>
                </DashboardProvider>
              </ProtectedRoute>
            }
          />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
