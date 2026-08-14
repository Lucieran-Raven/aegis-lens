import { WebSocketServer, WebSocket } from 'ws';
import { createServer } from 'http';
import { URL } from 'url';
import crypto from 'crypto';
import { createClient } from 'redis';

interface Client {
  id: string;
  socket: WebSocket;
  roomId?: string;
  userId?: string;
  role?: string;
  joinedAt: number;
  messageCount: number;
  lastMessageTime: number;
}

interface Room {
  id: string;
  token: string;
  participants: Set<string>;
  createdAt: number;
  maxParticipants: number;
}

interface SignalingMessage {
  type: 'join-room' | 'signal' | 'leave-room' | 'heartbeat';
  roomId?: string;
  token?: string;
  data?: any;
  timestamp?: string;
}

const PORT = process.env.PORT || 8083;
const MAX_MESSAGE_SIZE = 1024 * 1024; // 1MB
const MAX_MESSAGES_PER_MINUTE = 60;
const ROOM_MAX_PARTICIPANTS = 2; // 1:1 interview
const ROOM_TTL_MS = 24 * 60 * 60 * 1000; // 24 hours
const TOKEN_EXPIRY_MS = 4 * 60 * 60 * 1000; // 4 hours

// Redis client
let redisClient: ReturnType<typeof createClient> | null = null;
const REDIS_URL = process.env.REDIS_URL || 'redis://localhost:6379';

// In-memory storage (clients and rooms remain in-memory for now)
const clients: Map<string, Client> = new Map();
const rooms: Map<string, Room> = new Map();
// roomTokens will be stored in Redis for persistence

// Logging utility
function log(level: 'info' | 'warn' | 'error', message: string, meta?: any) {
  const timestamp = new Date().toISOString();
  console.log(`[${timestamp}] [${level.toUpperCase()}] ${message}`, meta || '');
}

// Generate cryptographically secure client ID
function generateClientId(): string {
  return crypto.randomUUID();
}

// Validate JWT token (simplified - integrate with real auth in production)
function validateToken(token: string): { valid: boolean; userId?: string; role?: string } {
  try {
    // TODO: Integrate with real JWT validation from orchestrator
    // For now, accept any non-empty token
    if (!token || token.length < 10) {
      return { valid: false };
    }
    
    // Extract user info from token (simplified)
    const parts = token.split('.');
    if (parts.length !== 3) {
      return { valid: false };
    }
    
    // Decode payload (not verifying signature in this simplified version)
    const payload = JSON.parse(Buffer.from(parts[1], 'base64').toString());
    return {
      valid: true,
      userId: payload.sub,
      role: payload.role
    };
  } catch (error) {
    log('error', 'Token validation failed', { error });
    return { valid: false };
  }
}

// Validate message schema
function validateMessage(message: any): message is SignalingMessage {
  if (!message || typeof message !== 'object') {
    return false;
  }
  
  if (!message.type || typeof message.type !== 'string') {
    return false;
  }
  
  const validTypes = ['join-room', 'signal', 'leave-room', 'heartbeat'];
  if (!validTypes.includes(message.type)) {
    return false;
  }
  
  return true;
}

// Rate limiting check
function checkRateLimit(client: Client): boolean {
  const now = Date.now();
  const minuteAgo = now - 60000;
  
  if (client.lastMessageTime < minuteAgo) {
    client.messageCount = 0;
  }
  
  client.messageCount++;
  client.lastMessageTime = now;
  
  return client.messageCount <= MAX_MESSAGES_PER_MINUTE;
}

// Clean up expired rooms
async function cleanupExpiredRooms() {
  const now = Date.now();
  for (const [roomId, room] of rooms.entries()) {
    if (now - room.createdAt > ROOM_TTL_MS) {
      log('info', 'Cleaning up expired room', { roomId });
      
      // Disconnect all participants
      for (const clientId of room.participants) {
        const client = clients.get(clientId);
        if (client && client.socket.readyState === WebSocket.OPEN) {
          client.socket.send(JSON.stringify({
            type: 'error',
            message: 'Room expired'
          }));
          client.socket.close();
        }
      }
      
      rooms.delete(roomId);
    }
  }
  
  // Clean up expired tokens from Redis (optional - Redis handles TTL automatically)
  // We rely on Redis TTL for automatic cleanup, but we can still log stats
  if (redisClient) {
    try {
      const keys = await redisClient.keys('room_token:*');
      log('info', `Room tokens in Redis: ${keys.length}`);
    } catch (err) {
      log('error', 'Failed to count room tokens', err);
    }
  }
}

// HTTP server for health checks
const server = createServer((req, res) => {
  if (req.url === '/health') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ 
      status: 'healthy', 
      service: 'signaling',
      clients: clients.size,
      rooms: rooms.size
    }));
  } else {
    res.writeHead(404);
    res.end('Not found');
  }
});

