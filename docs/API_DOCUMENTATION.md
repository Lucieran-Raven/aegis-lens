# AEGIS LENS - API Documentation

## Overview

The AEGIS LENS API provides RESTful endpoints for managing candidates, interview sessions, agent analysis, and real-time signaling. The API is built with FastAPI and follows OpenAPI 3.0 specification.

## Base URLs

| Service | Base URL | Port |
|---------|----------|------|
| Agents | http://localhost:8081 | 8081 |
| Orchestrator | http://localhost:8082 | 8082 |
| Signaling | http://localhost:8083 | 8083 |
| Candidate UI | http://localhost:3002 | 3002 |
| HR Dashboard | http://localhost:3003 | 3003 |

## Authentication

Currently, the system uses basic authentication for development. Production deployment will implement JWT-based authentication.

### Development Authentication

```http
Authorization: Basic <base64_encoded_credentials>
```

### Production Authentication (JWT)

```http
Authorization: Bearer <jwt_token>
```

## Response Format

All API responses follow this structure:

### Success Response

```json
{
  "success": true,
  "data": {},
  "message": "Operation successful",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

### Error Response

```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "Error description",
    "details": {}
  },
  "timestamp": "2024-01-01T00:00:00Z"
}
```

---

## Agents Service (Port 8081)

### Health Check

**Endpoint:** `GET /health`

**Description:** Check the health status of the Agents service.

**Request:**
```http
GET /health HTTP/1.1
Host: localhost:8081
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T00:00:00Z",
  "service": "agents"
}
```

**Status Codes:**
- `200 OK` - Service is healthy
- `503 Service Unavailable` - Service is unhealthy

---

### Analyze Candidate

**Endpoint:** `POST /analyze`

**Description:** Analyze a candidate using various AI agents (Chronos, Echo, Iris, Lipsync).

**Request:**
```http
POST /analyze HTTP/1.1
Host: localhost:8081
Content-Type: application/json

{
  "candidate_id": "uuid",
  "session_id": "uuid",
  "analysis_type": "full",
  "data": {
    "video_url": "https://example.com/video.mp4",
    "audio_url": "https://example.com/audio.wav",
    "resume_text": "Candidate resume content...",
    "linkedin_profile": "https://linkedin.com/in/candidate"
  }
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "analysis_id": "uuid",
    "candidate_id": "uuid",
    "session_id": "uuid",
    "results": {
      "chronos": {
        "agent": "chronos",
        "score": 0.85,
        "confidence": 0.92,
        "status": "clear",
        "metrics": {
          "mean_jitter": 15.2,
          "std_jitter": 2.8,
          "mean_pause_duration": 1.5,
          "speech_rate": 150.0
        },
        "timestamp": "2024-01-01T00:00:00Z"
      },
      "echo": {
        "agent": "echo",
        "score": 0.78,
        "confidence": 0.88,
        "status": "suspicious",
        "metrics": {
          "audio_similarity": 0.65,
          "spectral_match": 0.72
        },
        "timestamp": "2024-01-01T00:00:00Z"
      },
      "iris": {
        "agent": "iris",
        "score": 0.90,
        "confidence": 0.95,
        "status": "clear",
        "metrics": {
          "blink_rate": 15.0,
          "gaze_consistency": 0.85,
          "eye_contact_duration": 0.75
        },
        "timestamp": "2024-01-01T00:00:00Z"
      },
      "lipsync": {
        "agent": "lipsync",
        "score": 0.82,
        "confidence": 0.89,
        "status": "clear",
        "metrics": {
          "sync_accuracy": 0.88,
          "lip_movement_variance": 0.12
        },
        "timestamp": "2024-01-01T00:00:00Z"
      }
    },
    "overall_score": 0.84,
    "overall_confidence": 0.91,
    "timestamp": "2024-01-01T00:00:00Z"
  },
  "message": "Analysis completed successfully",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

**Request Schema:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| candidate_id | string | Yes | Unique candidate identifier |
| session_id | string | Yes | Unique session identifier |
| analysis_type | string | Yes | Type of analysis: "full", "quick", "custom" |
| data | object | Yes | Analysis data object |
| data.video_url | string | No | URL to candidate video |
| data.audio_url | string | No | URL to candidate audio |
| data.resume_text | string | No | Text content of resume |
| data.linkedin_profile | string | No | LinkedIn profile URL |

**Status Codes:**
- `200 OK` - Analysis completed successfully
- `400 Bad Request` - Invalid request parameters
- `500 Internal Server Error` - Analysis failed

---

## Orchestrator Service (Port 8082)

