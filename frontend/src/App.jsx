/**
 * MachineGuard — App Layout & Main Entry
 * Sets up routing, layout, and global WebSocket connection.
 */

import { useEffect, useState } from 'react';
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom';

import { api } from './services/api';
import { useWebSocket } from './services/useWebSocket';

import Header from './components/Header';
import DashboardPage from './pages/DashboardPage';
import HistoryPage from './pages/HistoryPage';
import AIAnalysisPage from './pages/AIAnalysisPage';

export default function App() {
  const [status, setStatus] = useState(null);
  
  // Global WebSocket connection for real-time updates
  const ws = useWebSocket();

  // Fetch initial status and recent readings
  useEffect(() => {
    const init = async () => {
      try {
        const statusData = await api.getStatus();
        setStatus(statusData);

        const readingsData = await api.getRecentReadings(statusData.current_machine?.id, 100);
        ws.initReadings(readingsData.readings);
        
        const alertsData = await api.getAlerts(statusData.current_machine?.id, 20);
        ws.setAlerts(alertsData.alerts);

        const aiData = await api.getLatestAnalysis(statusData.current_machine?.id);
        if (aiData && !aiData.message) {
          ws.setAiAnalysis(aiData);
        }
      } catch (err) {
        console.error('Failed to initialize app:', err);
      }
    };
    init();
  }, [ws.initReadings, ws.setAlerts, ws.setAiAnalysis]);

  // Handle machine change from Header
  const handleMachineChange = async () => {
    // Re-fetch data for the new machine
    try {
      const statusData = await api.getStatus();
      setStatus(statusData);
      
      const readingsData = await api.getRecentReadings(statusData.current_machine?.id, 100);
      ws.initReadings(readingsData.readings);
      
      const alertsData = await api.getAlerts(statusData.current_machine?.id, 20);
      ws.setAlerts(alertsData.alerts);

      const aiData = await api.getLatestAnalysis(statusData.current_machine?.id);
      ws.setAiAnalysis(aiData && !aiData.message ? aiData : null);
    } catch (err) {
      console.error('Failed to refresh data after machine change:', err);
    }
  };

  return (
    <BrowserRouter>
      <div className="app-layout">
        {/* Sidebar */}
        <aside className="sidebar">
          <div className="sidebar-brand">
            <h1>
              <div className="brand-icon">M</div>
              MACHINEGUARD
            </h1>
            <p>AI Predictive Maintenance</p>
          </div>
          
          <nav className="sidebar-nav">
            <NavLink to="/" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <span className="nav-icon">📊</span>
              Dashboard
            </NavLink>
            <NavLink to="/history" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <span className="nav-icon">🕒</span>
              History
            </NavLink>
            <NavLink to="/ai-analysis" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <span className="nav-icon">🤖</span>
              AI Analysis
            </NavLink>
          </nav>
          
          <div className="sidebar-footer">
            v1.0.0 (Prototype)
          </div>
        </aside>

        {/* Main Content */}
        <main className="main-content">
          <Header status={status} onMachineChange={handleMachineChange} />
          
          <div className="page-content">
            <Routes>
              <Route path="/" element={<DashboardPage ws={ws} status={status} />} />
              <Route path="/history" element={<HistoryPage machineId={status?.current_machine?.id} />} />
              <Route path="/ai-analysis" element={<AIAnalysisPage ws={ws} status={status} />} />
            </Routes>
          </div>
        </main>
      </div>
    </BrowserRouter>
  );
}
