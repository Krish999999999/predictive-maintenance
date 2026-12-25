/**
 * MachineGuard — AIPanel Component
 * Displays AI predictive analysis on the dashboard with risk level and recommendation.
 */

import { useState } from 'react';
import { api } from '../services/api';

function riskIcon(level) {
  const icons = {
    LOW: '✅',
    MODERATE: '⚠️',
    HIGH: '🔶',
    CRITICAL: '🔴',
    UNAVAILABLE: '⚪',
    UNKNOWN: '⚪',
  };
  return icons[level] || '⚪';
}

function riskBgColor(level) {
  const colors = {
    LOW: 'var(--color-success-bg)',
    MODERATE: 'var(--color-warning-bg)',
    HIGH: 'var(--color-alert-bg)',
    CRITICAL: 'var(--color-critical-bg)',
  };
  return colors[level] || 'var(--bg-input)';
}

export default function AIPanel({ analysis, machineId, onAnalysis }) {
  const [loading, setLoading] = useState(false);

  const handleAnalyze = async () => {
    setLoading(true);
    try {
      const result = await api.triggerAnalysis(machineId);
      if (onAnalysis) onAnalysis(result);
    } catch (err) {
      console.error('AI analysis failed:', err);
    } finally {
      setLoading(false);
    }
  };

  const formatTime = (ts) => {
    if (!ts) return '—';
    try {
      return new Date(ts).toLocaleString([], {
        month: 'short', day: 'numeric',
        hour: '2-digit', minute: '2-digit',
      });
    } catch {
      return ts;
    }
  };

  const hasAnalysis = analysis && analysis.risk_level && analysis.risk_level !== 'UNAVAILABLE';

  return (
    <div className="card">
      <div className="card-header">
        <span className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          🤖 AI Predictive Analysis
        </span>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span className="ai-badge">Powered by AI</span>
          <button
            className="btn btn-primary btn-sm"
            onClick={handleAnalyze}
            disabled={loading}
          >
            {loading ? '⏳ Analyzing...' : '🔍 Analyze Now'}
          </button>
        </div>
      </div>

      {!analysis ? (
        <div className="empty-state" style={{ padding: '20px' }}>
          <span style={{ fontSize: '1.4rem', marginBottom: '8px' }}>🤖</span>
          <span>Click "Analyze Now" to get AI predictive insights</span>
        </div>
      ) : analysis.error || analysis.risk_level === 'UNAVAILABLE' ? (
        <div className="empty-state" style={{ padding: '20px' }}>
          <span style={{ fontSize: '1.4rem', marginBottom: '8px' }}>⚠️</span>
          <span>AI Analysis Unavailable</span>
          <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: '4px' }}>
            {analysis.summary || 'Configure AI_API_KEY in .env to enable AI analysis.'}
          </span>
        </div>
      ) : (
        <div className="ai-result">
          <div className="ai-result-item">
            <div className="ai-icon" style={{ background: riskBgColor(analysis.risk_level) }}>
              {riskIcon(analysis.risk_level)}
            </div>
            <div>
              <div className="ai-label">Maintenance Risk</div>
              <div className="ai-value">
                <span className={`status-badge ${analysis.risk_level?.toLowerCase()}`}>
                  {analysis.risk_level}
                </span>
              </div>
            </div>
          </div>

          <div className="ai-result-item">
            <div className="ai-icon" style={{ background: 'var(--color-info-bg)' }}>
              📊
            </div>
            <div>
              <div className="ai-label">Condition</div>
              <div className="ai-value">
                <span className={`status-badge ${analysis.condition?.toLowerCase()}`}>
                  {analysis.condition}
                </span>
              </div>
            </div>
          </div>

          <div className="ai-result-item">
            <div className="ai-icon" style={{ background: 'var(--bg-input)' }}>
              📝
            </div>
            <div>
              <div className="ai-label">Summary</div>
              <div className="ai-value" style={{ color: 'var(--text-secondary)' }}>
                {analysis.summary}
              </div>
            </div>
          </div>

          {analysis.possible_issue && (
            <div className="ai-result-item">
              <div className="ai-icon" style={{ background: 'var(--color-warning-bg)' }}>
                ⚠️
              </div>
              <div>
                <div className="ai-label">Possible Issue</div>
                <div className="ai-value" style={{ color: 'var(--color-warning)' }}>
                  {analysis.possible_issue}
                </div>
              </div>
            </div>
          )}

          <div className="ai-result-item">
            <div className="ai-icon" style={{ background: 'var(--accent-glow)' }}>
              💡
            </div>
            <div>
              <div className="ai-label">Recommendation</div>
              <div className="ai-value" style={{ color: 'var(--text-secondary)' }}>
                {analysis.recommendation}
              </div>
            </div>
          </div>

          <div style={{
            fontSize: '0.7rem', color: 'var(--text-muted)',
            marginTop: '4px', display: 'flex', alignItems: 'center', gap: '4px'
          }}>
            🕐 Analysis: {formatTime(analysis.timestamp)}
            <span style={{ marginLeft: '8px', fontStyle: 'italic' }}>
              · AI-generated assessment — not a certified diagnosis
            </span>
          </div>
        </div>
      )}
    </div>
  );
}