### Health Check

**Endpoint:** `GET /health`

**Description:** Check the health status of the Orchestrator service.

**Request:**
```http
GET /health HTTP/1.1
Host: localhost:8082
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T00:00:00Z",
  "service": "orchestrator",
  "dependencies": {
    "agents": "connected",
    "redis": "connected",
    "postgres": "connected",
    "neo4j": "connected",
    "timescale": "connected"
  }
}
```

**Status Codes:**
- `200 OK` - Service is healthy
- `503 Service Unavailable` - Service is unhealthy

---

### Calculate Trust Score

**Endpoint:** `POST /trust-score`

**Description:** Calculate a comprehensive trust score based on agent results and intelligence data.

**Request:**
```http
POST /trust-score HTTP/1.1
Host: localhost:8082
Content-Type: application/json

{
  "candidate_id": "uuid",
  "session_id": "uuid",
  "agent_results": {
    "chronos": {
      "score": 0.85,
      "confidence": 0.92,
      "status": "clear"
    },
    "echo": {
      "score": 0.78,
      "confidence": 0.88,
      "status": "suspicious"
    },
    "iris": {
      "score": 0.90,
      "confidence": 0.95,
      "status": "clear"
    },
    "lipsync": {
      "score": 0.82,
      "confidence": 0.89,
      "status": "clear"
    }
  },
  "intelligence_data": [
    {
      "source": "linkedin",
      "type": "employment",
      "confidence": 0.95,
      "verified": true
    }
  ]
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "candidate_id": "uuid",
    "session_id": "uuid",
    "trust_score": 0.84,
    "confidence": 0.91,
    "breakdown": {
      "chronos_weight": 0.25,
      "chronos_score": 0.85,
      "echo_weight": 0.25,
      "echo_score": 0.78,
      "iris_weight": 0.25,
      "iris_score": 0.90,
      "lipsync_weight": 0.25,
      "lipsync_score": 0.82,
      "intelligence_bonus": 0.05
    },
    "risk_factors": [
      {
        "agent": "echo",
        "factor": "audio_suspicion",
        "severity": "medium",
        "description": "Audio patterns show potential manipulation"
      }
    ],
    "recommendations": [
      "Verify employment history manually",
      "Conduct additional technical interview"
    ],
    "timestamp": "2024-01-01T00:00:00Z"
  },
  "message": "Trust score calculated successfully",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

**Request Schema:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| candidate_id | string | Yes | Unique candidate identifier |
| session_id | string | Yes | Unique session identifier |
| agent_results | object | Yes | Results from all agents |
| agent_results.{agent} | object | Yes | Individual agent result |
| agent_results.{agent}.score | number | Yes | Agent score (0-1) |
| agent_results.{agent}.confidence | number | Yes | Agent confidence (0-1) |
| agent_results.{agent}.status | string | Yes | Agent status: "clear", "suspicious", "inconclusive" |
| intelligence_data | array | No | Verified intelligence data |

**Status Codes:**
- `200 OK` - Trust score calculated successfully
- `400 Bad Request` - Invalid request parameters
- `404 Not Found` - Candidate or session not found
- `500 Internal Server Error` - Calculation failed

---

### Generate Verdict

**Endpoint:** `POST /verdict`

**Description:** Generate a final hiring verdict based on trust score and recommendations.

**Request:**
```http
POST /verdict HTTP/1.1
Host: localhost:8082
Content-Type: application/json

{
  "candidate_id": "uuid",
  "session_id": "uuid",
  "trust_score": 0.84,
  "position_requirements": {
    "min_trust_score": 0.75,
    "required_skills": ["python", "machine learning"],
    "experience_years": 3
  },
  "interviewer_notes": "Strong technical skills, good communication"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "candidate_id": "uuid",
    "session_id": "uuid",
    "verdict": {
      "decision": "hire",
      "confidence": 0.88,
      "reasoning": "Candidate meets all requirements with high trust score",
      "evidence": [
        {
          "type": "trust_score",
          "value": 0.84,
          "threshold": 0.75,
          "passed": true
        },
        {
          "type": "skills",
          "matched": ["python", "machine learning"],
          "missing": [],
          "passed": true
        }
      ]
    },
    "recommendations": {
      "next_steps": [
        "Schedule technical deep-dive",
        "Prepare offer letter",
        "Conduct reference check"
      ],
      "risk_mitigation": [
        "Verify employment history",
        "Assess cultural fit in team interview"
      ]
    },
    "timestamp": "2024-01-01T00:00:00Z"
  },
  "message": "Verdict generated successfully",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

