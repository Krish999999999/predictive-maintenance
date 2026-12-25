/**
 * MachineGuard — SensorCard Component
 * Displays a single sensor reading with icon, value, unit, and status badge.
 */

export default function SensorCard({ icon, label, value, unit, status, range }) {
  const statusClass = (status || 'unknown').toLowerCase();

  return (
    <div className="card sensor-card">
      <div className="sensor-icon">{icon}</div>
      <div className="sensor-value">
        {value !== null && value !== undefined ? value : '—'}
        {unit && <span className="sensor-unit"> {unit}</span>}
      </div>
      <div className="sensor-label">{label}</div>
      {status && (
        <span className={`status-badge ${statusClass}`}>
          {status}
        </span>
      )}
      {range && (
        <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)', marginTop: '4px' }}>
          {range}
        </div>
      )}
    </div>
  );
}
