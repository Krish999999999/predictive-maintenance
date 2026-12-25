/**
 * MachineGuard — HealthHero Component
 * Large circular health gauge as the visual focus of the dashboard.
 */

import { useMemo } from 'react';

function getStatusColor(health) {
  if (health >= 90) return '#10b981';
  if (health >= 75) return '#22c55e';
  if (health >= 50) return '#f59e0b';
  if (health >= 25) return '#f97316';
  return '#ef4444';
}

function getConditionLabel(status) {
  const labels = {
    EXCELLENT: 'Excellent Condition',
    GOOD: 'Good Condition',
    WARNING: 'Warning',
    POOR: 'Poor Condition',
    CRITICAL: 'Critical',
  };
  return labels[status] || status || 'Unknown';
}

export default function HealthHero({ reading, machine, lastUpdate }) {
  const health = reading?.health ?? 0;
  const status = reading?.machineStatus || reading?.machine_status || 'UNKNOWN';
  const color = useMemo(() => getStatusColor(health), [health]);

  // SVG circle gauge
  const radius = 65;
  const circumference = 2 * Math.PI * radius;
  const progress = (health / 100) * circumference;

  const formatTime = (ts) => {
    if (!ts) return '—';
    try {
      const d = new Date(ts);
      return d.toLocaleString();
    } catch {
      return ts;
    }
  };

  return (
    <div className="card health-hero">
      <div className="health-gauge">
        <svg width="160" height="160" viewBox="0 0 160 160">
          {/* Background circle */}
          <circle
            cx="80" cy="80" r={radius}
            fill="none"
            stroke="#1e293b"
            strokeWidth="10"
          />
          {/* Progress circle */}
          <circle
            cx="80" cy="80" r={radius}
            fill="none"
            stroke={color}
            strokeWidth="10"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={circumference - progress}
            style={{ transition: 'stroke-dashoffset 0.8s ease, stroke 0.5s ease' }}
          />
          {/* Glow effect */}
          <circle
            cx="80" cy="80" r={radius}
            fill="none"
            stroke={color}
            strokeWidth="10"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={circumference - progress}
            opacity="0.2"
            filter="blur(6px)"
          />
        </svg>
        <div className="health-gauge-text">
          <span className="health-value" style={{ color }}>{Math.round(health)}%</span>
          <span className="health-label" style={{ color }}>{status}</span>
        </div>
      </div>

      <div className="health-info">
        <div className="card-header" style={{ marginBottom: '8px' }}>
          <span className="card-title">Machine Health</span>
        </div>
        <div className="machine-name">
          <span>🏭</span>
          <span>{machine?.name || 'Motor-01'}</span>
        </div>
        <div className="info-row">
          <span className="info-icon">⚙️</span>
          <span>Type: {machine?.type || 'Industrial Motor'}</span>
        </div>
        <div className="info-row">
          <span className="info-icon">📍</span>
          <span>Location: {machine?.location || 'Production Area'}</span>
        </div>
        <div className="info-row">
          <span className="info-icon">🟢</span>
          <span>Status: {getConditionLabel(status)}</span>
        </div>
        <div className="info-row">
          <span className="info-icon">🕐</span>
          <span>Last Update: {formatTime(lastUpdate)}</span>
        </div>
      </div>
    </div>
  );
}
