import { PieChart, Pie, Cell, ResponsiveContainer } from 'recharts';
import { formatINR } from '../hooks/useDashboardData';

const COLORS = ['#10b981', '#ef4444', '#2563eb'];

/**
 * Donut chart for Cash Inflow / Outflow / Net visualization.
 */
export default function CashFlowChart({ inflow = 0, outflow = 0, net = 0 }) {
  const data = [
    { name: 'Inflow', value: Math.abs(inflow) },
    { name: 'Outflow', value: Math.abs(outflow) },
  ];

  return (
    <div className="flex items-center gap-4">
      <ResponsiveContainer width={120} height={120}>
        <PieChart>
          <Pie
            data={data}
            innerRadius={35}
            outerRadius={52}
            paddingAngle={3}
            dataKey="value"
            animationDuration={800}
            animationEasing="ease-out"
            startAngle={90}
            endAngle={-270}
          >
            {data.map((_, index) => (
              <Cell key={index} fill={COLORS[index]} stroke="none" />
            ))}
          </Pie>
          <text
            x="50%"
            y="50%"
            textAnchor="middle"
            dominantBaseline="middle"
            style={{
              fontSize: 10,
              fontWeight: 500,
              fill: '#64748d',
              fontFamily: 'Inter, sans-serif',
            }}
          >
            FLOW
          </text>
        </PieChart>
      </ResponsiveContainer>

      <div className="flex flex-col gap-1.5">
        <FlowRow icon="↑" color="#10b981" label="Inflow" value={inflow} />
        <FlowRow icon="↓" color="#ef4444" label="Outflow" value={outflow} />
        <div className="border-t border-[#e3e8ee] pt-1 mt-1">
          <FlowRow icon="=" color="#2563eb" label="Net" value={net} />
        </div>
      </div>
    </div>
  );
}

function FlowRow({ icon, color, label, value }) {
  return (
    <div className="flex items-center gap-2 select-none">
      <span
        className="w-[18px] h-[18px] rounded-full flex items-center justify-center text-[11px] font-bold"
        style={{
          backgroundColor: `${color}15`,
          color: color,
        }}
      >
        {icon}
      </span>
      <span className="text-xs text-tally-muted w-[50px]">{label}</span>
      <span className="font-sans text-sm font-semibold tabular-nums text-[#0d253d]">
        {formatINR(value)}
      </span>
    </div>
  );
}
