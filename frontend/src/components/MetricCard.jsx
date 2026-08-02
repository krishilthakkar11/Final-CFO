import { useDashboard } from '../hooks/useDashboardData';

/**
 * Reusable metric card with a title, date badge, and tabular data rows.
 * Each row can be clickable to trigger a drill-down.
 */
const DOT_COLORS = {
  indigo: 'bg-primary',
  ruby: 'bg-[#ea2261]',
  success: 'bg-emerald-500',
  warning: 'bg-amber-500',
  danger: 'bg-red-500',
};

/**
 * Reusable metric card with a title, date badge, and tabular data rows.
 * Each row can be clickable to trigger a drill-down.
 */
export default function MetricCard({
  title,
  dotColor = 'indigo',
  rows = [],
  columns = ['Particulars', 'Amount'],
  onRowClick,
  onClick,
  children,
}) {
  const { fromDate, toDate, isCompareActive } = useDashboard();

  const periodLabel = isCompareActive ? 'Compare Mode' : `${formatShortDate(fromDate)} - ${formatShortDate(toDate)}`;
  const bgDotClass = DOT_COLORS[dotColor] || 'bg-primary';

  return (
    <div
      onClick={onClick}
      className={`relative bg-white rounded-xl border border-[#e3e8ee] shadow-[0_2px_8px_-2px_rgba(13,37,61,0.06),_0_1px_3px_rgba(0,0,0,0.02)] transition-shadow duration-250 ease-out hover:z-20 hover:shadow-[0_22px_48px_-8px_rgba(13,37,61,0.22),_0_8px_22px_rgba(0,0,0,0.07)] p-6 ${
        onClick ? 'cursor-pointer' : ''
      }`}
    >
      {/* Card Header */}
      <div className="flex items-center justify-between mb-4">
        <span className="text-sm font-bold tracking-[-0.14px] text-[#0d253d] flex items-center gap-2 select-none">
          <span className={`w-2 h-2 rounded-full inline-block ${bgDotClass}`} />
          {title}
        </span>
        <span className="text-[11px] font-semibold text-slate-500 bg-[#f6f9fc] border border-slate-200/60 py-0.5 px-2.5 rounded-full select-none">
          {periodLabel}
        </span>
      </div>

      {/* Card Content / Data */}
      <div>
        {children ? (
          children
        ) : (
          <div className="w-full overflow-x-auto select-none">
            <table className={columns.length === 4 ? "table-fixed w-full border-collapse min-w-[340px]" : "w-full border-collapse"}>
              <thead>
                <tr className="select-none">
                  {columns.map((col, i) => {
                    let widthClass = '';
                    let alignClass = 'text-left';
                    
                    if (columns.length === 4) {
                      if (i === 0) widthClass = 'w-[40%]';
                      else if (i === 1) { widthClass = 'w-[23%]'; alignClass = 'text-right'; }
                      else if (i === 2) { widthClass = 'w-[23%]'; alignClass = 'text-right'; }
                      else { widthClass = 'w-[14%]'; alignClass = 'text-right'; }
                    } else {
                      if (i === 1) alignClass = 'text-right';
                    }
                    
                    return (
                      <th
                        key={i}
                        className={`text-[11px] font-bold uppercase tracking-wider text-slate-400 py-2 border-b border-slate-200/80 truncate ${alignClass} ${widthClass} ${
                          columns.length === 4 ? 'px-2 border-r border-slate-200/80 last:border-r-0' : ''
                        }`}
                        title={col}
                      >
                        {col}
                      </th>
                    );
                  })}
                </tr>
              </thead>
              <tbody>
                {rows.map((row, idx) => (
                  <tr
                    key={idx}
                    onClick={() => onRowClick && onRowClick(row)}
                    className={`hover:bg-sky-50/70 transition-colors duration-150 ease-in-out ${
                      onRowClick ? 'cursor-pointer' : 'cursor-default'
                    }`}
                  >
                    <td className={`py-2 border-b ${
                      columns.length === 4 ? 'border-slate-100 px-2 border-r border-slate-200/60 last:border-r-0' : 'border-transparent'
                    } truncate`}>
                      <span className="flex items-center gap-2 text-[#0d253d] font-semibold text-xs sm:text-sm truncate" title={row.label}>
                        {row.dot && <span className="w-1.5 h-1.5 rounded-full shrink-0" style={{ backgroundColor: row.dot }} />}
                        {row.label}
                      </span>
                    </td>
                    {row.values ? (
                      row.values.map((cellVal, cellIdx) => {
                        let alignClass = 'text-right';
                        let widthClass = '';
                        if (columns.length === 4) {
                          if (cellIdx === 0) widthClass = 'w-[23%]';
                          else if (cellIdx === 1) widthClass = 'w-[23%]';
                          else widthClass = 'w-[14%]';
                        }
                        return (
                          <td
                            key={cellIdx}
                            className={`font-sans text-xs sm:text-sm font-semibold tabular-nums tracking-[-0.2px] py-2 border-b ${
                              columns.length === 4 ? 'border-slate-100 px-2 border-r border-slate-200/60 last:border-r-0' : 'border-transparent'
                            } truncate ${alignClass} ${widthClass} ${row.valueClasses?.[cellIdx] || 'text-[#0d253d]'}`}
                            title={cellVal}
                          >
                            {cellVal}
                          </td>
                        );
                      })
                    ) : (
                      <td 
                        className={`font-sans text-xs sm:text-sm font-semibold tabular-nums tracking-[-0.2px] py-2 border-b border-transparent text-right truncate ${row.valueClass || 'text-[#0d253d]'}`}
                        title={row.value}
                      >
                        {row.value}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

function formatShortDate(dateStr) {
  if (!dateStr) return '';
  const d = new Date(dateStr + 'T00:00:00');
  const day = String(d.getDate()).padStart(2, '0');
  const month = String(d.getMonth() + 1).padStart(2, '0');
  return `${day}/${month}`;
}
