/**
 * MachineGuard — WebSocket Hook
 * React hook for real-time WebSocket connection with auto-reconnect.
 */

import { useEffect, useRef, useState, useCallback } from 'react';

const WS_URL = 'ws://localhost:8000/ws';
const RECONNECT_DELAY = 3000;
const MAX_RECONNECT_DELAY = 30000;

export function useWebSocket() {
  const [isConnected, setIsConnected] = useState(false);
  const [lastReading, setLastReading] = useState(null);
  const [readings, setReadings] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [aiAnalysis, setAiAnalysis] = useState(null);

  const wsRef = useRef(null);
  const reconnectDelay = useRef(RECONNECT_DELAY);
  const reconnectTimer = useRef(null);
  const readingsRef = useRef([]);

  const MAX_READINGS = 100;

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    try {
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => {
        setIsConnected(true);
        reconnectDelay.current = RECONNECT_DELAY;
      };

      ws.onclose = () => {
        setIsConnected(false);
        // Auto-reconnect
        reconnectTimer.current = setTimeout(() => {
          reconnectDelay.current = Math.min(
            reconnectDelay.current * 1.5,
            MAX_RECONNECT_DELAY
          );
          connect();
        }, reconnectDelay.current);
      };

      ws.onerror = () => {
        ws.close();
      };

      ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);

          if (message.type === 'reading') {
            setLastReading(message.data);
            readingsRef.current = [
              ...readingsRef.current.slice(-(MAX_READINGS - 1)),
              message.data,
            ];
            setReadings([...readingsRef.current]);
          } else if (message.type === 'alert') {
            setAlerts((prev) => [message.data, ...prev].slice(0, 50));
          } else if (message.type === 'ai_analysis') {
            setAiAnalysis(message.data);
          }
        } catch (e) {
          // Ignore invalid messages
        }
      };
    } catch (e) {
      // Connection failed, will retry
    }
  }, []);

  useEffect(() => {
    connect();

    return () => {
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
      if (wsRef.current) wsRef.current.close();
    };
  }, [connect]);

  const initReadings = useCallback((initialReadings) => {
    readingsRef.current = initialReadings.slice(-MAX_READINGS);
    setReadings([...readingsRef.current]);
    if (initialReadings.length > 0) {
      setLastReading(initialReadings[initialReadings.length - 1]);
    }
  }, []);

  return {
    isConnected,
    lastReading,
    readings,
    alerts,
    setAlerts,
    aiAnalysis,
    setAiAnalysis,
    initReadings,
  };
}
