/**
 * MachineGuard — Dashboard Page
 * Primary view showing health hero, sensor cards, live charts, AI summary, and alerts.
 */

import HealthHero from '../components/HealthHero';
import SensorCard from '../components/SensorCard';
import LiveChart from '../components/LiveChart';
import AlertPanel from '../components/AlertPanel';
import AIPanel from '../components/AIPanel';

export default function DashboardPage({ ws, status }) {
  const { lastReading, readings, alerts, aiAnalysis, setAiAnalysis } = ws;
  const machine = status?.current_machine;

  return (
    <div className="dashboard-grid">
      {/* Top Row: Health Hero */}
      <HealthHero 
        reading={lastReading} 
        machine={machine} 
        lastUpdate={lastReading?.timestamp || status?.last_reading_time} 
      />

      {/* Sensor Cards Row */}
      <div className="sensor-cards-row">
        <SensorCard 
          icon="🌡️"
          label="Temperature"
          value={lastReading?.temperature}
          unit="°C"
          status={lastReading?.tempStatus || lastReading?.temp_status}
          range="Threshold: ≤ 50°C"
        />
        <SensorCard 
          icon="📈"
          label="Vibration RMS"
          value={lastReading?.vibration}
          unit="g"
          status={lastReading?.vibStatus || lastReading?.vib_status}
          range="Threshold: ≤ 0.15g"
        />
        <SensorCard 
          icon="❤️"
          label="Health Score"
          value={lastReading?.health}
          unit="%"
          status={lastReading?.health >= 75 ? 'GOOD' : lastReading?.health >= 50 ? 'WARNING' : 'POOR'}
          range="Range: 0 - 100%"
        />
        <SensorCard 
          icon="⚙️"
          label="Machine Status"
          value={lastReading?.machineStatus || lastReading?.machine_status || 'UNKNOWN'}
          status={lastReading?.machineStatus || lastReading?.machine_status}
          range="Auto-calculated"
        />
      </div>

      {/* Charts Row */}
      <div className="charts-row">
        <LiveChart 
          title="Temperature Trend"
          data={readings} 
          dataKey="temperature" 
          name="Temperature" 
          color="var(--chart-temp)" 
          unit="°C" 
          yDomain={['dataMin - 5', 'dataMax + 5']}
        />
        <LiveChart 
          title="Vibration Trend"
          data={readings} 
          dataKey="vibration" 
          name="Vibration" 
          color="var(--chart-vib)" 
          unit="g" 
          yDomain={[0, 'dataMax + 0.1']}
        />
      </div>
      
      {/* Health Trend Chart (Full Width) */}
      <LiveChart 
        title="Health Score Trend"
        data={readings} 
        dataKey="health" 
        name="Health" 
        color="var(--chart-health)" 
        unit="%" 
        yDomain={[0, 100]}
      />

      {/* Bottom Row: AI and Alerts */}
      <div className="ai-panel">
        <AIPanel 
          analysis={aiAnalysis} 
          machineId={machine?.id} 
          onAnalysis={setAiAnalysis} 
        />
        <AlertPanel alerts={alerts} />
      </div>
    </div>
  );
}
