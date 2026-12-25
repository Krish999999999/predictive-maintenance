/**
 * MachineGuard — Header Component
 * Top navigation bar with machine selector and connection status.
 */

import { NavLink } from 'react-router-dom';
import { api } from '../services/api';

export default function Header({ status, onMachineChange }) {
  const isDemo = status?.demo_mode;
  const isConnected = status?.connected;
  const currentMachine = status?.current_machine?.id || 'Motor-01';

  const handleMachineChange = async (e) => {
    const newMachineId = e.target.value;
    try {
      // Create a dummy machine object for the update based on selection
      // In a real app, you'd fetch the full machine details from the DB
      const machineData = {
        id: newMachineId,
        name: newMachineId,
        type: newMachineId.includes('Motor') ? 'Industrial Motor' : 'Pump',
        location: 'Production Area'
      };
      await api.updateMachine(machineData);
      if (onMachineChange) onMachineChange(machineData);
    } catch (err) {
      console.error('Failed to change machine:', err);
    }
  };

  return (
    <header className="header">
      <div className="header-left">
        <button className="mobile-menu-btn">
          <span>☰</span>
        </button>
        <div className="page-title">Machine Dashboard</div>
      </div>

      <div className="header-right">
        <div className="machine-selector">
          <label htmlFor="machine-select">Machine:</label>
          <select 
            id="machine-select" 
            value={currentMachine}
            onChange={handleMachineChange}
          >
            <option value="Motor-01">Motor-01</option>
            <option value="Pump-02">Pump-02</option>
            <option value="Fan-03">Fan-03</option>
          </select>
        </div>

        {isDemo && (
          <div className="demo-badge">
            DEMO MODE
          </div>
        )}

        <div className={`connection-badge ${isConnected ? 'connected' : 'disconnected'}`}>
          <div className="connection-dot"></div>
          {isConnected ? (isDemo ? 'Demo Active' : 'ESP32 Connected') : 'Disconnected'}
        </div>
      </div>
    </header>
  );
}
