/**
 * MachineGuard — LiveChart Component
 * Recharts-based real-time line chart for sensor data trends.
 */

import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer
} from 'recharts';

const chartTheme = {
  background: 'transparent',
  gridColor: '#1e293b',
  textColor: '#64748b',
  tooltipBg: '#1a1f2e',
  tooltipBorder: '#2a3349',
};

function formatTime(ts) {
  if (!ts) return '';
  try {
    const d = new Date(ts);
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  } catch {
    return '';
  }
}

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div style={{
      background: chartTheme.tooltipBg,
      border: `1px solid ${chartTheme.tooltipBorder}`,
      borderRadius: '6px',
      padding: '8px 12px',
      fontSize: '0.78rem',
    }}>
      <p style={{ color: chartTheme.textColor, marginBottom: '4px' }}>
        {formatTime(label)}
      </p>
      {payload.map((entry, i) => (
        <p key={i} style={{ color: entry.color, fontWeight: 600 }}>
          {entry.name}: {typeof entry.value === 'number' ? entry.value.toFixed(
            entry.name.includes('Vibration') ? 4 : 1
          ) : entry.value}
        </p>
      ))}
    </div>
  );
}

export default function LiveChart({
  data,
  dataKey,
  name,
  color,
  unit,
  yDomain,
  title,
}) {
  const chartData = data.map((r) => ({
    time: r.timestamp,
    [dataKey]: r[dataKey],
  }));

  return (
    <div className="card">
      <div className="card-header">
        <span className="card-title">{title}</span>
        <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>
          {chartData.length} readings
        </span>
      </div>
      <div className="chart-container">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData} margin={{ top: 5, right: 10, left: -10, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridColor} />
            <XAxis
              dataKey="time"
              tickFormatter={formatTime}
              stroke={chartTheme.textColor}
              fontSize={10}
              tick={{ fill: chartTheme.textColor }}
              interval="preserveStartEnd"
            />
            <YAxis
              stroke={chartTheme.textColor}
              fontSize={10}
              tick={{ fill: chartTheme.textColor }}
              domain={yDomain || ['auto', 'auto']}
              tickFormatter={(v) => typeof v === 'number' ? (
                unit === 'g' ? v.toFixed(2) : v.toFixed(0)
              ) : v}
            />
            <Tooltip content={<CustomTooltip />} />
            <Line
              type="monotone"
              dataKey={dataKey}
              name={`${name} (${unit})`}
              stroke={color}
              strokeWidth={2}
              dot={false}
              activeDot={{ r: 4, fill: color, stroke: '#0a0e1a', strokeWidth: 2 }}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
