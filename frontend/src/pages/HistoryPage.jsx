/**
 * MachineGuard — History Page
 * Displays historical sensor readings in a paginated table with filtering and export.
 */

import { useState, useEffect, useCallback } from 'react';
import { api } from '../services/api';

export default function HistoryPage({ machineId }) {
  const [data, setData] = useState({ readings: [], total: 0, total_pages: 1 });
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(50);
  
  // Filters
  const [filterMachineId, setFilterMachineId] = useState(machineId || 'Motor-01');
  
  // Initialize start date to 24 hours ago
  const yesterday = new Date();
  yesterday.setHours(yesterday.getHours() - 24);
  const [startDate, setStartDate] = useState(yesterday.toISOString().slice(0, 16));
  const [endDate, setEndDate] = useState('');

  const fetchHistory = useCallback(async () => {
    setLoading(true);
    try {
      const params = {
        page,
        page_size: pageSize,
        ...(filterMachineId && { machine_id: filterMachineId }),
        ...(startDate && { start_date: new Date(startDate).toISOString() }),
        ...(endDate && { end_date: new Date(endDate).toISOString() }),
      };
      
      const result = await api.getReadings(params);
      setData(result);
    } catch (err) {
      console.error('Failed to fetch history:', err);
    } finally {
      setLoading(false);
    }
  }, [page, pageSize, filterMachineId, startDate, endDate]);

  useEffect(() => {
    fetchHistory();
  }, [fetchHistory]);

  // When global machineId changes, update filter
  useEffect(() => {
    if (machineId) {
      setFilterMachineId(machineId);
      setPage(1);
    }
  }, [machineId]);

  const handleExport = () => {
    const params = {
      ...(filterMachineId && { machine_id: filterMachineId }),
      ...(startDate && { start_date: new Date(startDate).toISOString() }),
      ...(endDate && { end_date: new Date(endDate).toISOString() }),
    };
    window.location.href = api.exportCSV(params);
  };

  const formatTime = (ts) => {
    if (!ts) return '—';
    try {
      return new Date(ts).toLocaleString();
    } catch {
      return ts;
    }
  };

  const getStatusClass = (status) => {
    return status ? status.toLowerCase() : '';
  };

  return (
    <div className="card">
      <div className="card-header">
        <span className="card-title">Historical Data</span>
        <button className="btn btn-primary btn-sm" onClick={handleExport}>
          📥 Export CSV
        </button>
      </div>

      <div className="filters-row">
        <div className="filter-group">
          <label>Machine:</label>
          <select 
            value={filterMachineId} 
            onChange={(e) => { setFilterMachineId(e.target.value); setPage(1); }}
          >
            <option value="">All Machines</option>
            <option value="Motor-01">Motor-01</option>
            <option value="Pump-02">Pump-02</option>
            <option value="Fan-03">Fan-03</option>
          </select>
        </div>
        
        <div className="filter-group">
          <label>From:</label>
          <input 
            type="datetime-local" 
            value={startDate} 
            onChange={(e) => { setStartDate(e.target.value); setPage(1); }} 
          />
        </div>
        
        <div className="filter-group">
          <label>To:</label>
          <input 
            type="datetime-local" 
            value={endDate} 
            onChange={(e) => { setEndDate(e.target.value); setPage(1); }} 
          />
        </div>
        
        <button className="btn btn-sm" onClick={() => fetchHistory()}>
          🔄 Refresh
        </button>
      </div>

      {loading && data.readings.length === 0 ? (
        <div className="loading-state">
          <div className="spinner"></div>
          Loading history...
        </div>
      ) : data.readings.length === 0 ? (
        <div className="empty-state">
          No data found for the selected filters.
        </div>
      ) : (
        <>
          <div className="data-table-container">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Timestamp</th>
                  <th>Machine</th>
                  <th>Temp (°C)</th>
                  <th>Temp Status</th>
                  <th>Vibration (g)</th>
                  <th>Vib Status</th>
                  <th>Health</th>
                  <th>Condition</th>
                </tr>
              </thead>
              <tbody>
                {data.readings.map((row) => (
                  <tr key={row.id}>
                    <td>{formatTime(row.timestamp)}</td>
                    <td>{row.machine_id}</td>
                    <td className="mono">{row.temperature.toFixed(1)}</td>
                    <td>
                      <span className={`status-badge ${getStatusClass(row.temp_status)}`} style={{ padding: '2px 6px', fontSize: '0.65rem' }}>
                        {row.temp_status}
                      </span>
                    </td>
                    <td className="mono">{row.vibration.toFixed(4)}</td>
                    <td>
                      <span className={`status-badge ${getStatusClass(row.vib_status)}`} style={{ padding: '2px 6px', fontSize: '0.65rem' }}>
                        {row.vib_status}
                      </span>
                    </td>
                    <td className="mono">{row.health.toFixed(0)}%</td>
                    <td>
                      <span className={`status-badge ${getStatusClass(row.machine_status)}`} style={{ padding: '2px 6px', fontSize: '0.65rem' }}>
                        {row.machine_status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          
          {data.total_pages > 1 && (
            <div className="pagination">
              <button 
                onClick={() => setPage(p => Math.max(1, p - 1))}
                disabled={page === 1}
              >
                Previous
              </button>
              <span>Page {page} of {data.total_pages} (Total: {data.total})</span>
              <button 
                onClick={() => setPage(p => Math.min(data.total_pages, p + 1))}
                disabled={page === data.total_pages}
              >
                Next
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