const wss = new WebSocketServer({ 
  server,
  maxPayload: MAX_MESSAGE_SIZE
});

wss.on('connection', (ws: WebSocket, req) => {
  const clientId = generateClientId();
  let isAuthenticated = false;
  let authResult: { valid: boolean; userId?: string; role?: string } | null = null;
  
  log('info', 'WebSocket connection established, waiting for auth', { clientId });
  
  // Wait for first message containing auth token
  ws.on('message', (data: Buffer) => {
    // Check message size
    if (data.length > MAX_MESSAGE_SIZE) {
      log('warn', 'Message too large', { clientId, size: data.length });
      ws.send(JSON.stringify({ type: 'error', message: 'Message too large' }));
      return;
    }
    
    // Parse message with error handling
    try {
      const message = JSON.parse(data.toString());
      
      // Handle authentication message
      if (message.type === 'auth' && !isAuthenticated) {
        const token = message.token;
        
        if (!token) {
          log('warn', 'Auth rejected: no token provided', { clientId });
          ws.close(1008, 'Authentication required');
          return;
        }
        
        authResult = validateToken(token);
        if (!authResult.valid) {
          log('warn', 'Auth rejected: invalid token', { clientId });
          ws.close(1008, 'Invalid token');
          return;
        }
        
        isAuthenticated = true;
        
        const client: Client = {
          id: clientId,
          socket: ws,
          userId: authResult.userId,
          role: authResult.role,
          joinedAt: Date.now(),
          messageCount: 0,
          lastMessageTime: Date.now()
        };
        
        clients.set(clientId, client);
        log('info', 'Client authenticated', { clientId, userId: authResult.userId, role: authResult.role });
        
        ws.send(JSON.stringify({ 
          type: 'connected', 
          clientId,
          timestamp: new Date().toISOString()
        }));
        return;
      }
      
      // Reject non-auth messages before authentication
      if (!isAuthenticated) {
        log('warn', 'Message rejected: not authenticated', { clientId });
        ws.send(JSON.stringify({ type: 'error', message: 'Authentication required' }));
        return;
      }
      
      // Process authenticated messages
      handleMessage(clientId, message);
      
    } catch (error) {
      log('error', 'Failed to parse message', { clientId, error });
      ws.send(JSON.stringify({ type: 'error', message: 'Invalid message format' }));
    }
  });
  
  ws.on('close', () => {
    if (isAuthenticated) {
      const client = clients.get(clientId);
      if (client && client.roomId) {
        leaveRoom(clientId, client.roomId);
      }
      clients.delete(clientId);
      log('info', 'Client disconnected', { clientId });
    } else {
      log('info', 'Unauthenticated client disconnected', { clientId });
    }
  });
  
  ws.on('error', (error) => {
    log('error', 'WebSocket error', { clientId, error });
  });
});

async function handleMessage(clientId: string, message: SignalingMessage) {
  const client = clients.get(clientId);
  if (!client) return;
  
  switch (message.type) {
    case 'join-room':
      if (!message.roomId || !message.token) {
        log('warn', 'Join room missing required fields', { clientId });
        client.socket.send(JSON.stringify({ 
          type: 'error', 
          message: 'Room ID and token required' 
        }));
        return;
      }
      
      joinRoom(clientId, message.roomId, message.token);
      break;
      
    case 'leave-room':
      if (client.roomId) {
        leaveRoom(clientId, client.roomId);
      }
      break;
      
    case 'signal':
      if (!client.roomId) {
        log('warn', 'Signal received but client not in room', { clientId });
        return;
      }
      
      if (!message.data) {
        log('warn', 'Signal missing data', { clientId });
        return;
      }
      
      broadcastToRoom(client.roomId, {
        type: 'signal',
        clientId,
        data: message.data,
        timestamp: new Date().toISOString()
      }, clientId);
      break;
      
    case 'heartbeat':
      // Respond to heartbeat
      client.socket.send(JSON.stringify({
        type: 'heartbeat-ack',
        timestamp: new Date().toISOString()
      }));
      break;
  }
}