**Verdict Decisions:**

| Decision | Description | Trust Score Range |
|----------|-------------|-------------------|
| hire | Strong candidate, proceed with hiring | 0.85 - 1.0 |
| consider | Good candidate, needs more review | 0.75 - 0.84 |
| reject | Does not meet requirements | 0.0 - 0.74 |

**Status Codes:**
- `200 OK` - Verdict generated successfully
- `400 Bad Request` - Invalid request parameters
- `404 Not Found` - Candidate or session not found
- `500 Internal Server Error` - Verdict generation failed

---

## Signaling Service (Port 8083)

### Health Check

**Endpoint:** `GET /health`

**Description:** Check the health status of the Signaling service.

**Request:**
```http
GET /health HTTP/1.1
Host: localhost:8083
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T00:00:00Z",
  "service": "signaling",
  "websocket": "active"
}
```

**Status Codes:**
- `200 OK` - Service is healthy
- `503 Service Unavailable` - Service is unhealthy

---

### WebSocket Signaling

**Endpoint:** `WS /ws`

**Description:** WebSocket endpoint for WebRTC peer-to-peer signaling.

**Connection:**
```javascript
const ws = new WebSocket('ws://localhost:8083/ws');
```

**Message Format:**

#### Offer Message (Client → Server)

```json
{
  "type": "offer",
  "session_id": "uuid",
  "peer_id": "uuid",
  "sdp": "base64_encoded_sdp"
}
```

#### Answer Message (Client → Server)

```json
{
  "type": "answer",
  "session_id": "uuid",
  "peer_id": "uuid",
  "sdp": "base64_encoded_sdp"
}
```

#### ICE Candidate Message (Client → Server)

```json
{
  "type": "ice-candidate",
  "session_id": "uuid",
  "peer_id": "uuid",
  "candidate": "ice_candidate_string",
  "sdpMid": "0",
  "sdpMLineIndex": 0
}
```

#### Join Session Message (Client → Server)

```json
{
  "type": "join",
  "session_id": "uuid",
  "peer_id": "uuid",
  "role": "candidate"
}
```

#### Leave Session Message (Client → Server)

```json
{
  "type": "leave",
  "session_id": "uuid",
  "peer_id": "uuid"
}
```

**Server Messages:**

#### Peer Joined (Server → Client)

```json
{
  "type": "peer-joined",
  "peer_id": "uuid",
  "role": "interviewer"
}
```

#### Peer Left (Server → Client)

```json
{
  "type": "peer-left",
  "peer_id": "uuid"
}
```

#### Signaling Message (Server → Client)

```json
{
  "type": "signal",
  "from_peer_id": "uuid",
  "signal": {
    "type": "offer",
    "sdp": "base64_encoded_sdp"
  }
}
```

#### Error Message (Server → Client)

```json
{
  "type": "error",
  "message": "Session not found",
  "code": "SESSION_NOT_FOUND"
}
```

**WebSocket Events:**

| Event | Description |
|-------|-------------|
| open | Connection established |
| message | Message received from server |
| error | WebSocket error occurred |
| close | Connection closed |

**Error Codes:**

| Code | Description |
|------|-------------|
| SESSION_NOT_FOUND | Session does not exist |
| INVALID_MESSAGE | Malformed message |
| PEER_NOT_FOUND | Peer not in session |
| SESSION_FULL | Session has reached maximum peers |

---

## Frontend Services

### Candidate UI (Port 3002)

**Endpoint:** `GET /`

**Description:** Main candidate interview interface.

**Request:**
```http
GET / HTTP/1.1
Host: localhost:3002
```

**Response:** HTML page with React application

---

### HR Dashboard (Port 3003)

**Endpoint:** `GET /`

**Description:** HR manager dashboard for managing interviews and viewing results.

**Request:**
```http
GET / HTTP/1.1
Host: localhost:3003
```

**Response:** HTML page with React application

---

## Error Codes

| Code | Description | HTTP Status |
|------|-------------|-------------|
| AUTH_001 | Invalid or missing authentication token | 401 |
| AUTH_002 | Token expired | 401 |
| AUTH_003 | Insufficient permissions | 403 |
| VAL_001 | Validation error | 400 |
| VAL_002 | Invalid request format | 400 |
| VAL_003 | Missing required field | 400 |
| DB_001 | Database connection error | 500 |
| DB_002 | Record not found | 404 |
| DB_003 | Duplicate record | 409 |
| GRAPH_001 | Neo4j connection error | 500 |
| GRAPH_002 | Graph query error | 500 |
| REDIS_001 | Redis connection error | 500 |
| SRV_001 | Internal server error | 500 |
| SRV_002 | Service unavailable | 503 |
| WS_001 | WebSocket connection failed | 1011 |
| WS_002 | Invalid WebSocket message | 1002 |

