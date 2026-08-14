import { useEffect, useRef, useState, useCallback } from 'react';
import { useConnectionStore, useMediaStore } from '../store/useSessionStore';

// Module-level flag to prevent StrictMode double-connection
let isConnectingGlobally = false;

interface WebRTCConfig {
  signalingUrl: string;
  sessionId: string;
  onStream?: (stream: MediaStream) => void;
  onDataChannel?: (data: any) => void;
}

interface WebRTCState {
  isConnected: boolean;
  isConnecting: boolean;
  error: string | null;
  localStream: MediaStream | null;
  remoteStream: MediaStream | null;
}

export function useWebRTC(config: WebRTCConfig) {
  const [state, setState] = useState<WebRTCState>({
    isConnected: false,
    isConnecting: false,
    error: null,
    localStream: null,
    remoteStream: null,
  });

  const peerConnectionRef = useRef<RTCPeerConnection | null>(null);
  const localStreamRef = useRef<MediaStream | null>(null);
  const dataChannelRef = useRef<RTCDataChannel | null>(null);
  const configRef = useRef(config);
  const isMountedRef = useRef(true);
  const setWebrtcConnected = useConnectionStore((state) => state.setWebrtcConnected);
  const setCameraStream = useMediaStore((state) => state.setCameraStream);

  // Keep configRef updated when config changes
  useEffect(() => {
    configRef.current = config;
  }, [config]);

  // Track mount status
  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  const createPeerConnection = useCallback(() => {
    const pc = new RTCPeerConnection({
      iceServers: [
        { urls: 'stun:stun.l.google.com:19302' },
        { urls: 'stun:stun1.l.google.com:19302' },
      ],
    });

    pc.onicecandidate = (event) => {
      if (event.candidate) {
        // Send ICE candidate via signaling server
      }
    };

    pc.onconnectionstatechange = () => {
      console.log('Connection state:', pc.connectionState);
      const connected = pc.connectionState === 'connected';
      setState((prev) => ({
        ...prev,
        isConnected: connected,
      }));
      setWebrtcConnected(connected);
    };

    pc.ontrack = (event) => {
      console.log('Received remote track');
      const remoteStream = new MediaStream();
      event.streams[0].getTracks().forEach((track) => {
        remoteStream.addTrack(track);
      });
      setState((prev) => ({ ...prev, remoteStream }));
      configRef.current.onStream?.(remoteStream);
    };

    return pc;
  }, []);

  const connect = useCallback(async () => {
    // Prevent StrictMode double-connection using module-level flag
    if (isConnectingGlobally) {
      return;
    }

    isConnectingGlobally = true;

    // Prevent StrictMode double-connection: if we already have a stream, don't reconnect
    if (localStreamRef.current && peerConnectionRef.current) {
      console.log('Already connected, skipping duplicate connection');
      isConnectingGlobally = false;
      return;
    }

    // Clean up any existing connection before starting a new one
    if (peerConnectionRef.current) {
      peerConnectionRef.current.close();
      peerConnectionRef.current = null;
    }

    if (localStreamRef.current) {
      localStreamRef.current.getTracks().forEach((track) => track.stop());
      localStreamRef.current = null;
    }

    if (dataChannelRef.current) {
      dataChannelRef.current.close();
      dataChannelRef.current = null;
    }

    setWebrtcConnected(false);

    try {
      if (!isMountedRef.current) {
        isConnectingGlobally = false;
        return;
      }

      setState((prev) => ({ ...prev, isConnecting: true, error: null }));

      // Get local media stream
      const stream = await navigator.mediaDevices.getUserMedia({
        video: true,
        audio: true,
      });

      if (!isMountedRef.current) {
        stream.getTracks().forEach((track) => track.stop());
        isConnectingGlobally = false;
        return;
      }

      localStreamRef.current = stream;
      setState((prev) => ({ ...prev, localStream: stream }));
      setCameraStream(stream);

      // Create peer connection
      const pc = createPeerConnection();
      peerConnectionRef.current = pc;

      // Add local tracks to peer connection
      stream.getTracks().forEach((track) => {
        pc.addTrack(track, stream);
      });

      // Create data channel
      const dataChannel = pc.createDataChannel('telemetry');
      dataChannelRef.current = dataChannel;

      dataChannel.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          configRef.current.onDataChannel?.(data);
        } catch (error) {
          console.error('Error parsing data channel message:', error);
        }
      };

      // Create offer
      const offer = await pc.createOffer();
      await pc.setLocalDescription(offer);

      if (!isMountedRef.current) {
        pc.close();
        isConnectingGlobally = false;
        return;
      }

      // Send offer via signaling server
      setState((prev) => ({ ...prev, isConnecting: false }));
    } catch (error) {
      console.error('WebRTC connection error:', error);
      if (isMountedRef.current) {
        setState((prev) => ({
          ...prev,
          isConnecting: false,
          error: error instanceof Error ? error.message : 'Connection failed',
        }));
      }
    } finally {
      isConnectingGlobally = false;
    }
  }, [createPeerConnection, setWebrtcConnected, setCameraStream]);

  const disconnect = useCallback(() => {
    if (peerConnectionRef.current) {
      peerConnectionRef.current.close();
      peerConnectionRef.current = null;
    }

    if (localStreamRef.current) {
      localStreamRef.current.getTracks().forEach((track) => track.stop());
      localStreamRef.current = null;
    }

    if (dataChannelRef.current) {
      dataChannelRef.current.close();
      dataChannelRef.current = null;
    }

    setWebrtcConnected(false);
    setCameraStream(null);
    setState({
      isConnected: false,
      isConnecting: false,
      error: null,
      localStream: null,
      remoteStream: null,
    });
  }, [setWebrtcConnected, setCameraStream]);

  const sendData = useCallback((data: any) => {
    if (dataChannelRef.current && dataChannelRef.current.readyState === 'open') {
      dataChannelRef.current.send(JSON.stringify(data));
    }
  }, []);

  useEffect(() => {
    return () => {
      disconnect();
    };
  }, [disconnect]);

  return {
    ...state,
    connect,
    disconnect,
    sendData,
  };
}
