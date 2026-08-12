/**
 * API client for session-related operations
 */

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8082';

export interface SessionValidationRequest {
  session_id: string;
}

export interface SessionValidationResponse {
  valid: boolean;
  session_id: string;
  message?: string;
}

export interface InviteTokenLookupRequest {
  invite_token: string;
}

export interface InviteTokenLookupResponse {
  session_id: string;
  candidate_name: string;
  status: string;
}

/**
 * Validate a session ID before joining
 */
export async function validateSession(sessionId: string): Promise<SessionValidationResponse> {
  try {
    const response = await fetch(`${API_URL}/sessions/validate`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ session_id: sessionId }),
    });

    if (!response.ok) {
      throw new Error(`Validation failed: ${response.statusText}`);
    }

    return await response.json();
  } catch (error) {
    console.error('Session validation error:', error);
    throw error;
  }
}

/**
 * Look up a session by invite token
 */
export async function lookupSessionByToken(inviteToken: string): Promise<InviteTokenLookupResponse> {
  try {
    const response = await fetch(`${API_URL}/sessions/lookup-token`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ invite_token: inviteToken }),
    });

    if (!response.ok) {
      throw new Error(`Token lookup failed: ${response.statusText}`);
    }

    return await response.json();
  } catch (error) {
    console.error('Invite token lookup error:', error);
    throw error;
  }
}
