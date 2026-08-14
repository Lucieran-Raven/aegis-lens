/**
 * API client for session-related operations
 */

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8082';

export interface CreateSessionRequest {
  candidate_name: string;
  hr_user_id: string;
  scheduled_time?: string;
  duration_minutes: number;
  metadata?: Record<string, any>;
}

export interface SessionResponse {
  session_id: string;
  candidate_name: string;
  hr_user_id: string;
  status: string;
  created_at: string;
  scheduled_time?: string;
  duration_minutes: number;
  metadata: Record<string, any>;
}

/**
 * Create a new interview session
 */
export async function createSession(request: CreateSessionRequest): Promise<SessionResponse> {
  const token = localStorage.getItem('auth_token');
  const response = await fetch(`${API_URL}/sessions`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    throw new Error(`Failed to create session: ${response.statusText}`);
  }

  return await response.json();
}

/**
 * Get a session by ID
 */
export async function getSession(sessionId: string): Promise<SessionResponse> {
  const token = localStorage.getItem('auth_token');
  const response = await fetch(`${API_URL}/sessions/${sessionId}`, {
    headers: {
      'Authorization': `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    throw new Error(`Failed to get session: ${response.statusText}`);
  }

  return await response.json();
}

/**
 * List all sessions
 */
export async function listSessions(hrUserId?: string, status?: string): Promise<SessionResponse[]> {
  const token = localStorage.getItem('auth_token');
  const params = new URLSearchParams();
  if (hrUserId) params.append('hr_user_id', hrUserId);
  if (status) params.append('status', status);

  const response = await fetch(`${API_URL}/sessions?${params.toString()}`, {
    headers: {
      'Authorization': `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    throw new Error(`Failed to list sessions: ${response.statusText}`);
  }

  return await response.json();
}

/**
 * Update session status
 */
export async function updateSessionStatus(sessionId: string, newStatus: string): Promise<{status: string; session_id: string; new_status: string}> {
  const token = localStorage.getItem('auth_token');
  console.log(`[updateSessionStatus] Calling ${API_URL}/sessions/${sessionId}/status?new_status=${newStatus}`);
  console.log(`[updateSessionStatus] Token exists: ${!!token}`);
  
  try {
    const response = await fetch(`${API_URL}/sessions/${sessionId}/status?new_status=${newStatus}`, {
      method: 'PATCH',
      headers: {
        'Authorization': `Bearer ${token}`,
      },
    });

    console.log(`[updateSessionStatus] Response status: ${response.status}`);
    
    if (!response.ok) {
      const errorText = await response.text();
      console.error(`[updateSessionStatus] Error response: ${errorText}`);
      throw new Error(`Failed to update session status: ${response.statusText} - ${errorText}`);
    }

    return await response.json();
  } catch (error) {
    console.error(`[updateSessionStatus] Fetch error:`, error);
    throw error;
  }
}
