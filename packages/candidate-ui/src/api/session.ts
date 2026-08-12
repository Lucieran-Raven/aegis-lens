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
