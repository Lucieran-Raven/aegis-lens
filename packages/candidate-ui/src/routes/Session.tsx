// packages/candidate-ui/src/routes/Session.tsx
import { useParams, useNavigate } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { useLiveKit } from '../hooks/useLiveKit';
import { 
  useTracks, 
  VideoTrack,
  RoomProvider
} from '@livekit/components-react';
import { Track } from 'livekit-client';
import { usePhysics } from '../hooks/usePhysics';

export function CandidateSession() {
  const { id: roomId } = useParams();
  const navigate = useNavigate();
  const [candidateId] = useState(() => {
    return localStorage.getItem('candidateId') || `candidate-${Date.now()}`;
  });

  const {
    room,
    localParticipant,
    isConnected,
    isConnecting,
    error,
    toggleMute,
    toggleVideo,
    toggleScreenShare,
    disconnect
  } = useLiveKit({
    roomId: roomId || '',
    identity: candidateId,
    onConnected: () => console.log('🎥 Candidate connected'),
    onDisconnected: () => console.log('👋 Candidate left'),
    onError: (err) => console.error('❌ Connection error:', err)
  });

  const isMicEnabled = localParticipant?.isMicrophoneEnabled ?? false;
  const isCamEnabled = localParticipant?.isCameraEnabled ?? false;
  const isScreenSharing = localParticipant?.isScreenShareEnabled ?? false;

  const { analyzeFrame, trustScore } = usePhysics();

  useEffect(() => {
    if (!isConnected) return;

    const interval = setInterval(() => {
      const analysis = analyzeFrame();
      if (analysis) {
        fetch(`http://localhost:8082/sessions/${roomId}/telemetry`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            timestamp: Date.now(),
            ...analysis,
            trustScore: trustScore
          })
        }).catch(err => console.error('Failed to send telemetry:', err));
      }
    }, 5000);

    return () => clearInterval(interval);
  }, [isConnected, analyzeFrame, roomId, trustScore]);

  const handleLeave = () => {
    if (confirm('Are you sure you want to leave the interview?')) {
      disconnect();
      navigate('/candidate/thank-you');
    }
  };

  if (error) {
    return (
      <div className="candidate-session error">
        <h2>❌ Connection Failed</h2>
        <p>{error}</p>
        <button onClick={() => window.location.reload()}>Retry</button>
      </div>
    );
  }

  if (isConnecting || !room) {
    return (
      <div className="candidate-session loading">
        <div className="spinner">🔄</div>
        <h2>Connecting to interview...</h2>
        <p>Please wait while we establish your connection</p>
      </div>
    );
  }

  return (
    <RoomProvider room={room}>
      <div className="candidate-session">
        <div className="video-grid">
          <RemoteVideos />
          
          {localParticipant && (
            <div className="self-view">
              <VideoTrack 
                track={localParticipant.videoTrackPublications?.values().next().value?.videoTrack} 
              />
              <div className="participant-label">You</div>
            </div>
          )}

          {!localParticipant?.videoTrackPublications?.values().next().value && (
            <div className="placeholder">
              <p>Waiting for video to start...</p>
            </div>
          )}
        </div>

        <div className="controls-bar">
          <button 
            onClick={toggleMute}
            className={`control-btn ${isMicEnabled ? 'active' : 'muted'}`}
          >
            {isMicEnabled ? '🎤' : '🔇'} 
            {isMicEnabled ? 'Mute' : 'Unmute'}
          </button>

          <button 
            onClick={toggleVideo}
            className={`control-btn ${isCamEnabled ? 'active' : 'muted'}`}
          >
            {isCamEnabled ? '📷' : '🚫'} 
            {isCamEnabled ? 'Stop Video' : 'Start Video'}
          </button>

          <button 
            onClick={toggleScreenShare}
            className={`control-btn ${isScreenSharing ? 'active' : ''}`}
          >
            📺 {isScreenSharing ? 'Stop Sharing' : 'Share Screen'}
          </button>

          <button 
            onClick={handleLeave}
            className="control-btn leave"
          >
            🔴 Leave
          </button>
        </div>

        <div className="connection-status">
          <span className={isConnected ? 'connected' : 'disconnected'}>
            {isConnected ? '🟢 Connected' : '🔴 Disconnected'}
          </span>
          <span className="room-id">Room: {roomId}</span>
        </div>
      </div>
    </RoomProvider>
  );
}

// ✅ Remote Videos component — INSIDE RoomProvider context
function RemoteVideos() {
  const remoteTracks = useTracks(
    [Track.Source.Camera, Track.Source.ScreenShare],
    { onlySubscribed: true }
  );

  if (remoteTracks.length === 0) {
    return (
      <div className="remote-placeholder">
        <p>Waiting for HR to join...</p>
      </div>
    );
  }

  return (
    <>
      {remoteTracks.map((track) => (
        <div key={track.publication.trackSid} className="remote-video">
          <VideoTrack track={track} />
          <div className="participant-label">HR Interviewer</div>
        </div>
      ))}
    </>
  );
}