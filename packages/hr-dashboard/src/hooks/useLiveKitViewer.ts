// packages/hr-dashboard/src/hooks/useLiveKitViewer.ts
import { useEffect, useState, useRef, useCallback } from 'react';
import { Room, RoomEvent, RemoteTrack } from 'livekit-client';

interface UseLiveKitViewerProps {
  roomId: string;
  identity: string;
  onConnected?: () => void;
  onDisconnected?: () => void;
  onError?: (error: Error) => void;
  onCandidateJoined?: (identity: string) => void;
  onCandidateLeft?: (identity: string) => void;
}

interface UseLiveKitViewerReturn {
  room: Room | null;
  candidateStream: MediaStream | null;
  isConnected: boolean;
  isConnecting: boolean;
  error: string | null;
  candidateIdentity: string | null;
  participantCount: number;
  connect: () => Promise<void>;
  disconnect: () => void;
}

export function useLiveKitViewer({
  roomId,
  identity,
  onConnected,
  onDisconnected,
  onError,
  onCandidateJoined,
  onCandidateLeft
}: UseLiveKitViewerProps): UseLiveKitViewerReturn {
  const [room, setRoom] = useState<Room | null>(null);
  const [candidateStream, setCandidateStream] = useState<MediaStream | null>(null);
  const [candidateIdentity, setCandidateIdentity] = useState<string | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [isConnecting, setIsConnecting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [participantCount, setParticipantCount] = useState(0);
  
  const roomRef = useRef<Room | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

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
            role: 'hr'
          })
        }
      );

      if (!tokenResponse.ok) {
        const errorData = await tokenResponse.json();
        throw new Error(errorData.detail || 'Failed to get LiveKit token');
      }

      const { token, url } = await tokenResponse.json();

      // 2. Create room instance (HR as viewer)
      const newRoom = new Room({
        adaptiveStream: true,
        dynacast: true,
      });

      // 3. Set up event listeners
      newRoom.on(RoomEvent.Connected, () => {
        console.log('✅ LiveKit Viewer: Connected to room', roomId);
        setIsConnected(true);
        setIsConnecting(false);
        onConnected?.();
      });

      newRoom.on(RoomEvent.Disconnected, () => {
        console.log('❌ LiveKit Viewer: Disconnected');
        setIsConnected(false);
        setIsConnecting(false);
        setCandidateStream(null);
        setCandidateIdentity(null);
        setParticipantCount(0);
        onDisconnected?.();
      });

      newRoom.on(RoomEvent.ParticipantConnected, (participant) => {
        console.log('👤 Participant joined:', participant.identity);
        setParticipantCount(prev => prev + 1);
        
        // Check if this is a candidate (not HR)
        if (!participant.identity.includes('hr-')) {
          setCandidateIdentity(participant.identity);
          onCandidateJoined?.(participant.identity);
        }
      });

      newRoom.on(RoomEvent.ParticipantDisconnected, (participant) => {
        console.log('👋 Participant left:', participant.identity);
        setParticipantCount(prev => Math.max(0, prev - 1));
        
        if (participant.identity === candidateIdentity) {
          setCandidateIdentity(null);
          setCandidateStream(null);
          onCandidateLeft?.(participant.identity);
        }
      });

      newRoom.on(RoomEvent.TrackSubscribed, (track, publication, participant) => {
        console.log('📹 Track subscribed:', track.kind, 'from', participant.identity);
        
        // Only handle video tracks from candidate
        if (
          track.kind === 'video' && 
          !participant.identity.includes('hr-')
        ) {
          // Create or update stream
          if (!streamRef.current) {
            streamRef.current = new MediaStream();
          }
          
          // Add track to stream
          const mediaStreamTrack = track.mediaStreamTrack;
          if (mediaStreamTrack && !streamRef.current.getTracks().includes(mediaStreamTrack)) {
            streamRef.current.addTrack(mediaStreamTrack);
            setCandidateStream(streamRef.current);
            console.log('✅ Candidate video stream received');
          }
        }
      });

      newRoom.on(RoomEvent.TrackUnsubscribed, (track, publication, participant) => {
        console.log('📹 Track unsubscribed:', track.kind, 'from', participant.identity);
        
        if (
          track.kind === 'video' && 
          !participant.identity.includes('hr-') &&
          streamRef.current
        ) {
          // Remove track from stream
          const mediaStreamTrack = track.mediaStreamTrack;
          if (mediaStreamTrack && streamRef.current.getTracks().includes(mediaStreamTrack)) {
            streamRef.current.removeTrack(mediaStreamTrack);
            if (streamRef.current.getTracks().length === 0) {
              setCandidateStream(null);
            } else {
              setCandidateStream(streamRef.current);
            }
          }
        }
      });

      newRoom.on(RoomEvent.Reconnecting, () => {
        console.log('🔄 LiveKit Viewer: Reconnecting...');
      });

      newRoom.on(RoomEvent.Reconnected, () => {
        console.log('✅ LiveKit Viewer: Reconnected');
      });

      // 4. Connect to room
      await newRoom.connect(url, token, {
        autoSubscribe: true,
        publish: false, // HR doesn't publish
      });

      roomRef.current = newRoom;
      setRoom(newRoom);

    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Unknown error';
      console.error('❌ LiveKit viewer connection failed:', errorMessage);
      setError(errorMessage);
      setIsConnecting(false);
      onError?.(err as Error);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [roomId, identity]);

  const disconnect = useCallback(() => {
    if (roomRef.current) {
      roomRef.current.disconnect();
      roomRef.current = null;
      setRoom(null);
      setIsConnected(false);
      setCandidateStream(null);
      setCandidateIdentity(null);
    }
  }, []);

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
    candidateStream,
    isConnected,
    isConnecting,
    error,
    candidateIdentity,
    participantCount,
    connect,
    disconnect
  };
}
