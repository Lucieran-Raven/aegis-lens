#!/usr/bin/env python3
"""Test WebSocket join-room with Redis-stored token"""

import http.client
import json
import asyncio
import websockets
from datetime import datetime, timedelta, timezone
import jwt
import sys
import os

# Add common module to path
sys.path.append(os.path.join(os.path.dirname(__file__), '.'))

# Configuration
JWT_SECRET = "your_jwt_secret_key_change_this_in_production"
JWT_ALGORITHM = "HS256"
ORCHESTRATOR_URL = "localhost"
ORCHESTRATOR_PORT = 8082
SIGNALING_URL = "signaling"  # Docker network hostname
SIGNALING_PORT = 8083

def create_jwt_token(subject: str, role: str) -> str:
    """Create a proper JWT token"""
    expire = datetime.now(timezone.utc) + timedelta(hours=24)
    now = datetime.now(timezone.utc) - timedelta(minutes=1)
    
    to_encode = {
        "sub": subject,
        "role": role,
        "exp": expire,
        "iat": now,
    }
    
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)

def create_session(token: str) -> dict:
    """Create a session via orchestrator API"""
    conn = http.client.HTTPConnection(ORCHESTRATOR_URL, ORCHESTRATOR_PORT)
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {token}'
    }
    data = json.dumps({
        'candidate_name': 'Test User',
        'hr_user_id': 'admin',
        'duration_minutes': 30
    })
    
    conn.request('POST', '/sessions', data, headers)
    response = conn.getresponse()
    body = response.read().decode()
    conn.close()
    
    return {'status': response.status, 'body': body}

async def test_websocket_join(jwt_token: str, invite_token: str, session_id: str):
    """Test WebSocket connection and room join"""
    uri = f"ws://{SIGNALING_URL}:{SIGNALING_PORT}"
    
    print(f"Connecting to WebSocket at {uri}...")
    async with websockets.connect(uri) as websocket:
        print("[OK] Connected to WebSocket")
        
        # Send JWT token as first message
        await websocket.send(json.dumps({"type": "auth", "token": jwt_token}))
        response = await websocket.recv()
        print(f"[OK] Auth response: {response}")
        
        # Send join-room message with Redis-stored token
        join_message = {
            "type": "join-room",
            "roomId": session_id,  # Use actual session ID from created session
            "token": invite_token
        }
        await websocket.send(json.dumps(join_message))
        print(f"[OK] Sent join-room with token: {invite_token[:20]}...")
        
        # Wait for response
        response = await websocket.recv()
        print(f"[OK] Join response: {response}")
        
        return response

def main():
    print("=" * 60)
    print("Testing WebSocket join-room with Redis-stored token")
    print("=" * 60)
    
    # Step 1: Create JWT token
    print("\n[1] Creating JWT token...")
    jwt_token = create_jwt_token("admin", "admin")
    print(f"[OK] JWT token created: {jwt_token[:50]}...")
    
    # Step 2: Create session
    print("\n[2] Creating session via orchestrator...")
    session_response = create_session(jwt_token)
    print(f"[OK] Session response: {session_response}")
    
    if session_response['status'] != 200:
        print(f"[FAIL] Failed to create session: {session_response}")
        return
    
    session_data = json.loads(session_response['body'])
    invite_token = session_data.get('invite_token')
    session_id = session_data.get('session_id')
    
    print(f"[OK] Session created with ID: {session_id}")
    print(f"[OK] Invite token: {invite_token}")
    
    # Step 3: Test WebSocket join
    print("\n[3] Testing WebSocket join-room...")
    try:
        response = asyncio.run(test_websocket_join(jwt_token, invite_token, session_id))
        print(f"\n[SUCCESS] WebSocket join-room completed")
        print(f"[SUCCESS] Response: {response}")
    except Exception as e:
        print(f"\n[FAIL] {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
