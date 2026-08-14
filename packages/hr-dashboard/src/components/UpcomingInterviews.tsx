import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Calendar, Clock, User, Video, MoreVertical, Copy, Check } from 'lucide-react';
import { listSessions, updateSessionStatus, type SessionResponse } from '../api/session';

export function UpcomingInterviews() {
  const navigate = useNavigate();
  const [sessions, setSessions] = useState<SessionResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [copiedToken, setCopiedToken] = useState<string | null>(null);

  const loadSessions = async () => {
    setLoading(true);
    setError(null);
    try {
      // Get user ID from AuthContext storage
      const userStr = localStorage.getItem('user');
      const user = userStr ? JSON.parse(userStr) : null;
      const hrUserId = user?.id || 'hr_user';
      
      const data = await listSessions(hrUserId); // Get all sessions, not just scheduled
      setSessions(data);
    } catch (err) {
      console.error('Failed to load sessions:', err);
      setError('Failed to load upcoming interviews');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSessions();

    // Listen for session updates from WebSocket
    const handleSessionUpdate = () => {
      console.log('Session update event received, refreshing sessions');
      loadSessions();
    };

    window.addEventListener('session_update', handleSessionUpdate);

    return () => {
      window.removeEventListener('session_update', handleSessionUpdate);
    };
  }, []);

  const handleStartInterview = async (sessionId: string) => {
    try {
      await updateSessionStatus(sessionId, 'in_progress');
      // Navigate to the session monitoring page
      navigate(`/session/${sessionId}`);
    } catch (err) {
      console.error('Failed to start interview:', err);
      alert('Failed to start interview');
    }
  };

  const handleCopyInviteLink = (session: SessionResponse) => {
    const candidateUrl = import.meta.env.VITE_CANDIDATE_URL || 'http://localhost:3000';
    const inviteLink = `${candidateUrl}/join?token=${session.invite_token}`;
    navigator.clipboard.writeText(inviteLink);
    setCopiedToken(session.session_id);
    setTimeout(() => setCopiedToken(null), 2000);
  };

  const formatDate = (dateString: string) => {
    if (!dateString) return 'Not scheduled';
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow-lg p-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Upcoming Interviews</h2>
        <div className="text-center py-8 text-gray-500">Loading...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-white rounded-lg shadow-lg p-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Upcoming Interviews</h2>
        <div className="text-center py-8 text-red-600">{error}</div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow-lg p-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-semibold text-gray-900">Upcoming Interviews</h2>
        <button
          onClick={loadSessions}
          className="text-sm text-blue-600 hover:text-blue-700"
        >
          Refresh
        </button>
      </div>

      {sessions.length === 0 ? (
        <div className="text-center py-8 text-gray-500">
          <Calendar className="w-12 h-12 mx-auto mb-3 text-gray-300" />
          <p>No upcoming interviews scheduled</p>
        </div>
      ) : (
        <div className="space-y-3">
          {sessions.map((session) => (
            <div
              key={session.session_id}
              className="border border-gray-200 rounded-lg p-4 hover:border-blue-300 transition-colors"
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <h3 className="font-medium text-gray-900 flex items-center gap-2">
                    <User className="w-4 h-4 text-gray-400" />
                    {session.candidate_name}
                  </h3>
                  <div className="mt-2 space-y-1 text-sm text-gray-600">
                    <div className="flex items-center gap-2">
                      <Calendar className="w-4 h-4" />
                      {formatDate(session.scheduled_time || session.created_at)}
                    </div>
                    <div className="flex items-center gap-2">
                      <Clock className="w-4 h-4" />
                      {session.duration_minutes} minutes
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => handleCopyInviteLink(session)}
                    className="flex items-center gap-1 px-3 py-1.5 border border-gray-300 text-gray-700 text-sm rounded-lg hover:bg-gray-50 transition-colors"
                    title="Copy invite link"
                  >
                    {copiedToken === session.session_id ? (
                      <>
                        <Check className="w-4 h-4" />
                        Copied
                      </>
                    ) : (
                      <>
                        <Copy className="w-4 h-4" />
                        Invite
                      </>
                    )}
                  </button>
                  <button
                    onClick={() => handleStartInterview(session.session_id)}
                    className="flex items-center gap-1 px-3 py-1.5 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700 transition-colors"
                  >
                    <Video className="w-4 h-4" />
                    Start
                  </button>
                  <button className="p-1.5 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors">
                    <MoreVertical className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