---

## Rate Limiting

Current implementation does not enforce rate limiting. Production deployment will include:

- **Standard**: 100 requests per minute per IP
- **Burst**: 200 requests per minute per IP
- **Headers**: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`

---

## Pagination

List endpoints support pagination:

**Query Parameters:**
- `limit`: Number of items per page (default: 50, max: 100)
- `offset`: Number of items to skip (default: 0)

**Example:**
```http
GET /candidates?limit=20&offset=40
```

**Response includes:**
- `total`: Total number of items
- `limit`: Current page limit
- `offset`: Current offset

---

## Filtering & Sorting

List endpoints support filtering and sorting:

**Query Parameters:**
- `filter`: Filter criteria
- `sort_by`: Field to sort by
- `sort_order`: Sort order: `asc` or `desc`

**Example:**
```http
GET /candidates?status=active&sort_by=created_at&sort_order=desc
```

---

## SDK Examples

### Python SDK

```python
import requests

# Initialize client
base_url = "http://localhost:8081"
headers = {"Content-Type": "application/json"}

# Analyze candidate
response = requests.post(
    f"{base_url}/analyze",
    headers=headers,
    json={
        "candidate_id": "uuid",
        "session_id": "uuid",
        "analysis_type": "full",
        "data": {
            "video_url": "https://example.com/video.mp4",
            "audio_url": "https://example.com/audio.wav"
        }
    }
)

result = response.json()
print(f"Trust Score: {result['data']['overall_score']}")
```

### JavaScript SDK

```javascript
// Analyze candidate
const response = await fetch('http://localhost:8081/analyze', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    candidate_id: 'uuid',
    session_id: 'uuid',
    analysis_type: 'full',
    data: {
      video_url: 'https://example.com/video.mp4',
      audio_url: 'https://example.com/audio.wav'
    }
  })
});

const result = await response.json();
console.log('Trust Score:', result.data.overall_score);
```

### WebSocket Connection (JavaScript)

```javascript
// Connect to signaling server
const ws = new WebSocket('ws://localhost:8083/ws');

ws.onopen = () => {
  console.log('Connected to signaling server');
  
  // Join session
  ws.send(JSON.stringify({
    type: 'join',
    session_id: 'uuid',
    peer_id: 'uuid',
    role: 'candidate'
  }));
};

ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  
  switch (message.type) {
    case 'peer-joined':
      console.log('Peer joined:', message.peer_id);
      break;
    case 'signal':
      handleWebRTCSignal(message.signal);
      break;
    case 'error':
      console.error('Error:', message.message);
      break;
  }
};

ws.onerror = (error) => {
  console.error('WebSocket error:', error);
};

ws.onclose = () => {
  console.log('Disconnected from signaling server');
};

// Send WebRTC offer
function sendOffer(sdp) {
  ws.send(JSON.stringify({
    type: 'offer',
    session_id: 'uuid',
    peer_id: 'uuid',
    sdp: btoa(JSON.stringify(sdp))
  }));
}
```

---

## Testing

### Health Check Test

```bash
# Test Agents service
curl http://localhost:8081/health

# Test Orchestrator service
curl http://localhost:8082/health

# Test Signaling service
curl http://localhost:8083/health
```

### Analysis Test

```bash
curl -X POST http://localhost:8081/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "candidate_id": "test-uuid",
    "session_id": "test-session",
    "analysis_type": "full",
    "data": {
      "video_url": "https://example.com/video.mp4"
    }
  }'
```

### Trust Score Test

```bash
curl -X POST http://localhost:8082/trust-score \
  -H "Content-Type: application/json" \
  -d '{
    "candidate_id": "test-uuid",
    "session_id": "test-session",
    "agent_results": {
      "chronos": {"score": 0.85, "confidence": 0.92, "status": "clear"},
      "echo": {"score": 0.78, "confidence": 0.88, "status": "suspicious"},
      "iris": {"score": 0.90, "confidence": 0.95, "status": "clear"},
      "lipsync": {"score": 0.82, "confidence": 0.89, "status": "clear"}
    }
  }'
```

---

## Support

For API support and questions:
- Documentation: GitHub Repository
- Issues: GitHub Issues
- Email: support@aegislens.ai

---

**Version:** 1.0.0  
**Last Updated:** 2024-01-01  
**API Status:** Production Ready
