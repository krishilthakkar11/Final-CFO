import React from 'react';
import { formatINR } from '../hooks/useDashboardData';

export default function AuditModal({ isOpen, onClose, auditData, companyName }) {
  if (!isOpen || !auditData) return null;

  const discrepancies = auditData.discrepancies || [];

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 backdrop-blur-sm p-4 animate-fade-in">
      <div className="bg-white rounded-xl shadow-2xl border border-slate-200 w-full max-w-3xl overflow-hidden flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="px-6 py-4 bg-slate-900 text-white flex items-center justify-between">
          <div>
            <span className="text-xs font-semibold tracking-wider text-slate-400 uppercase">
              RECONCILIATION & INTEGRITY AUDIT
            </span>
            <h2 className="text-lg font-bold text-white flex items-center gap-2">
              {companyName}
              {auditData.is_verified ? (
                <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                  100% Data & Cash Flow Verified ✅
                </span>
              ) : (
                <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-amber-500/20 text-amber-300 border border-amber-500/30">
                  {auditData.discrepancy_count} Audit Issues Detected ⚠️
                </span>
              )}
            </h2>
          </div>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-white/10 transition-colors text-xl leading-none"
          >
            &times;
          </button>
        </div>

        {/* Audit Metrics Banner */}
        <div className="grid grid-cols-3 divide-x divide-slate-100 bg-slate-50 border-b border-slate-200 py-3 text-center text-xs">
          <div>
            <span className="text-slate-500 block">Trial Balance Parity</span>
            <span className={`font-semibold ${auditData.trial_balance_diff === 0 ? 'text-emerald-600' : 'text-amber-600'}`}>
              {auditData.trial_balance_diff === 0 ? 'Matched (Rs. 0.00)' : `Diff: ${formatINR(auditData.trial_balance_diff)}`}
            </span>
          </div>
          <div>
            <span className="text-slate-500 block">Ground-Truth Cash Flow</span>
            <span className={`font-semibold ${auditData.cash_flow_diff === 0 ? 'text-emerald-600' : 'text-amber-600'}`}>
              {auditData.cash_flow_diff === 0 ? 'Matched (Rs. 0.00)' : `Diff: ${formatINR(auditData.cash_flow_diff)}`}
            </span>
          </div>
          <div>
            <span className="text-slate-500 block">P&L Formula Integrity</span>
            <span className={`font-semibold ${auditData.pl_formula_diff === 0 ? 'text-emerald-600' : 'text-amber-600'}`}>
              {auditData.pl_formula_diff === 0 ? 'Verified (Rs. 0.00)' : `Diff: ${formatINR(auditData.pl_formula_diff)}`}
            </span>
          </div>
        </div>

        {/* Body Content */}
        <div className="p-6 overflow-y-auto flex-1">
          {auditData.is_verified ? (
            <div className="py-12 text-center">
              <div className="w-16 h-16 bg-emerald-100 text-emerald-600 rounded-full flex items-center justify-center text-3xl mx-auto mb-4">
                ✓
              </div>
              <h3 className="text-base font-semibold text-slate-800">All Financial Metrics Verified 100%</h3>
              <p className="text-xs text-slate-500 max-w-md mx-auto mt-1">
                Trial balance debits & credits, cash flow bank movement, and group balances have passed all integrity checks down to Rs. 0.00.
              </p>
            </div>
          ) : (
            <div>
              <h3 className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-3">
                Discrepancy Details & Ground-Truth Mismatches
              </h3>
              <div className="border border-slate-200 rounded-lg overflow-hidden">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="bg-slate-100 text-slate-600 font-semibold border-b border-slate-200">
                      <th className="py-2.5 px-3">Category</th>
                      <th className="py-2.5 px-3">Item / Report</th>
                      <th className="py-2.5 px-3 text-right">Calculated</th>
                      <th className="py-2.5 px-3 text-right">Expected</th>
                      <th className="py-2.5 px-3 text-right">Difference</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {discrepancies.map((d, i) => (
                      <tr key={i} className="hover:bg-slate-50">
                        <td className="py-2.5 px-3 font-medium text-slate-700">
                          <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-600 border border-slate-200 text-[11px]">
                            {d.category}
                          </span>
                        </td>
                        <td className="py-2.5 px-3 text-slate-900 font-medium">{d.item_name}</td>
                        <td className="py-2.5 px-3 text-right font-mono text-slate-600">{formatINR(d.calculated_amount)}</td>
                        <td className="py-2.5 px-3 text-right font-mono text-slate-600">{formatINR(d.expected_amount)}</td>
                        <td className="py-2.5 px-3 text-right font-mono font-semibold text-amber-600">{formatINR(d.difference)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-3 bg-slate-50 border-t border-slate-200 flex justify-between items-center text-xs text-slate-500">
          <span>Audited at: {new Date(auditData.audited_at).toLocaleString()}</span>
          <button
            onClick={onClose}
            className="px-4 py-1.5 bg-slate-900 text-white rounded-lg hover:bg-slate-800 transition-colors font-medium"
          >
            Close Report
          </button>
        </div>
      </div>
    </div>
  );
}
