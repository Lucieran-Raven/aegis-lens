import { useState, useEffect, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Monitor } from 'lucide-react';
import { VideoFeed } from '../components/VideoFeed';
import { SelfView } from '../components/SelfView';
import { QuestionDisplay } from '../components/QuestionDisplay';
import { Controls } from '../components/Controls';
import { StatusBar } from '../components/StatusBar';
import { LoadingOverlay } from '../components/Loading';
import { useSessionStore, useMediaStore, useConnectionStore, useTelemetryStore } from '../store/useSessionStore';
import { useLiveKit } from '../hooks/useLiveKit';
import { useWebSocket } from '../hooks/useWebSocket';
import { usePhysics } from '../hooks/usePhysics';

export function Session() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();

  // Validate environment variables in production
  if (import.meta.env.PROD && !import.meta.env.VITE_SIGNALING_URL) {
    throw new Error('VITE_SIGNALING_URL must be set in production builds');
  }
  if (import.meta.env.PROD && !import.meta.env.VITE_API_URL) {
    throw new Error('VITE_API_URL must be set in production builds');
  }

  // LiveKit hook - MUST be called first before using localParticipant
  const [candidateId] = useState(() => {
    return localStorage.getItem('candidateId') || `candidate-${Date.now()}`;
  });

  const {
    localParticipant,
    isConnected: liveKitConnected,
    isConnecting: liveKitConnecting,
    error: liveKitError,
    toggleMute,
    toggleVideo,
    toggleScreenShare: toggleScreenShareLiveKit,
    disconnect: disconnectLiveKit
  } = useLiveKit({
    roomId: sessionId || '',
    identity: candidateId,
    onConnected: () => {
      console.log('🎥 Candidate connected to interview');
    },
    onDisconnected: () => {
      console.log('👋 Candidate left interview');
    },
    onError: (err) => {
      console.error('❌ Connection error:', err);
    }
  });

  // Store state
  const timeRemaining = useSessionStore((state) => state.timeRemaining);
  const setTimeRemaining = useSessionStore((state) => state.setTimeRemaining);
  const currentQuestion = useSessionStore((state) => state.currentQuestion);
  const questionIndex = useSessionStore((state) => state.questionIndex);
  const totalQuestions = useSessionStore((state) => state.totalQuestions);

  const isCameraEnabled = useMediaStore((state) => state.isCameraEnabled);
  const isMicrophoneEnabled = useMediaStore((state) => state.isMicrophoneEnabled);
  const isScreenSharing = useMediaStore((state) => state.isScreenSharing);
  const cameraStream = useMediaStore((state) => state.cameraStream);
  const setCameraEnabled = useMediaStore((state) => state.setCameraEnabled);
  const setMicrophoneEnabled = useMediaStore((state) => state.setMicrophoneEnabled);
  const setScreenSharing = useMediaStore((state) => state.setScreenSharing);
  const setCameraStream = useMediaStore((state) => state.setCameraStream);

  // ✅ FIXED: Safely access localParticipant with optional chaining
  const isMicEnabled = localParticipant?.isMicrophoneEnabled ?? false;
  const isCamEnabled = localParticipant?.isCameraEnabled ?? false;
  const isScreenShareEnabled = localParticipant?.isScreenShareEnabled ?? false;

  // Update camera stream from LiveKit local participant
  useEffect(() => {
    if (localParticipant) {
      const videoTrack = localParticipant.videoTrackPublications.values().next().value?.videoTrack;
      if (videoTrack && videoTrack.mediaStream) {
        setCameraStream(videoTrack.mediaStream);
      }
    }
  }, [localParticipant, setCameraStream]);

  // Enable camera/mic when LiveKit connects
  useEffect(() => {
    if (localParticipant) {
      setCameraEnabled(localParticipant.isCameraEnabled);
      setMicrophoneEnabled(localParticipant.isMicrophoneEnabled);
      setScreenSharing(localParticipant.isScreenShareEnabled);
    }
  }, [localParticipant, setCameraEnabled, setMicrophoneEnabled, setScreenSharing]);

  const websocketConnected = useConnectionStore((state) => state.websocketConnected);
  const latency = useConnectionStore((state) => state.latency);

  // Local state
  const [isLoading, setIsLoading] = useState(true);
  const [remoteStream, setRemoteStream] = useState<MediaStream | null>(null);
  const timerRef = useRef<NodeJS.Timeout | null>(null);
  const timeRemainingRef = useRef(timeRemaining);
  const localVideoRef = useRef<HTMLVideoElement>(null);

  // Keep ref in sync with state
  useEffect(() => {
    timeRemainingRef.current = timeRemaining;
  }, [timeRemaining]);

  // Stable callbacks
  const handleRemoteStream = useCallback((stream: MediaStream) => {
    setRemoteStream(stream);
  }, []);

  // WebSocket hook
  useWebSocket({
    url: `${import.meta.env.VITE_API_URL || 'ws://localhost:8082'}/ws`,
    sessionId: sessionId || '',
    onMessage: (data) => {
      console.log('WebSocket message:', data);
    },
  });

  // Get telemetry from store
  const chronosScore = useTelemetryStore((state) => state.chronosScore);
  const echoScore = useTelemetryStore((state) => state.echoScore);
  const irisScore = useTelemetryStore((state) => state.irisScore);
  const lipsyncScore = useTelemetryStore((state) => state.lipsyncScore);

  // Send telemetry to orchestrator via HTTP
  useEffect(() => {
    if (chronosScore !== null || echoScore !== null || irisScore !== null || lipsyncScore !== null) {
      fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8082'}/sessions/${sessionId}/telemetry`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          chronosScore,
          echoScore,
          irisScore,
          lipsyncScore,
        }),
      }).catch(() => {});
    }
  }, [chronosScore, echoScore, irisScore, lipsyncScore, sessionId]);

  // Physics analysis hook
  const { isInitialized: physicsInitialized, analyzeFrame } = usePhysics({
    enabled: true,
    wasmPath: '/wasm/',
    onResult: (result) => {
      // Send physics results to telemetry store
      useTelemetryStore.getState().updateTelemetry({
        chronosScore: result.chronos,
        echoScore: result.echo,
        irisScore: result.iris,
        lipsyncScore: result.lipsync,
      });
    },
  });

  useEffect(() => {
    // Initialize session
    const initSession = async () => {
      try {
        // LiveKit connects automatically via the hook
        setIsLoading(false);
      } catch (error) {
        console.error('Error initializing session:', error);
        setIsLoading(false);
      }
    };

    initSession();

    return () => {
      disconnectLiveKit();
    };
  }, [sessionId, disconnectLiveKit]);

  useEffect(() => {
    // Clear any existing timer
    if (timerRef.current) {
      clearInterval(timerRef.current);
    }

    // Only start timer if timeRemaining > 0
    if (timeRemaining > 0) {
      timerRef.current = setInterval(() => {
        setTimeRemaining(timeRemainingRef.current - 1);
      }, 1000);
    }

    return () => {
      if (timerRef.current) {
        clearInterval(timerRef.current);
      }
    };
  }, [timeRemaining]);

  // Set srcObject on hidden video element for physics analysis
  useEffect(() => {
    if (localVideoRef.current && cameraStream) {
      (localVideoRef.current as any).srcObject = cameraStream;
    }
  }, [cameraStream]);

  // Run physics analysis on local camera stream
  useEffect(() => {
    if (!cameraStream || !physicsInitialized || !localVideoRef.current) return;

    const analysisInterval = setInterval(async () => {
      if (localVideoRef.current) {
        await analyzeFrame(localVideoRef.current);
      }
    }, 1000); // Analyze every second

    return () => {
      clearInterval(analysisInterval);
    };
  }, [cameraStream, physicsInitialized, analyzeFrame]);

  const handleEndCall = () => {
    disconnectLiveKit();
    navigate('/');
  };

  const handleToggleCamera = () => {
    toggleVideo();
  };

  const handleToggleMicrophone = () => {
    toggleMute();
  };

  const handleToggleScreenShare = async () => {
    await toggleScreenShareLiveKit();
  };

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  if (isLoading) {
    return <LoadingOverlay text="Connecting to session..." />;
  }

  return (
    <div className="min-h-screen bg-gray-900 flex flex-col">
      {/* Header */}
      <header className="bg-gray-800 border-b border-gray-700 px-4 md:px-6 py-4">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-2 md:gap-4">
            <h1 className="text-white font-semibold text-sm md:text-base">Aegis Lens</h1>
            <span className="text-gray-400 hidden md:inline">|</span>
            <span className="text-gray-300 text-sm hidden md:inline">Session: {sessionId}</span>
            <span className="text-gray-300 text-sm md:hidden">{sessionId?.slice(0, 8)}...</span>
          </div>
          <div className="flex items-center gap-2 md:gap-4">
            <div className="text-gray-300 text-sm font-mono">
              {formatTime(timeRemaining)}
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 flex flex-col lg:flex-row overflow-hidden">
        {/* Video Area */}
        <div className="flex-1 p-4 md:p-6 relative">
          <div className="h-full bg-gray-800 rounded-lg overflow-hidden relative">
            {/* Main Video Feed */}
            <VideoFeed 
              stream={remoteStream} 
              className="w-full h-full"
              placeholder="Waiting for interviewer..."
            />

            {/* Self View (PiP) */}
            <SelfView stream={cameraStream} />

            {/* Hidden video element for physics analysis */}
            <video
              ref={localVideoRef}
              muted
              playsInline
              className="hidden"
            />

            {/* Screen Share Preview */}
            {isScreenShareEnabled && (
              <div className="absolute top-4 right-4 w-64 h-48 bg-gray-800 rounded-lg overflow-hidden border-2 border-primary-500 shadow-lg z-30">
                <div className="absolute top-2 left-2 flex items-center gap-1 bg-gray-800/80 px-2 py-1 rounded">
                  <Monitor className="w-3 h-3 text-primary-400" />
                  <span className="text-xs text-white">Screen Share</span>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Sidebar */}
        <div className="w-full lg:w-80 bg-gray-800 border-t lg:border-t-0 lg:border-l border-gray-700 p-4 md:p-6 overflow-y-auto max-h-96 lg:max-h-full">
          <div className="space-y-4 md:space-y-6">
            {/* Question Display */}
            {currentQuestion && (
              <QuestionDisplay
                question={currentQuestion}
                questionNumber={questionIndex + 1}
                totalQuestions={totalQuestions}
                timeRemaining={timeRemaining}
              />
            )}

            {/* Instructions */}
            <div className="card bg-gray-700">
              <h3 className="text-white font-semibold mb-3 text-sm md:text-base">Instructions</h3>
              <ul className="text-gray-300 text-xs md:text-sm space-y-2">
                <li>• Keep your camera on at all times</li>
                <li>• Speak clearly and at a normal pace</li>
                <li>• Ensure good lighting</li>
                <li>• Minimize background noise</li>
              </ul>
            </div>
          </div>
        </div>
      </main>

      {/* Footer Controls */}
      <footer className="bg-gray-800 border-t border-gray-700 px-4 md:px-6 py-4">
        <div className="max-w-7xl mx-auto flex items-center justify-center gap-2 md:gap-4">
          <Controls
            isCameraEnabled={isCamEnabled}
            isMicrophoneEnabled={isMicEnabled}
            isScreenSharing={isScreenShareEnabled}
            onToggleCamera={handleToggleCamera}
            onToggleMicrophone={handleToggleMicrophone}
            onToggleScreenShare={handleToggleScreenShare}
            onEndCall={handleEndCall}
          />
        </div>
      </footer>

      {/* Status Bar */}
      <StatusBar
        isConnected={liveKitConnected || websocketConnected}
        latency={latency}
      />
    </div>
  );
}
