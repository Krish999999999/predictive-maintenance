/**
 * MachineGuard — AI Analysis Page
 * Detailed view of predictive maintenance AI assessments and history.
 */

import { useState, useEffect } from 'react';
import AIPanel from '../components/AIPanel';
import SensorCard from '../components/SensorCard';
import LiveChart from '../components/LiveChart';
import { api } from '../services/api';

export default function AIAnalysisPage({ ws, status }) {
  const { aiAnalysis, setAiAnalysis, lastReading, readings } = ws;
  const machine = status?.current_machine;
  const [history, setHistory] = useState([]);
  const [loadingHistory, setLoadingHistory] = useState(false);

  useEffect(() => {
    if (machine?.id) {
      loadHistory(machine.id);
    }
  }, [machine?.id]);

  const loadHistory = async (id) => {
    setLoadingHistory(true);
    try {
      const result = await api.getAnalysisHistory(id, 10);
      setHistory(result.analyses || []);
    } catch (err) {
      console.error('Failed to load AI history:', err);
    } finally {
      setLoadingHistory(false);
    }
  };

  const handleAnalysisUpdate = (newAnalysis) => {
    setAiAnalysis(newAnalysis);
    if (machine?.id) {
      loadHistory(machine.id);
    }
  };

  const formatTime = (ts) => {
    if (!ts) return '—';
    try {
      return new Date(ts).toLocaleString();
    } catch {
      return ts;
    }
  };

  return (
    <div className="ai-analysis-grid">
      {/* Current Sensor State Summary */}
      <div className="ai-full-width card" style={{ marginBottom: '0' }}>
        <div className="card-header" style={{ marginBottom: '12px' }}>
          <span className="card-title">Current Machine State</span>
        </div>
        <div style={{ display: 'flex', gap: '16px', flexWrap: 'wrap' }}>
          <div style={{ flex: 1, minWidth: '150px' }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Machine</div>
            <div style={{ fontSize: '1.1rem', fontWeight: 600 }}>{machine?.name}</div>
          </div>
          <div style={{ flex: 1, minWidth: '150px' }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Temperature</div>
            <div style={{ fontSize: '1.1rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '8px' }}>
              {lastReading?.temperature?.toFixed(1)} °C
              <span className={`status-badge ${lastReading?.tempStatus?.toLowerCase()}`} style={{ padding: '2px 6px', fontSize: '0.65rem' }}>
                {lastReading?.tempStatus}
              </span>
            </div>
          </div>
          <div style={{ flex: 1, minWidth: '150px' }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Vibration</div>
            <div style={{ fontSize: '1.1rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '8px' }}>
              {lastReading?.vibration?.toFixed(4)} g
              <span className={`status-badge ${lastReading?.vibStatus?.toLowerCase()}`} style={{ padding: '2px 6px', fontSize: '0.65rem' }}>
                {lastReading?.vibStatus}
              </span>
            </div>
          </div>
          <div style={{ flex: 1, minWidth: '150px' }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Health Score</div>
            <div style={{ fontSize: '1.1rem', fontWeight: 600 }}>
              {lastReading?.health?.toFixed(0)}%
            </div>
          </div>
        </div>
      </div>

      {/* Main AI Panel */}
      <div className="ai-full-width">
        <AIPanel 
          analysis={aiAnalysis} 
          machineId={machine?.id} 
          onAnalysis={handleAnalysisUpdate} 
        />
      </div>

      {/* Recent Trends Context */}
      <div className="card">
        <div className="card-header">
          <span className="card-title">Analysis Context (Recent Trends)</span>
        </div>
        <div style={{ height: '250px' }}>
          <LiveChart 
            data={readings} 
            dataKey="health" 
            name="Health" 
            color="var(--chart-health)" 
            unit="%" 
            yDomain={[0, 100]}
          />
        </div>
        <div style={{ marginTop: '12px', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
          <p>The AI model uses the last 50-100 sensor readings to detect gradual degradation patterns that simple threshold alerts might miss.</p>
        </div>
      </div>

      {/* Historical Analyses */}
      <div className="card">
        <div className="card-header">
          <span className="card-title">Analysis History</span>
        </div>
        
        {loadingHistory ? (
          <div className="loading-state" style={{ padding: '20px' }}>
            <div className="spinner" style={{ width: '20px', height: '20px', borderWidth: '2px' }}></div>
          </div>
        ) : history.length === 0 ? (
          <div className="empty-state" style={{ padding: '20px' }}>
            No past analyses found.
          </div>
        ) : (
          <div className="alerts-list">
            {history.map((item) => (
              <div key={item.id} className="alert-item" style={{ borderLeftColor: 'var(--border-color)' }}>
                <span style={{ fontSize: '1.2rem', flexShrink: 0 }}>🧠</span>
                <div style={{ width: '100%' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span className={`status-badge ${item.risk_level?.toLowerCase()}`} style={{ padding: '2px 6px', fontSize: '0.65rem', margin: 0 }}>
                      Risk: {item.risk_level}
                    </span>
                    <span className="alert-time">{formatTime(item.timestamp)}</span>
                  </div>
                  <div className="alert-message" style={{ marginTop: '6px' }}>{item.summary}</div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
