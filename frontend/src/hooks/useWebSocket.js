import { useState, useRef, useCallback, useEffect } from 'react';

const WS_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8000';

/**
 * Hook for WebSocket connection to a collaboration room.
 */
export function useWebSocket(roomCode, options = {}) {
  const { username = 'Anonymous', language = 'ASL', token = null, autoConnect = false } = options;

  const [isConnected, setIsConnected] = useState(false);
  const [messages, setMessages] = useState([]);
  const [participants, setParticipants] = useState([]);
  const [error, setError] = useState(null);

  const wsRef = useRef(null);
  const heartbeatRef = useRef(null);
  const reconnectRef = useRef(null);
  const reconnectAttempts = useRef(0);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    const params = new URLSearchParams({ username, language });
    if (token) params.set('token', token);

    const url = `${WS_URL}/api/live/${roomCode}?${params}`;

    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => {
      setIsConnected(true);
      setError(null);
      reconnectAttempts.current = 0;

      // Start heartbeat
      heartbeatRef.current = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: 'heartbeat' }));
        }
      }, 25000);
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);

        if (data.type === 'room_state') {
          setParticipants(data.content?.participants || []);
          const history = data.content?.message_history || [];
          setMessages(history);
          return;
        }

        if (data.type === 'heartbeat_ack') return;

        if (data.type === 'system') {
          if (data.participant_count !== undefined) {
            // Participant count changed — will be updated via room_state
          }
        }

        setMessages((prev) => [...prev, data]);
      } catch {
        // ignore malformed messages
      }
    };

    ws.onclose = (event) => {
      setIsConnected(false);
      clearInterval(heartbeatRef.current);

      if (event.code !== 1000 && reconnectAttempts.current < 5) {
        const delay = Math.min(1000 * 2 ** reconnectAttempts.current, 30000);
        reconnectRef.current = setTimeout(() => {
          reconnectAttempts.current += 1;
          connect();
        }, delay);
      }
    };

    ws.onerror = () => {
      setError('WebSocket connection error');
    };
  }, [roomCode, username, language, token]);

  const disconnect = useCallback(() => {
    clearTimeout(reconnectRef.current);
    clearInterval(heartbeatRef.current);
    reconnectAttempts.current = 999; // prevent reconnect

    if (wsRef.current) {
      wsRef.current.close(1000, 'User disconnected');
      wsRef.current = null;
    }
    setIsConnected(false);
    setMessages([]);
    setParticipants([]);
  }, []);

  const sendMessage = useCallback((type, content, extra = {}) => {
    if (wsRef.current?.readyState !== WebSocket.OPEN) return false;

    wsRef.current.send(
      JSON.stringify({ type, content, ...extra })
    );
    return true;
  }, []);

  const sendChat = useCallback(
    (text) => sendMessage('chat', text),
    [sendMessage]
  );

  const requestTranslation = useCallback(
    (translationType, content, lang = 'ASL') =>
      sendMessage('translation_request', content, {
        translation_type: translationType,
        language: lang,
      }),
    [sendMessage]
  );

  const changeLanguage = useCallback(
    (lang) => sendMessage('language_change', '', { language: lang }),
    [sendMessage]
  );

  // Auto-connect if requested
  useEffect(() => {
    if (autoConnect && roomCode) connect();
    return () => disconnect();
  }, [autoConnect, roomCode]); // eslint-disable-line

  return {
    isConnected,
    messages,
    participants,
    error,
    connect,
    disconnect,
    sendChat,
    sendMessage,
    requestTranslation,
    changeLanguage,
  };
}
