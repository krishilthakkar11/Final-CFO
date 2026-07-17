import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from 'recharts';
import { shortMonth } from '../hooks/useDashboardData';

/**
 * Animated area chart with gradient fill for trend visualization.
 */
export default function TrendChart({ data, dataKey, color = '#1d4ed8', label = '' }) {
  const chartData = data.map((d) => ({
    ...d,
    monthLabel: shortMonth(d.month),
  }));

  const formatTooltipValue = (value) => {
    const inLakhs = (value / 100000).toFixed(2);
    return [`₹ ${inLakhs} L`, label];
  };

  return (
    <ResponsiveContainer width="100%" height={160}>
      <AreaChart data={chartData} margin={{ top: 8, right: 8, bottom: 0, left: -20 }}>
        <defs>
          <linearGradient id={`gradient-${dataKey}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor={color} stopOpacity={0.2} />
            <stop offset="95%" stopColor={color} stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="#e3e8ee" vertical={false} />
        <XAxis
          dataKey="monthLabel"
          tick={{ fontSize: 11, fill: '#64748d', fontWeight: 400 }}
          axisLine={false}
          tickLine={false}
        />
        <YAxis
          tick={{ fontSize: 10, fill: '#64748d', fontWeight: 400 }}
          axisLine={false}
          tickLine={false}
          tickFormatter={(v) => `${(v / 100000).toFixed(0)}L`}
        />
        <Tooltip formatter={formatTooltipValue} />
        <Area
          type="monotone"
          dataKey={dataKey}
          stroke={color}
          strokeWidth={2}
          fill={`url(#gradient-${dataKey})`}
          animationDuration={800}
          animationEasing="ease-out"
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
