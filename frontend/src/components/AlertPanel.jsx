/**
 * MachineGuard — AlertPanel Component
 * Displays recent alerts with color-coded severity indicators.
 */

function formatAlertTime(ts) {
  if (!ts) return '';
  try {
    const d = new Date(ts);
    return d.toLocaleString([], {
      month: 'short', day: 'numeric',
      hour: '2-digit', minute: '2-digit',
    });
  } catch {
    return ts;
  }
}

const typeIcons = {
  NORMAL: '✅',
  EXCELLENT: '✅',
  GOOD: '✅',
  WARNING: '⚠️',
  ALERT: '🔶',
  CRITICAL: '🔴',
  POOR: '🟠',
};

export default function AlertPanel({ alerts }) {
  if (!alerts || alerts.length === 0) {
    return (
      <div className="card">
        <div className="card-header">
          <span className="card-title">Recent Alerts</span>
        </div>
        <div className="empty-state" style={{ padding: '20px' }}>
          <span style={{ fontSize: '1.4rem', marginBottom: '8px' }}>✅</span>
          <span>No alerts</span>
        </div>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="card-header">
        <span className="card-title">Recent Alerts</span>
        <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>
          {alerts.length} alerts
        </span>
      </div>
      <div className="alerts-list">
        {alerts.map((alert, i) => (
          <div key={alert.id || i} className={`alert-item ${alert.alert_type}`}>
            <span style={{ fontSize: '1rem', flexShrink: 0 }}>
              {typeIcons[alert.alert_type] || '🔔'}
            </span>
            <div>
              <div className="alert-type">{alert.alert_type}</div>
              <div className="alert-message">{alert.message}</div>
              <div className="alert-time">{formatAlertTime(alert.timestamp)}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
