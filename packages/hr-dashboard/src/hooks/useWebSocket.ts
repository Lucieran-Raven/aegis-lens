import { useEffect, useRef, useCallback, useState } from 'react';
import { useDashboardStore } from '../store/useDashboardStore';
import { useAuth } from '../contexts/AuthContext';

interface WebSocketMessage {
  type: 'candidate_update' | 'agent_status' | 'intelligence' | 'question' | 'scoring' | 'transcript' | 'heartbeat' | 'session_update' | 'connected' | 'pong' | 'ping' | 'subscribed';
  data: any;
  timestamp: string;
  user_id?: string;
  session_id?: string;
}

export function useWebSocket(url: string) {
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout> | number>();
  const heartbeatIntervalRef = useRef<ReturnType<typeof setInterval> | number>();
  const messageQueueRef = useRef<any[]>([]);
  const reconnectAttemptsRef = useRef(0);
  const maxReconnectAttempts = 10;
  
  const [lastMessageTime, setLastMessageTime] = useState<Date | null>(null);
  
  const { setConnected, updateAgentStatus, addIntelligenceItem, addQuestion, updateScoringMetrics, updateCandidate } = useDashboardStore();
  const { token } = useAuth();

  const connect = useCallback(() => {
    // Prevent double-connection: don't connect if already connecting or open
    if (wsRef.current && (wsRef.current.readyState === WebSocket.OPEN || wsRef.current.readyState === WebSocket.CONNECTING)) {
      console.log(`[WS ${new Date().toISOString()}] Already connecting/connected, skipping`);
      return;
    }

    try {
      console.log(`[WS ${new Date().toISOString()}] Connecting to WebSocket...`);
      // Don't add token to URL - send as first message instead
      wsRef.current = new WebSocket(url);

      wsRef.current.onopen = () => {
        console.log(`[WS ${new Date().toISOString()}] Connected successfully, state: ${wsRef.current?.readyState}`);
        
        // Send auth message first (required by server) - only if truly OPEN
        if (wsRef.current?.readyState === WebSocket.OPEN && token) {
          try {
            wsRef.current.send(JSON.stringify({ type: 'auth', token }));
            console.log(`[WS ${new Date().toISOString()}] Auth message sent`);
          } catch (error) {
            console.error(`[WS ${new Date().toISOString()}] Failed to send auth:`, error);
          }
        } else {
          console.error(`[WS ${new Date().toISOString()}] Cannot send auth - socket not OPEN (state: ${wsRef.current?.readyState})`);
        }
        
        setConnected(true);
        reconnectAttemptsRef.current = 0;
        
        // Send queued messages
        while (messageQueueRef.current.length > 0) {
          const message = messageQueueRef.current.shift();
          if (wsRef.current?.readyState === WebSocket.OPEN) {
            wsRef.current.send(JSON.stringify(message));
          }
        }
        
        // Start heartbeat
        startHeartbeat();
      };

      wsRef.current.onmessage = (event) => {
        try {
          const message: WebSocketMessage = JSON.parse(event.data);
          setLastMessageTime(new Date());
          
          // Handle pong response to ping
          if (message.type === 'pong') {
            console.log(`[WS ${new Date().toISOString()}] Received pong`);
            return;
          }
          
          // Handle connection confirmation
          if (message.type === 'connected') {
            console.log(`[WS ${new Date().toISOString()}] Server confirmed connection for user ${message.user_id}`);
            return;
          }
          
          handleMessage(message);
        } catch (error) {
          console.error('Error parsing WebSocket message:', error);
        }
      };

      wsRef.current.onerror = (error) => {
        console.error('WebSocket error:', error);
      };

      wsRef.current.onclose = () => {
        console.log(`[WS ${new Date().toISOString()}] Disconnected`);
        setConnected(false);
        stopHeartbeat();
        
        // Exponential backoff reconnection
        if (reconnectAttemptsRef.current < maxReconnectAttempts) {
          const backoffDelay = Math.min(1000 * Math.pow(2, reconnectAttemptsRef.current), 30000);
          reconnectAttemptsRef.current++;
          
          console.log(`Reconnection attempt ${reconnectAttemptsRef.current} in ${backoffDelay}ms`);
          
          reconnectTimeoutRef.current = setTimeout(() => {
            connect();
          }, backoffDelay);
        } else {
          console.error('Max reconnection attempts reached');
        }
      };
    } catch (error) {
      console.error('Error creating WebSocket connection:', error);
    }
  }, [url, token, setConnected]);

  const disconnect = useCallback(() => {
    console.log(`[WS ${new Date().toISOString()}] Manual disconnect called`);
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    
    if (heartbeatIntervalRef.current) {
      clearInterval(heartbeatIntervalRef.current);
    }
    
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    
    messageQueueRef.current = [];
    reconnectAttemptsRef.current = 0;
    setConnected(false);
  }, [setConnected]);

  const startHeartbeat = useCallback(() => {
    heartbeatIntervalRef.current = setInterval(() => {
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        console.log(`[WS ${new Date().toISOString()}] Sending ping`);
        try {
          wsRef.current.send(JSON.stringify({ type: 'ping' }));
        } catch (error) {
          console.error(`[WS ${new Date().toISOString()}] Failed to send ping:`, error);
        }
      } else {
        console.log(`[WS ${new Date().toISOString()}] Skipping ping - not OPEN (state: ${wsRef.current?.readyState})`);
      }
    }, 15000); // Send ping every 15 seconds (under 30s timeout)
  }, []);

  const stopHeartbeat = useCallback(() => {
    if (heartbeatIntervalRef.current) {
      clearInterval(heartbeatIntervalRef.current);
    }
  }, []);

  const sendMessage = useCallback((message: any) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message));
    } else {
      console.warn('WebSocket is not connected, queuing message');
      messageQueueRef.current.push(message);
    }
  }, []);

  const handleMessage = useCallback((message: WebSocketMessage) => {
    switch (message.type) {
      case 'candidate_update':
        if (message.data.id) {
          updateCandidate(message.data.id, message.data);
        }
        break;
      
      case 'agent_status':
        if (message.data.name) {
          updateAgentStatus(message.data.name, {
            name: message.data.name,
            status: message.data.status,
            lastUpdate: new Date(message.timestamp),
            metrics: message.data.metrics,
          });
        }
        break;
      
      case 'intelligence':
        addIntelligenceItem({
          id: message.data.id || Date.now().toString(),
          type: message.data.type,
          severity: message.data.severity,
          message: message.data.message,
          timestamp: new Date(message.timestamp),
          sessionId: message.data.sessionId,
        });
        break;
      
      case 'question':
        addQuestion({
          id: message.data.id || Date.now().toString(),
          text: message.data.text,
          suggestedBy: message.data.suggestedBy,
          status: message.data.status || 'pending',
          timestamp: new Date(message.timestamp),
        });
        break;
      
      case 'scoring':
        updateScoringMetrics(message.data);
        break;
      
      case 'transcript':
        // Handle transcript updates
        console.log('Transcript update:', message.data);
        break;
      
      case 'session_update':
        // Handle session status updates - trigger refresh of session list
        console.log('Session update received:', message.data);
        // Dispatch a custom event for components to listen to
        window.dispatchEvent(new CustomEvent('session_update', { detail: message.data }));
        break;
      
      case 'subscribed':
        // Handle subscription confirmation
        console.log('Subscribed to session:', message.session_id);
        break;
      
      default:
        console.warn('Unknown message type:', message.type);
    }
  }, [updateCandidate, updateAgentStatus, addIntelligenceItem, addQuestion, updateScoringMetrics]);

  useEffect(() => {
    connect();

    return () => {
      disconnect();
    };
  }, [url, token]); // Only reconnect when URL or token changes, not on every render

  return {
    sendMessage,
    disconnect,
    lastMessageTime,
  };
}
