import { useState, useEffect } from 'react';
import { useDashboard } from '../hooks/useDashboardData';
import * as api from '../services/api';
import AuditModal from './AuditModal';

export default function AuditBadge() {
  const { selectedCompany, toDate, fromDate } = useDashboard();
  const [auditData, setAuditData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [isModalOpen, setIsModalOpen] = useState(false);

  useEffect(() => {
    if (!selectedCompany) return;

    let isMounted = true;
    setLoading(true);

    api.fetchAuditStatus(selectedCompany.company_id, toDate, fromDate)
      .then((data) => {
        if (isMounted) {
          setAuditData(data);
          setLoading(false);
        }
      })
      .catch((err) => {
        console.error("Audit Status fetch error:", err);
        if (isMounted) setLoading(false);
      });

    return () => {
      isMounted = false;
    };
  }, [selectedCompany, toDate, fromDate]);

  if (!selectedCompany || loading || !auditData) return null;

  const isVerified = auditData.is_verified;

  return (
    <>
      <button
        onClick={() => setIsModalOpen(true)}
        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold transition-all duration-200 border shadow-sm cursor-pointer ${
          isVerified
            ? 'bg-emerald-50 text-emerald-700 border-emerald-200 hover:bg-emerald-100'
            : 'bg-amber-50 text-amber-700 border-amber-200 hover:bg-amber-100'
        }`}
        title="Click to view full financial integrity audit"
      >
        <span className={`w-2 h-2 rounded-full ${isVerified ? 'bg-emerald-500 animate-pulse' : 'bg-amber-500 animate-pulse'}`} />
        {isVerified ? (
          <span>Data & Cash Flow Verified ✓</span>
        ) : (
          <span>Audit Alert ({auditData.discrepancy_count} Issues) ⚠️</span>
        )}
      </button>

      <AuditModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        auditData={auditData}
        companyName={selectedCompany?.name || 'Company'}
      />
    </>
  );
}
