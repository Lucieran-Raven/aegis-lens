// packages/candidate-ui/src/hooks/useLiveKit.ts
import { useEffect, useState, useRef, useCallback } from 'react';
import { Room, RoomEvent, LocalParticipant } from 'livekit-client';

interface UseLiveKitProps {
  roomId: string;
  identity: string;
  onConnected?: () => void;
  onDisconnected?: () => void;
  onError?: (error: Error) => void;
}

interface UseLiveKitReturn {
  room: Room | null;
  localParticipant: LocalParticipant | null;
  isConnected: boolean;
  isConnecting: boolean;
  error: string | null;
  connect: () => Promise<void>;
  disconnect: () => void;
  toggleMute: () => void;
  toggleVideo: () => void;
  toggleScreenShare: () => Promise<void>;
}

export function useLiveKit({
  roomId,
  identity,
  onConnected,
  onDisconnected,
  onError
}: UseLiveKitProps): UseLiveKitReturn {
  const [room, setRoom] = useState<Room | null>(null);
  const [localParticipant, setLocalParticipant] = useState<LocalParticipant | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [isConnecting, setIsConnecting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  const roomRef = useRef<Room | null>(null);
  const reconnectAttempts = useRef(0);
  const maxReconnectAttempts = 3;

  const connect = useCallback(async () => {
    if (isConnected || isConnecting) return;
    
    setIsConnecting(true);
    setError(null);

    try {
      // 1. Get token from orchestrator
      const tokenResponse = await fetch(
        `${
          import.meta.env.VITE_API_URL || 'http://localhost:8082'
        }/sessions/${roomId}/livekit-token`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ 
            identity: identity,
            role: 'candidate'
          })
        }
      );

      if (!tokenResponse.ok) {
        const errorData = await tokenResponse.json();
        throw new Error(errorData.detail || 'Failed to get LiveKit token');
      }

      const { token, url } = await tokenResponse.json();

      // 2. Create room instance
      const newRoom = new Room({
        adaptiveStream: true,
        dynacast: true,
        publishDefaults: {
          videoSimulcastLayers: [
            { width: 320, height: 180, quality: 'low' },
            { width: 640, height: 360, quality: 'mid' },
            { width: 1280, height: 720, quality: 'high' },
          ],
          videoCodec: 'vp8',
          audioPreset: 'speech',
        },
      });

      // 3. Set up event listeners
      newRoom.on(RoomEvent.Connected, () => {
        console.log('✅ LiveKit: Connected to room', roomId);
        setIsConnected(true);
        setIsConnecting(false);
        setLocalParticipant(newRoom.localParticipant);
        onConnected?.();
      });

      newRoom.on(RoomEvent.Disconnected, () => {
        console.log('❌ LiveKit: Disconnected from room');
        setIsConnected(false);
        setIsConnecting(false);
        onDisconnected?.();
      });

      newRoom.on(RoomEvent.ParticipantConnected, (participant) => {
        console.log('👤 Participant joined:', participant.identity);
      });

      newRoom.on(RoomEvent.ParticipantDisconnected, (participant) => {
        console.log('👋 Participant left:', participant.identity);
      });

      newRoom.on(RoomEvent.TrackSubscribed, (track, publication, participant) => {
        console.log('📹 Track subscribed:', track.kind, 'from', participant.identity);
      });

      newRoom.on(RoomEvent.TrackUnsubscribed, (track, publication, participant) => {
        console.log('📹 Track unsubscribed:', track.kind, 'from', participant.identity);
      });

      newRoom.on(RoomEvent.Reconnecting, () => {
        console.log('🔄 LiveKit: Reconnecting...');
      });

      newRoom.on(RoomEvent.Reconnected, () => {
        console.log('✅ LiveKit: Reconnected');
        reconnectAttempts.current = 0;
      });

      newRoom.on(RoomEvent.SignalConnected, () => {
        console.log('🔌 LiveKit: Signal connected');
      });

      // 4. Connect to room
      await newRoom.connect(url, token, {
        autoSubscribe: true,
        publish: true,
      });

      // 5. Enable camera and microphone
      try {
        await newRoom.localParticipant.enableCameraAndMicrophone();
        console.log('🎥 Camera and microphone enabled');
      } catch (mediaError) {
        console.warn('⚠️ Could not enable camera/microphone:', mediaError);
        // Try to enable individually
        try {
          await newRoom.localParticipant.enableCamera();
          console.log('📷 Camera enabled (without mic)');
        } catch (camError) {
          console.error('❌ Camera failed:', camError);
        }
        try {
          await newRoom.localParticipant.enableMicrophone();
          console.log('🎤 Microphone enabled (without camera)');
        } catch (micError) {
          console.error('❌ Microphone failed:', micError);
        }
      }

      roomRef.current = newRoom;
      setRoom(newRoom);
      setLocalParticipant(newRoom.localParticipant);

    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Unknown error';
      console.error('❌ LiveKit connection failed:', errorMessage);
      setError(errorMessage);
      setIsConnecting(false);
      onError?.(err as Error);

      // Retry logic
      if (reconnectAttempts.current < maxReconnectAttempts) {
        reconnectAttempts.current++;
        console.log(`🔄 Retry ${reconnectAttempts.current}/${maxReconnectAttempts}...`);
        setTimeout(() => connect(), 2000 * reconnectAttempts.current);
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [roomId, identity]);

  const disconnect = useCallback(() => {
    if (roomRef.current) {
      roomRef.current.disconnect();
      roomRef.current = null;
      setRoom(null);
      setLocalParticipant(null);
      setIsConnected(false);
    }
  }, []);

  const toggleMute = useCallback(() => {
    if (localParticipant) {
      localParticipant.setMicrophoneEnabled(!localParticipant.isMicrophoneEnabled);
    }
  }, [localParticipant]);

  const toggleVideo = useCallback(() => {
    if (localParticipant) {
      localParticipant.setCameraEnabled(!localParticipant.isCameraEnabled);
    }
  }, [localParticipant]);

  const toggleScreenShare = useCallback(async () => {
    if (!localParticipant) return;
    
    try {
      if (localParticipant.isScreenShareEnabled) {
        await localParticipant.disableScreenShare();
        console.log('📺 Screen share stopped');
      } else {
        await localParticipant.enableScreenShare();
        console.log('📺 Screen share started');
      }
    } catch (err) {
      console.error('❌ Screen share failed:', err);
    }
  }, [localParticipant]);

  // Auto-connect on mount
  useEffect(() => {
    if (roomId && identity) {
      connect();
    }

    return () => {
      disconnect();
    };
  }, [roomId, identity, connect, disconnect]);

  return {
    room,
    localParticipant,
    isConnected,
    isConnecting,
    error,
    connect,
    disconnect,
    toggleMute,
    toggleVideo,
    toggleScreenShare,
  };
}
