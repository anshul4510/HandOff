import { useEffect, useState, useRef } from 'react';
import { PredictionResponse } from '@/types';

export function useIssueRiskSocket(issueId: string | undefined) {
  const [liveRisk, setLiveRisk] = useState<PredictionResponse | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeout = useRef<NodeJS.Timeout | null>(null);
  
  useEffect(() => {
    if (!issueId) return;

    function connect() {
      const token = localStorage.getItem('token') || '';
      const wsUrl = `ws://127.0.0.1:8000/api/ws/issues/${issueId}?token=${token}`;
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        setIsConnected(true);
        if (reconnectTimeout.current) clearTimeout(reconnectTimeout.current);
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          setLiveRisk(data as PredictionResponse);
        } catch (e) {
          console.error("Failed to parse websocket message", e);
        }
      };

      ws.onclose = () => {
        setIsConnected(false);
        // Exponential backoff reconnect logic could go here
        reconnectTimeout.current = setTimeout(connect, 3000);
      };
      
      ws.onerror = () => {
        ws.close();
      };
    }

    connect();

    return () => {
      if (reconnectTimeout.current) clearTimeout(reconnectTimeout.current);
      if (wsRef.current) wsRef.current.close();
    };
  }, [issueId]);

  return { liveRisk, isConnected };
}
