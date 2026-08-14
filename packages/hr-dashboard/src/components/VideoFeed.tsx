// packages/hr-dashboard/src/components/VideoFeed.tsx
import { useRef, useEffect, useState } from 'react';
import { useLiveKitViewer } from '../hooks/useLiveKitViewer';
import './VideoFeed.css';

interface VideoFeedProps {
  sessionId: string;
  hrId?: string;
}

export function VideoFeed({ sessionId, hrId = 'hr-viewer' }: VideoFeedProps) {
  const [hrIdentity] = useState(() => {
    return `hr-${hrId}-${Date.now()}`;
  });

  const {
    candidateStream,
    isConnected,
    isConnecting,
    error,
    candidateIdentity,
    participantCount,
  } = useLiveKitViewer({
    roomId: sessionId,
    identity: hrIdentity,
    onConnected: () => {
      console.log('📺 HR viewer connected to room');
    },
    onDisconnected: () => {
      console.log('📺 HR viewer disconnected');
    },
    onCandidateJoined: (identity) => {
      console.log('📺 Candidate joined:', identity);
    },
    onCandidateLeft: (identity) => {
      console.log('📺 Candidate left:', identity);
    }
  });

  const videoRef = useRef<HTMLVideoElement>(null);
  const [isVideoPlaying, setIsVideoPlaying] = useState(false);

  // Set video stream
  useEffect(() => {
    const videoElement = videoRef.current;
    if (videoElement && candidateStream) {
      videoElement.srcObject = candidateStream;
      videoElement.play()
        .then(() => {
          setIsVideoPlaying(true);
          console.log('✅ Video playing');
        })
        .catch((err) => {
          console.error('❌ Video play failed:', err);
          setIsVideoPlaying(false);
        });
    } else if (videoElement) {
      videoElement.srcObject = null;
      setIsVideoPlaying(false);
    }

    return () => {
      if (videoElement) {
        videoElement.srcObject = null;
      }
    };
  }, [candidateStream]);

  // Handle errors
  if (error) {
    return (
      <div className="video-feed error">
        <div className="error-icon">⚠️</div>
        <h3>Connection Error</h3>
        <p>{error}</p>
        <button onClick={() => window.location.reload()}>Retry</button>
      </div>
    );
  }

  // Loading state
  if (isConnecting) {
    return (
      <div className="video-feed loading">
        <div className="spinner">🔄</div>
        <p>Connecting to interview...</p>
      </div>
    );
  }

  return (
    <div className="video-feed">
      {/* Main video */}
      <video
        ref={videoRef}
        autoPlay
        playsInline
        className={`candidate-video ${isVideoPlaying ? 'active' : 'inactive'}`}
        poster="/placeholder-video.jpg"
      />

      {/* Placeholder overlay */}
      {!candidateStream && (
        <div className="placeholder-overlay">
          <div className="placeholder-content">
            <div className="waiting-icon">⏳</div>
            <h3>Waiting for Candidate</h3>
            <p className="status-text">
              {isConnected ? 'Connected to room' : 'Connecting...'}
            </p>
            {candidateIdentity && (
              <p className="candidate-name">Candidate: {candidateIdentity}</p>
            )}
            <p className="participant-count">
              {participantCount} participant{participantCount !== 1 ? 's' : ''} in room
            </p>
          </div>
        </div>
      )}

      {/* Status overlay */}
      <div className="video-status">
        <span className={`status-badge ${isConnected ? 'connected' : 'disconnected'}`}>
          {isConnected ? '🟢 Live' : '🔴 Offline'}
        </span>
        {candidateIdentity && (
          <span className="candidate-badge">
            👤 {candidateIdentity}
          </span>
        )}
      </div>

      {/* Controls overlay (show on hover) */}
      <div className="video-controls-overlay">
        <button 
          className="control-btn"
          onClick={() => {
            if (videoRef.current) {
              if (videoRef.current.paused) {
                videoRef.current.play();
              } else {
                videoRef.current.pause();
              }
            }
          }}
        >
          ⏯️
        </button>
        <button 
          className="control-btn"
          onClick={() => {
            if (videoRef.current) {
              videoRef.current.muted = !videoRef.current.muted;
            }
          }}
        >
          🔇
        </button>
        <button 
          className="control-btn"
          onClick={() => {
            if (videoRef.current) {
              videoRef.current.requestFullscreen?.();
            }
          }}
        >
          ⛶
        </button>
      </div>
    </div>
  );
}
