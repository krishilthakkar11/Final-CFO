import { useState, useRef, useEffect } from 'react';
import { useDashboard } from '../hooks/useDashboardData';
import * as api from '../services/api';

const FY_PERIODS = [
  { label: 'FY 25-26', fromDate: '2025-04-01', toDate: '2026-03-31' },
  { label: 'FY 24-25', fromDate: '2024-04-01', toDate: '2025-03-31' },
  { label: 'FY 23-24', fromDate: '2023-04-01', toDate: '2024-03-31' },
  { label: 'FY 22-23', fromDate: '2022-04-01', toDate: '2023-03-31' },
  { label: 'FY 21-22', fromDate: '2021-04-01', toDate: '2022-03-31' },
  { label: 'FY 20-21', fromDate: '2020-04-01', toDate: '2021-03-31' },
];

export default function ExportDropdown({ onClose }) {
  const {
    selectedCompany,
    fromDate,
    toDate,
    activePreset,
    isCompareActive,
    compareFromDate,
    compareToDate,
  } = useDashboard();

  const dropdownRef = useRef(null);
  const [isExporting, setIsExporting] = useState(false);
  const [error, setError] = useState(null);

  // Track which FY periods are selected for multi-export
  const [selectedPeriods, setSelectedPeriods] = useState(() => {
    // Pre-select the current active period
    const initial = new Set();
    const match = FY_PERIODS.find(p => p.label === activePreset);
    if (match) initial.add(match.label);
    else initial.add('__custom__');
    return initial;
  });

  // Close on outside click
  useEffect(() => {
    function handleClickOutside(e) {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        onClose();
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [onClose]);

  const togglePeriod = (label) => {
    setSelectedPeriods(prev => {
      const next = new Set(prev);
      if (next.has(label)) next.delete(label);
      else next.add(label);
      return next;
    });
  };

  const handleExport = async () => {
    if (!selectedCompany) return;
    setIsExporting(true);
    setError(null);

    try {
      if (isCompareActive) {
        // Compare mode → single comparison PDF
        await api.exportComparePDF(
          selectedCompany.company_id,
          fromDate, toDate,
          compareFromDate, compareToDate
        );
      } else if (selectedPeriods.size === 1) {
        // Single period
        const selected = [...selectedPeriods][0];
        if (selected === '__custom__') {
          await api.exportPDF(selectedCompany.company_id, fromDate, toDate);
        } else {
          const period = FY_PERIODS.find(p => p.label === selected);
          if (period) {
            await api.exportPDF(selectedCompany.company_id, period.fromDate, period.toDate);
          }
        }
      } else {
        // Multiple periods → ZIP
        const periods = [];
        for (const label of selectedPeriods) {
          if (label === '__custom__') {
            periods.push({ fromDate, toDate });
          } else {
            const period = FY_PERIODS.find(p => p.label === label);
            if (period) periods.push(period);
          }
        }
        await api.exportMultiPDF(selectedCompany.company_id, periods);
      }
      onClose();
    } catch (err) {
      setError(err.message || 'Export failed');
    } finally {
      setIsExporting(false);
    }
  };

  const currentPeriodLabel = activePreset || `${fromDate} to ${toDate}`;

  return (
    <div
      ref={dropdownRef}
      className="absolute right-0 top-full mt-2 w-72 bg-white border border-[#e3e8ee] rounded-xl shadow-xl z-[200] overflow-hidden animate-slideDown"
    >
      {/* Header */}
      <div className="px-4 py-3 bg-[#f6f9fc] border-b border-[#e3e8ee]">
        <div className="flex items-center justify-between">
          <span className="text-xs font-bold text-[#0d253d] uppercase tracking-wider">Export PDF</span>
          <button
            onClick={onClose}
            className="text-[#64748d] hover:text-[#0d253d] transition-colors"
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>
        <p className="text-[10px] text-[#64748d] mt-1">
          {selectedCompany?.name || 'No company selected'}
        </p>
      </div>

      {/* Compare mode info */}
      {isCompareActive ? (
        <div className="px-4 py-3 border-b border-[#e3e8ee]">
          <div className="flex items-center gap-2 mb-2">
            <span className="w-2 h-2 rounded-full bg-[#0d253d] animate-pulse" />
            <span className="text-xs font-semibold text-slate-700">Compare Mode Active</span>
          </div>
          <p className="text-[10px] text-[#64748d]">
            A single comparison PDF will be generated with both periods side-by-side.
          </p>
          <div className="mt-2 space-y-1">
            <div className="text-[10px] font-medium text-[#0d253d]">
              Period A: {fromDate} → {toDate}
            </div>
            <div className="text-[10px] font-medium text-[#0d253d] font-bold">
              Period B: {compareFromDate} → {compareToDate}
            </div>
          </div>
        </div>
      ) : (
        /* Period selection checkboxes */
        <div className="px-4 py-3 border-b border-[#e3e8ee] max-h-52 overflow-y-auto">
          <p className="text-[10px] text-[#64748d] mb-2 font-semibold uppercase tracking-wider">
            Select Periods to Export
          </p>

          {/* Custom period (if active and not matching a preset) */}
          {!activePreset && (
            <label className="flex items-center gap-2.5 py-1.5 cursor-pointer group">
              <input
                type="checkbox"
                className="w-3.5 h-3.5 rounded text-[#0d253d] border-slate-300 accent-[#0d253d]"
                checked={selectedPeriods.has('__custom__')}
                onChange={() => togglePeriod('__custom__')}
              />
              <span className="text-xs text-[#0d253d] font-medium group-hover:text-[#0d253d] transition-colors">
                Custom: {fromDate} to {toDate}
              </span>
            </label>
          )}

          {FY_PERIODS.map((fy) => (
            <label key={fy.label} className="flex items-center gap-2.5 py-1.5 cursor-pointer group">
              <input
                type="checkbox"
                className="w-3.5 h-3.5 rounded text-[#0d253d] border-slate-300 accent-[#0d253d]"
                checked={selectedPeriods.has(fy.label)}
                onChange={() => togglePeriod(fy.label)}
              />
              <span className={`text-xs font-medium transition-colors ${
                selectedPeriods.has(fy.label) 
                  ? 'text-[#0d253d]' 
                  : 'text-[#64748d] group-hover:text-[#0d253d]'
              }`}>
                {fy.label}
              </span>
              {fy.label === activePreset && (
                <span className="text-[9px] bg-[#0d253d]/10 text-[#0d253d] border border-[#0d253d]/20 px-1.5 py-0.5 rounded-full font-bold">
                  CURRENT
                </span>
              )}
            </label>
          ))}
        </div>
      )}

      {/* Error message */}
      {error && (
        <div className="px-4 py-2 bg-red-50 border-b border-red-200">
          <p className="text-[10px] text-red-600 font-medium">⚠ {error}</p>
        </div>
      )}

      {/* Export button */}
      <div className="px-4 py-3 bg-white">
        <button
          onClick={handleExport}
          disabled={isExporting || (!isCompareActive && selectedPeriods.size === 0)}
          className="w-full inline-flex items-center justify-center gap-2 bg-[#0d253d] hover:bg-[#08192a] disabled:bg-slate-300 disabled:cursor-not-allowed text-white text-xs font-bold py-2.5 px-4 rounded-lg border-none cursor-pointer transition-all duration-150 active:scale-[0.98] shadow-md"
        >
          {isExporting ? (
            <>
              <svg className="animate-spin h-3.5 w-3.5" viewBox="0 0 24 24" fill="none">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
              </svg>
              Generating...
            </>
          ) : (
            <>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                <polyline points="7 10 12 15 17 10" />
                <line x1="12" y1="15" x2="12" y2="3" />
              </svg>
              {isCompareActive
                ? 'Download Comparison PDF'
                : selectedPeriods.size > 1
                  ? `Download ${selectedPeriods.size} Reports (ZIP)`
                  : 'Download PDF'
              }
            </>
          )}
        </button>

        {!isCompareActive && selectedPeriods.size > 1 && (
          <p className="text-[9px] text-[#64748d] text-center mt-1.5">
            Multiple periods will be downloaded as a single ZIP file
          </p>
        )}
      </div>
    </div>
  );
}
