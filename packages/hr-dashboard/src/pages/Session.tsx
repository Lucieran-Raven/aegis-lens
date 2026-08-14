import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useDashboardStore, Candidate } from '../store/useDashboardStore';
import { useWebSocket } from '../hooks/useWebSocket';
import { Header } from '../components/Header';
import { Sidebar } from '../components/Sidebar';
import { AgentStatus } from '../components/AgentStatus';
import { IntelligenceFeed } from '../components/IntelligenceFeed';
import { QuestionCoPilot } from '../components/QuestionCoPilot';
import { VideoFeed } from '../components/VideoFeed';
import { QuestionQueue } from '../components/QuestionQueue';
import { SessionControls } from '../components/SessionControls';
import { getSession, SessionResponse } from '../api/session';

const WS_URL = import.meta.env.VITE_API_URL 
  ? `${import.meta.env.VITE_API_URL.replace(/^https?:\/\//, 'ws://')}/ws`
  : 'ws://localhost:8082/ws';

export function Session() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();
  const { selectedCandidate, setSelectedCandidate, isConnected } = useDashboardStore();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const { sendMessage } = useWebSocket(WS_URL);

  // Subscribe to session updates when connected
  useEffect(() => {
    if (isConnected && sessionId) {
      sendMessage({ type: 'subscribe', session_id: sessionId });
      console.log(`Subscribed to session ${sessionId}`);
    }
  }, [isConnected, sessionId, sendMessage]);

  useEffect(() => {
    if (!sessionId) {
      setError('No session ID provided');
      setLoading(false);
      return;
    }

    let isMounted = true;

    async function loadSession() {
      try {
        setLoading(true);
        setError(null);
        
        const sessionData: SessionResponse = await getSession(sessionId);
        
        // Only update state if component is still mounted
        if (isMounted) {
          // Convert session data to Candidate format for the store
          const candidate: Candidate = {
            id: sessionData.hr_user_id,
            name: sessionData.candidate_name,
            email: `${sessionData.candidate_name.toLowerCase().replace(/\s+/g, '.')}@example.com`,
            role: 'candidate',
            status: sessionData.status as 'pending' | 'interviewing' | 'completed' | 'rejected',
            trustScore: 0, // Will be updated by WebSocket
            sessionId: sessionData.session_id,
            startTime: sessionData.created_at ? new Date(sessionData.created_at) : undefined,
          };
          
          setSelectedCandidate(candidate);
        }
      } catch (err) {
        console.error('Failed to load session:', err);
        if (isMounted) {
          setError(err instanceof Error ? err.message : 'Failed to load session');
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    }

    loadSession();

    return () => {
      isMounted = false;
    };
  }, [sessionId, setSelectedCandidate]);

  const handleBackToDashboard = () => {
    setSelectedCandidate(null);
    navigate('/');
  };

  // Cleanup when leaving session
  useEffect(() => {
    return () => {
      setSelectedCandidate(null);
    };
  }, [setSelectedCandidate]);

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Header />
        <div className="flex">
          <Sidebar />
          <main className="flex-1 p-6">
            <div className="flex items-center justify-center h-64">
              <div className="text-gray-500">Loading session...</div>
            </div>
          </main>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Header />
        <div className="flex">
          <Sidebar />
          <main className="flex-1 p-6">
            <div className="bg-red-50 border border-red-200 rounded-lg p-6">
              <h2 className="text-lg font-semibold text-red-800 mb-2">Error</h2>
              <p className="text-red-600 mb-4">{error}</p>
              <button
                onClick={handleBackToDashboard}
                className="bg-red-600 text-white px-4 py-2 rounded-lg hover:bg-red-700 transition-colors"
              >
                Back to Dashboard
              </button>
            </div>
          </main>
        </div>
      </div>
    );
  }

  if (!selectedCandidate) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Header />
        <div className="flex">
          <Sidebar />
          <main className="flex-1 p-6">
            <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-6">
              <h2 className="text-lg font-semibold text-yellow-800 mb-2">Session Not Found</h2>
              <p className="text-yellow-600 mb-4">Could not load session data.</p>
              <button
                onClick={handleBackToDashboard}
                className="bg-yellow-600 text-white px-4 py-2 rounded-lg hover:bg-yellow-700 transition-colors"
              >
                Back to Dashboard
              </button>
            </div>
          </main>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />

      <div className="flex">
        <Sidebar />

        <main className="flex-1 p-6">
          <div className="space-y-6">
            {/* Header with back button */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-4">
                <button
                  onClick={handleBackToDashboard}
                  className="text-gray-600 hover:text-gray-800 transition-colors"
                >
                  ← Back to Dashboard
                </button>
                <h1 className="text-2xl font-semibold text-gray-900">
                  Session: {selectedCandidate.name}
                </h1>
              </div>
              <div className="text-sm text-gray-500">
                Session ID: {selectedCandidate.sessionId}
              </div>
            </div>

            {/* Top Row: Video Feed */}
            <div className="grid grid-cols-1 gap-6">
              <VideoFeed sessionId={sessionId || ''} />
            </div>

            {/* Second Row: Agent Status */}
            <div className="grid grid-cols-1 gap-6">
              <AgentStatus />
            </div>

            {/* Third Row: Intelligence Feed and Question CoPilot */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <IntelligenceFeed />
              <QuestionCoPilot />
            </div>

            {/* Fourth Row: Question Queue */}
            <div className="grid grid-cols-1 gap-6">
              <QuestionQueue />
            </div>

            {/* Session Controls */}
            <SessionControls />
          </div>
        </main>
      </div>

      {/* Connection Status Indicator */}
      <div className={`fixed bottom-4 right-4 px-4 py-2 rounded-full text-white text-sm font-medium ${
        isConnected ? 'bg-success-500' : 'bg-danger-500'
      }`}>
        {isConnected ? '● Connected' : '● Disconnected'}
      </div>
    </div>
  );
}