async function joinRoom(clientId: string, roomId: string, token: string) {
  const client = clients.get(clientId);
  if (!client) return;
  
  // Check if room exists and token is valid (use Redis lookup)
  const tokenData = await getRoomToken(token);
  if (!tokenData || tokenData.roomId !== roomId) {
    log('warn', 'Invalid room token', { clientId, roomId });
    client.socket.send(JSON.stringify({ 
      type: 'error', 
      message: 'Invalid or expired room token' 
    }));
    return;
  }
  
  // Check if token expired
  if (Date.now() > tokenData.expiresAt) {
    log('warn', 'Room token expired', { clientId, roomId });
    if (redisClient) {
      await redisClient.del(`room_token:${token}`);
    }
    client.socket.send(JSON.stringify({ 
      type: 'error', 
      message: 'Room token expired' 
    }));
    return;
  }
  
  // Get or create room
  let room = rooms.get(roomId);
  if (!room) {
    room = {
      id: roomId,
      token: token,
      participants: new Set(),
      createdAt: Date.now(),
      maxParticipants: ROOM_MAX_PARTICIPANTS
    };
    rooms.set(roomId, room);
    log('info', 'Room created', { roomId });
  }
  
  // Check room capacity
  if (room.participants.size >= room.maxParticipants) {
    log('warn', 'Room at capacity', { clientId, roomId });
    client.socket.send(JSON.stringify({ 
      type: 'error', 
      message: 'Room is full' 
    }));
    return;
  }
  
  // Leave previous room if any
  if (client.roomId && client.roomId !== roomId) {
    leaveRoom(clientId, client.roomId);
  }
  
  // Join room
  client.roomId = roomId;
  room.participants.add(clientId);
  
  log('info', 'Client joined room', { clientId, roomId, userId: client.userId });
  
  // Notify others in room
  broadcastToRoom(roomId, {
    type: 'user-joined',
    clientId,
    userId: client.userId,
    timestamp: new Date().toISOString()
  }, clientId);
  
  // Send success response
  client.socket.send(JSON.stringify({
    type: 'room-joined',
    roomId,
    participantCount: room.participants.size,
    timestamp: new Date().toISOString()
  }));
}

function leaveRoom(clientId: string, roomId: string) {
  const client = clients.get(clientId);
  const room = rooms.get(roomId);
  
  if (client && room) {
    room.participants.delete(clientId);
    client.roomId = undefined;
    
    log('info', 'Client left room', { clientId, roomId });
    
    // Notify others
    broadcastToRoom(roomId, {
      type: 'user-left',
      clientId,
      timestamp: new Date().toISOString()
    }, clientId);
    
    // Clean up empty rooms
    if (room.participants.size === 0) {
      rooms.delete(roomId);
      log('info', 'Empty room deleted', { roomId });
    }
  }
}

function broadcastToRoom(roomId: string, message: any, excludeClientId?: string) {
  const room = rooms.get(roomId);
  if (!room) return;
  
  for (const clientId of room.participants) {
    if (clientId !== excludeClientId) {
      const client = clients.get(clientId);
      if (client && client.socket.readyState === WebSocket.OPEN) {
        try {
          client.socket.send(JSON.stringify(message));
        } catch (error) {
          log('error', 'Failed to send message to client', { clientId, error });
        }
      }
    }
  }
}

// Start cleanup interval
setInterval(() => cleanupExpiredRooms().catch(err => log('error', 'Error in cleanup interval', err)), 60000); // Run every minute

// Initialize Redis and subscribe to session events
async function initializeRedis() {
  try {
    redisClient = createClient({
      url: REDIS_URL,
      password: process.env.REDIS_PASSWORD || undefined,
    });

    redisClient.on('error', (err) => {
      log('error', 'Redis Client Error', err);
    });

    await redisClient.connect();
    log('info', 'Connected to Redis');

    // Subscribe to session creation events from orchestrator
    const subscriber = redisClient.duplicate();
    await subscriber.connect();
    await subscriber.subscribe('session_created', async (message) => {
      try {
        const session = JSON.parse(message);
        log('info', 'Received session creation event', { session_id: session.session_id });
        
        // Store room token in Redis
        const expiresAt = Date.now() + TOKEN_EXPIRY_MS;
        await redisClient!.set(
          `room_token:${session.invite_token}`,
          JSON.stringify({ roomId: session.session_id, expiresAt }),
          { PX: TOKEN_EXPIRY_MS }
        );
        log('info', 'Stored room token in Redis', { 
          invite_token: session.invite_token, 
          session_id: session.session_id 
        });
      } catch (err) {
        log('error', 'Failed to process session event', err);
      }
    });
    
    log('info', 'Subscribed to session_created channel');
  } catch (err) {
    log('warn', 'Failed to connect to Redis, using in-memory fallback', err);
  }
}

// Get room token from Redis or in-memory map
async function getRoomToken(inviteToken: string): Promise<{ roomId: string; expiresAt: number } | null> {
  if (redisClient) {
    try {
      const data = await redisClient.get(`room_token:${inviteToken}`);
      if (data) {
        return JSON.parse(data);
      }
    } catch (err) {
      log('error', 'Failed to get room token from Redis', err);
    }
  }
  return null;
}

// Start server
async function startServer() {
  await initializeRedis();
  
  server.listen(PORT, () => {
    log('info', `Signaling server running on port ${PORT}`);
  });
}

startServer();

// Graceful shutdown
process.on('SIGTERM', () => {
  log('info', 'SIGTERM received, shutting down gracefully');
  
  // Close all connections
  for (const [clientId, client] of clients.entries()) {
    client.socket.close();
  }
  
  wss.close(() => {
    server.close(() => {
      log('info', 'Server shutdown complete');
      process.exit(0);
    });
  });
});
