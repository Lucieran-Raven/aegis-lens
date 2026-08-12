import { useState } from 'react';
import { useDashboardStore } from '../store/useDashboardStore';
import { useWebSocket } from '../hooks/useWebSocket';
import { Header } from '../components/Header';
import { Sidebar } from '../components/Sidebar';
import { TrustScore } from '../components/TrustScore';
import { AgentStatus } from '../components/AgentStatus';
import { IntelligenceFeed } from '../components/IntelligenceFeed';
import { QuestionCoPilot } from '../components/QuestionCoPilot';
import { CandidateAnalytics } from '../components/CandidateAnalytics';
import { VideoFeed } from '../components/VideoFeed';
import { LiveTranscript } from '../components/LiveTranscript';
import { EmotionalDashboard } from '../components/EmotionalDashboard';
import { ContradictionAlerts } from '../components/ContradictionAlerts';
import { RealTimeFactCheck } from '../components/RealTimeFactCheck';
import { QuestionQueue } from '../components/QuestionQueue';
import { ScoringMetrics } from '../components/ScoringMetrics';
import { SessionControls } from '../components/SessionControls';
import { NewInterviewForm } from '../components/NewInterviewForm';
import { UpcomingInterviews } from '../components/UpcomingInterviews';

const WS_URL = import.meta.env.VITE_API_URL 
  ? `${import.meta.env.VITE_API_URL.replace(/^https?:\/\//, 'ws://')}/ws`
  : 'ws://localhost:8082/ws';

export function Dashboard() {
  const { isConnected, selectedCandidate } = useDashboardStore();
  const [showNewForm, setShowNewForm] = useState(false);
  useWebSocket(WS_URL);

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />

      <div className="flex">
        <Sidebar />

        <main className="flex-1 p-6">
          {!selectedCandidate ? (
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <h1 className="text-2xl font-semibold text-gray-900">Interview Dashboard</h1>
                <button
                  onClick={() => setShowNewForm(!showNewForm)}
                  className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors"
                >
                  {showNewForm ? 'Cancel' : 'New Interview'}
                </button>
              </div>

              {showNewForm ? (
                <NewInterviewForm
                  onSuccess={() => {
                    setShowNewForm(false);
                  }}
                  onCancel={() => setShowNewForm(false)}
                />
              ) : (
                <UpcomingInterviews />
              )}
            </div>
          ) : (
            <div className="space-y-6">
              {/* Top Row: Video Feed and Trust Score */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-2">
                  <VideoFeed />
                </div>
                <div>
                  <TrustScore />
                </div>
              </div>

              {/* Second Row: Agent Status and Emotional Dashboard */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <AgentStatus />
                <EmotionalDashboard />
              </div>

              {/* Third Row: Intelligence Feed and Question CoPilot */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <IntelligenceFeed />
                <QuestionCoPilot />
              </div>

              {/* Fourth Row: Candidate Analytics and Scoring Metrics */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <CandidateAnalytics />
                <ScoringMetrics />
              </div>

              {/* Fifth Row: Live Transcript and Contradiction Alerts */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <LiveTranscript />
                <ContradictionAlerts />
              </div>

              {/* Sixth Row: Real-time Fact Check and Question Queue */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <RealTimeFactCheck />
                <QuestionQueue />
              </div>

              {/* Session Controls */}
              <SessionControls />
            </div>
          )}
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
