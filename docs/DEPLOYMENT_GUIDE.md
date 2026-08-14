# AEGIS LENS - Deployment Guide

## Table of Contents

1. [Local Development Setup](#local-development-setup)
2. [Production Deployment](#production-deployment)
3. [Kubernetes Deployment](#kubernetes-deployment)
4. [Environment Variables](#environment-variables)
5. [SSL/TLS Configuration](#ssltls-configuration)
6. [Monitoring Setup](#monitoring-setup)
7. [Backup Strategy](#backup-strategy)
8. [Troubleshooting](#troubleshooting)

---

## Local Development Setup

### Prerequisites

Before setting up the development environment, ensure you have the following installed:

| Tool | Version | Purpose |
|------|---------|---------|
| Docker | 20.10+ | Containerization |
| Docker Compose | 2.0+ | Multi-container orchestration |
| Node.js | 18+ | Frontend development |
| npm | 9+ | Package management |
| Python | 3.11+ | Backend services |
| Rust | 1.70+ | WASM compilation |
| Git | 2.30+ | Version control |

### Installation

#### Docker and Docker Compose

**Windows:**
```bash
# Download Docker Desktop from https://www.docker.com/products/docker-desktop
# Install with WSL 2 backend
```

**macOS:**
```bash
# Download Docker Desktop from https://www.docker.com/products/docker-desktop
# Install with default settings
```

**Linux:**
```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
```

#### Node.js and npm

**Using nvm (recommended):**
```bash
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.0/install.sh | bash
nvm install 18
nvm use 18
```

#### Python 3.11

**Windows:**
```bash
# Download from https://www.python.org/downloads/
# Install with "Add to PATH" option
```

**macOS:**
```bash
brew install python@3.11
```

**Linux:**
```bash
sudo apt update
sudo apt install python3.11 python3.11-venv
```

#### Rust

```bash
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
source $HOME/.cargo/env
```

### Clone Repository

```bash
git clone https://github.com/Lucieran-Raven/aegis-lens.git
cd aegis-lens
```

### Install Dependencies

#### Backend Dependencies

```bash
# Install Python dependencies
pip install -r requirements.txt

# Install development dependencies
pip install -r requirements-dev.txt
```

#### Frontend Dependencies

```bash
# Install root dependencies
npm install

# Install package-specific dependencies
cd packages/candidate-ui
npm install

cd ../hr-dashboard
npm install

cd ../signaling
npm install
```

#### Rust Dependencies

```bash
# Build WASM packages
cd packages/chronos
cargo build --target wasm32-unknown-unknown --release

cd ../echo
cargo build --target wasm32-unknown-unknown --release

cd ../iris
cargo build --target wasm32-unknown-unknown --release

cd ../lipsync
cargo build --target wasm32-unknown-unknown --release
```

### Running with Docker Compose

#### Quick Start

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Check service status
docker-compose ps
```

#### Service URLs

| Service | URL | Port |
|---------|-----|------|
| Agents | http://localhost:8081 | 8081 |
| Orchestrator | http://localhost:8082 | 8082 |
| Signaling | http://localhost:8083 | 8083 |
| Candidate UI | http://localhost:3002 | 3002 |
| HR Dashboard | http://localhost:3003 | 3003 |
| PostgreSQL | localhost:5432 | 5432 |
| TimescaleDB | localhost:5433 | 5433 |
| Neo4j | localhost:7474, 7687 | 7474, 7687 |
| Redis | localhost:6379 | 6379 |

#### Service Topology and Port Configuration

The following service topology is used consistently across development and production environments:

| Service | Internal Port | External Port | Service Name in Docker | WebSocket/API Path |
|---------|---------------|---------------|------------------------|-------------------|
| Agents | 8081 | 8081 | agents | N/A (internal) |
| Orchestrator | 8082 | 8082 | orchestrator | `/api/orchestrator/` (via nginx) |
| Signaling | 8083 | 8083 | signaling | `/ws/signaling/` (via nginx) |
| Candidate UI | 80 | 443/80 | candidate-ui | candidates.aegislens.example.com |
| HR Dashboard | 80 | 443/80 | hr-dashboard | hr.aegislens.example.com |

**Environment Variables:**
- `VITE_API_URL`: API endpoint for frontend services (orchestrator)
- `VITE_SIGNALING_URL`: WebSocket signaling endpoint
- These must be set in `.env.development` for local development and `.env.production` for production builds

**Production URL Structure:**
- HR Dashboard: `https://hr.aegislens.example.com`
- Candidate UI: `https://candidates.aegislens.example.com`
- API: `https://api.aegislens.example.com/api/orchestrator/` or `/api/agents/`
- Signaling: `wss://signaling.aegislens.example.com/signaling/`

#### Stopping Services

```bash
# Stop all services
docker-compose down

# Stop and remove volumes
docker-compose down -v

# Stop and remove everything
docker-compose down -v --remove-orphans
```

### Running Without Docker

#### Start Databases

```bash
# Start PostgreSQL
docker run -d --name aegis-postgres \
  -e POSTGRES_DB=aegis \
  -e POSTGRES_USER=aegis \
  -e POSTGRES_PASSWORD=aegis_dev_password \
  -p 5432:5432 \
  postgres:15

# Start TimescaleDB
docker run -d --name aegis-timescale \
  -e POSTGRES_DB=aegis_metrics \
  -e POSTGRES_USER=aegis \
  -e POSTGRES_PASSWORD=aegis_dev_password \
  -p 5433:5432 \
  timescale/timescaledb:latest-pg15

# Start Neo4j
docker run -d --name aegis-neo4j \
  -e NEO4J_AUTH=neo4j/aegis_dev_password \
  -p 7474:7474 \
  -p 7687:7687 \
  neo4j:5

# Start Redis
docker run -d --name aegis-redis \
  -p 6379:6379 \
  redis:7-alpine
```

#### Start Backend Services

```bash
# Start Agents Service
cd packages/agents
python -m uvicorn src.api:app --host 0.0.0.0 --port 8081 --reload

# Start Orchestrator Service
cd packages/orchestrator
python -m uvicorn src.orchestrator.api:app --host 0.0.0.0 --port 8082 --reload
```

#### Start Signaling Server

```bash
cd packages/signaling
npm run dev
```

#### Start Frontend Applications

```bash
# Start Candidate UI
cd packages/candidate-ui
npm run dev

# Start HR Dashboard
cd packages/hr-dashboard
npm run dev
```

---

## Production Deployment

### Deployment Checklist

Before deploying to production, ensure:

- [ ] All tests passing
- [ ] All CI/CD workflows passing
- [ ] Environment variables configured
- [ ] SSL/TLS certificates obtained
- [ ] Database backups configured
- [ ] Monitoring set up
- [ ] Log aggregation configured
- [ ] Security review completed
- [ ] Performance testing completed

### Production Environment Variables

Create a `.env.production` file:

```bash
# Application
APP_ENV=production
APP_DEBUG=false
APP_URL=https://aegislens.example.com

# Database
POSTGRES_HOST=postgres-production.example.com
POSTGRES_PORT=5432
POSTGRES_DB=aegis
POSTGRES_USER=aegis
POSTGRES_PASSWORD=<secure_password>

# TimescaleDB
TIMESCALE_HOST=timescale-production.example.com
TIMESCALE_PORT=5432
TIMESCALE_DB=aegis_metrics
TIMESCALE_USER=aegis
TIMESCALE_PASSWORD=<secure_password>

# Neo4j
NEO4J_HOST=neo4j-production.example.com
NEO4J_PORT=7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=<secure_password>

# Redis
REDIS_HOST=redis-production.example.com
REDIS_PORT=6379
REDIS_PASSWORD=<secure_password>

# JWT Secret
JWT_SECRET=<secure_jwt_secret>
JWT_EXPIRATION=86400

# CORS
CORS_ORIGINS=https://aegislens.example.com,https://dashboard.aegislens.example.com

# Monitoring
SENTRY_DSN=<sentry_dsn>
PROMETHEUS_ENABLED=true
```

### Docker Compose Production

Create `docker-compose.prod.yml`:

```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15
    container_name: aegis-postgres-prod
    environment:
      POSTGRES_DB: ${POSTGRES_DB}
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres-data:/var/lib/postgresql/data
    networks:
      - aegis-network
    restart: unless-stopped

  timescaledb:
    image: timescale/timescaledb:latest-pg15
    container_name: aegis-timescale-prod
    environment:
      POSTGRES_DB: ${TIMESCALE_DB}
      POSTGRES_USER: ${TIMESCALE_USER}
      POSTGRES_PASSWORD: ${TIMESCALE_PASSWORD}
    volumes:
      - timescale-data:/var/lib/postgresql/data
    networks:
      - aegis-network
    restart: unless-stopped

  neo4j:
    image: neo4j:5
    container_name: aegis-neo4j-prod
    environment:
      NEO4J_AUTH: neo4j/${NEO4J_PASSWORD}
      NEO4J_dbms_memory_heap_initial__size: 2g
      NEO4J_dbms_memory_heap_max__size: 2g
    volumes:
      - neo4j-data:/data
    networks:
      - aegis-network
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    container_name: aegis-redis-prod
    command: redis-server --requirepass ${REDIS_PASSWORD}
    volumes:
      - redis-data:/data
    networks:
      - aegis-network
    restart: unless-stopped

  agents:
    build:
      context: ./packages/agents
      dockerfile: docker/Dockerfile
    container_name: aegis-agents-prod
    environment:
      - AGENT_PORT=8081
      - REDIS_URL=redis://:${REDIS_PASSWORD}@redis:6379
      - POSTGRES_URL=postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
      - APP_ENV=production
    networks:
      - aegis-network
    depends_on:
      - postgres
      - redis
    restart: unless-stopped

  orchestrator:
    build:
      context: ./packages/orchestrator
      dockerfile: docker/Dockerfile
    container_name: aegis-orchestrator-prod
    environment:
      - ORCHESTRATOR_PORT=8082
      - REDIS_URL=redis://:${REDIS_PASSWORD}@redis:6379
      - POSTGRES_URL=postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
      - AGENTS_URL=http://agents:8081
      - TIMESCALE_URL=postgresql://${TIMESCALE_USER}:${TIMESCALE_PASSWORD}@timescaledb:5432/${TIMESCALE_DB}
      - NEO4J_URL=bolt://neo4j:7687
      - NEO4J_USER=neo4j
      - NEO4J_PASSWORD=${NEO4J_PASSWORD}
      - APP_ENV=production
    networks:
      - aegis-network
    depends_on:
      - postgres
      - redis
      - neo4j
      - timescaledb
      - agents
    restart: unless-stopped

  signaling:
    build:
      context: ./packages/signaling
      dockerfile: Dockerfile
    container_name: aegis-signaling-prod
    environment:
      - PORT=8083
      - REDIS_URL=redis://:${REDIS_PASSWORD}@redis:6379
    networks:
      - aegis-network
    depends_on:
      - redis
    restart: unless-stopped

  candidate-ui:
    build:
      context: ./packages/candidate-ui
      dockerfile: Dockerfile
    container_name: aegis-candidate-ui-prod
    environment:
      - VITE_API_URL=https://api.aegislens.example.com
      - VITE_SIGNALING_URL=https://signaling.aegislens.example.com
    networks:
      - aegis-network
    depends_on:
      - signaling
    restart: unless-stopped

  hr-dashboard:
    build:
      context: ./packages/hr-dashboard
      dockerfile: Dockerfile
    container_name: aegis-hr-dashboard-prod
    environment:
      - VITE_API_URL=https://api.aegislens.example.com
      - VITE_SIGNALING_URL=https://signaling.aegislens.example.com
    networks:
      - aegis-network
    depends_on:
      - orchestrator
      - signaling
    restart: unless-stopped

networks:
  aegis-network:
    driver: bridge

volumes:
  postgres-data:
  timescale-data:
  neo4j-data:
  redis-data:
```

#### Deploy with Docker Compose

```bash
# Load production environment variables
export $(cat .env.production | xargs)

# Deploy
docker-compose -f docker-compose.prod.yml up -d

# Check status
docker-compose -f docker-compose.prod.yml ps

# View logs
docker-compose -f docker-compose.prod.yml logs -f
```

### Nginx Reverse Proxy Configuration

Production deployment uses nginx as a reverse proxy on ports 80/443 to route traffic to backend services. This provides SSL termination, security headers, and centralized routing.

#### Service Routing Table

| External Access | Nginx Location | Backend Service | Internal Hostname | Internal Port | Purpose |
|-----------------|----------------|-----------------|------------------|---------------|---------|
| https://hr.aegislens.example.com/ | `/` | HR Dashboard | `hr-dashboard` | 80 | HR dashboard interface |
| https://hr.aegislens.example.com/api/orchestrator/ | `/api/orchestrator/` | Orchestrator | `orchestrator` | 8082 | HR API access to orchestrator |
| https://hr.aegislens.example.com/api/agents/ | `/api/agents/` | Agents | `agents` | 8081 | HR API access to agents |
| https://hr.aegislens.example.com/health | `/health` | Orchestrator | `orchestrator` | 8082 | Health check endpoint |
| https://candidates.aegislens.example.com/ | `/` | Candidate UI | `candidate-ui` | 80 | Candidate interview interface |
| https://candidates.aegislens.example.com/ws/signaling/ | `/ws/signaling/` | Signaling | `signaling` | 8083 | WebSocket signaling for WebRTC |
| https://candidates.aegislens.example.com/ws | `/ws` | Orchestrator | `orchestrator` | 8082 | WebSocket for HR dashboard updates |
| https://candidates.aegislens.example.com/health | `/health` | Orchestrator | `orchestrator` | 8082 | Health check endpoint |

#### Routing Configuration

**HR Dashboard Server (`hr.aegislens.example.com`):**
- Port 80 → redirects to 443 (HTTPS)
- Port 443 → serves HR dashboard on `/`
- API routes to orchestrator and agents services
- WebSocket support for orchestrator updates

**Candidate UI Server (`candidates.aegislens.example.com`):**
- Port 80 → redirects to 443 (HTTPS)
- Port 443 → serves candidate UI on `/`
- WebSocket proxy to signaling server for WebRTC
- WebSocket proxy to orchestrator for HR dashboard

#### Verification

Test nginx routing with curl using appropriate Host headers:

```bash
# Test orchestrator health through nginx
curl -k -H "Host: hr.aegislens.example.com" https://localhost/api/orchestrator/health

# Test agents health through nginx
curl -k -H "Host: hr.aegislens.example.com" https://localhost/api/agents/health

# Test WebSocket signaling through nginx
curl -k -H "Host: candidates.aegislens.example.com" \
  -H "Upgrade: websocket" \
  -H "Connection: Upgrade" \
  -H "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==" \
  -H "Sec-WebSocket-Version: 13" \
  https://localhost/ws/signaling/
```

---

## Kubernetes Deployment

### Prerequisites

- Kubernetes cluster (v1.25+)
- kubectl configured
- Helm 3.x installed

### Namespace Setup

```bash
# Create namespace
kubectl create namespace aegis-lens

# Set default namespace
kubectl config set-context --current --namespace=aegis-lens
```

### Secrets Management

Create secrets for sensitive data:

```bash
# Database secrets
kubectl create secret generic postgres-secret \
  --from-literal=password=<postgres_password>

kubectl create secret generic timescale-secret \
  --from-literal=password=<timescale_password>

kubectl create secret generic neo4j-secret \
  --from-literal=password=<neo4j_password>

kubectl create secret generic redis-secret \
  --from-literal=password=<redis_password>

# Application secrets
kubectl create secret generic app-secret \
  --from-literal=jwt-secret=<jwt_secret>
```

### ConfigMap

Create `configmap.yaml`:

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: aegis-config
  namespace: aegis-lens
data:
  APP_ENV: "production"
  APP_DEBUG: "false"
  POSTGRES_HOST: "postgres-service"
  POSTGRES_PORT: "5432"
  POSTGRES_DB: "aegis"
  POSTGRES_USER: "aegis"
  TIMESCALE_HOST: "timescale-service"
  TIMESCALE_PORT: "5432"
  TIMESCALE_DB: "aegis_metrics"
  TIMESCALE_USER: "aegis"
  NEO4J_HOST: "neo4j-service"
  NEO4J_PORT: "7687"
  NEO4J_USER: "neo4j"
  REDIS_HOST: "redis-service"
  REDIS_PORT: "6379"
```

Apply the configmap:

```bash
kubectl apply -f configmap.yaml
```

### Deploy Database Services

#### PostgreSQL Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: postgres
  namespace: aegis-lens
spec:
  replicas: 1
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
      - name: postgres
        image: postgres:15
        env:
        - name: POSTGRES_DB
          valueFrom:
            configMapKeyRef:
              name: aegis-config
              key: POSTGRES_DB
        - name: POSTGRES_USER
          valueFrom:
            configMapKeyRef:
              name: aegis-config
              key: POSTGRES_USER
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: postgres-secret
              key: password
        ports:
        - containerPort: 5432
        volumeMounts:
        - name: postgres-storage
          mountPath: /var/lib/postgresql/data
      volumes:
      - name: postgres-storage
        persistentVolumeClaim:
          claimName: postgres-pvc
---
apiVersion: v1
kind: Service
metadata:
  name: postgres-service
  namespace: aegis-lens
spec:
  selector:
    app: postgres
  ports:
  - port: 5432
    targetPort: 5432
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: postgres-pvc
  namespace: aegis-lens
spec:
  accessModes:
  - ReadWriteOnce
  resources:
    requests:
      storage: 10Gi
```

#### Neo4j Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: neo4j
  namespace: aegis-lens
spec:
  replicas: 1
  selector:
    matchLabels:
      app: neo4j
  template:
    metadata:
      labels:
        app: neo4j
    spec:
      containers:
      - name: neo4j
        image: neo4j:5
        env:
        - name: NEO4J_AUTH
          value: "neo4j/$(NEO4J_PASSWORD)"
        - name: NEO4J_dbms_memory_heap_initial__size
          value: "2g"
        - name: NEO4J_dbms_memory_heap_max__size
          value: "2g"
        envFrom:
        - secretRef:
            name: neo4j-secret
        ports:
        - containerPort: 7474
        - containerPort: 7687
        volumeMounts:
        - name: neo4j-storage
          mountPath: /data
      volumes:
      - name: neo4j-storage
        persistentVolumeClaim:
          claimName: neo4j-pvc
---
apiVersion: v1
kind: Service
metadata:
  name: neo4j-service
  namespace: aegis-lens
spec:
  selector:
    app: neo4j
  ports:
  - name: http
    port: 7474
    targetPort: 7474
  - name: bolt
    port: 7687
    targetPort: 7687
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: neo4j-pvc
  namespace: aegis-lens
spec:
  accessModes:
  - ReadWriteOnce
  resources:
    requests:
      storage: 20Gi
```

### Deploy Application Services

#### Agents Service

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: agents
  namespace: aegis-lens
spec:
  replicas: 3
  selector:
    matchLabels:
      app: agents
  template:
    metadata:
      labels:
        app: agents
    spec:
      containers:
      - name: agents
        image: aegislens/agents:latest
        envFrom:
        - configMapRef:
            name: aegis-config
        - secretRef:
            name: postgres-secret
        - secretRef:
            name: redis-secret
        ports:
        - containerPort: 8081
        livenessProbe:
          httpGet:
            path: /health
            port: 8081
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8081
          initialDelaySeconds: 5
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: agents-service
  namespace: aegis-lens
spec:
  selector:
    app: agents
  ports:
  - port: 8081
    targetPort: 8081
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: agents-hpa
  namespace: aegis-lens
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: agents
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

#### Orchestrator Service

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: orchestrator
  namespace: aegis-lens
spec:
  replicas: 3
  selector:
    matchLabels:
      app: orchestrator
  template:
    metadata:
      labels:
        app: orchestrator
    spec:
      containers:
      - name: orchestrator
        image: aegislens/orchestrator:latest
        envFrom:
        - configMapRef:
            name: aegis-config
        - secretRef:
            name: postgres-secret
        - secretRef:
            name: timescale-secret
        - secretRef:
            name: neo4j-secret
        - secretRef:
            name: redis-secret
        ports:
        - containerPort: 8082
        livenessProbe:
          httpGet:
            path: /health
            port: 8082
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8082
          initialDelaySeconds: 5
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: orchestrator-service
  namespace: aegis-lens
spec:
  selector:
    app: orchestrator
  ports:
  - port: 8082
    targetPort: 8082
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: orchestrator-hpa
  namespace: aegis-lens
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: orchestrator
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

### Ingress Configuration

Create `ingress.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: aegis-ingress
  namespace: aegis-lens
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
spec:
  tls:
  - hosts:
    - api.aegislens.example.com
    - dashboard.aegislens.example.com
    - candidate.aegislens.example.com
    - signaling.aegislens.example.com
    secretName: aegis-tls
  rules:
  - host: api.aegislens.example.com
    http:
      paths:
      - path: /agents
        pathType: Prefix
        backend:
          service:
            name: agents-service
            port:
              number: 8081
      - path: /orchestrator
        pathType: Prefix
        backend:
          service:
            name: orchestrator-service
            port:
              number: 8082
  - host: dashboard.aegislens.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: hr-dashboard-service
            port:
              number: 3000
  - host: candidate.aegislens.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: candidate-ui-service
            port:
              number: 3000
  - host: signaling.aegislens.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: signaling-service
            port:
              number: 8083
```

### Deploy to Kubernetes

```bash
# Apply all configurations
kubectl apply -f kubernetes/

# Verify deployment
kubectl get pods -n aegis-lens
kubectl get services -n aegis-lens
kubectl get ingress -n aegis-lens

# View logs
kubectl logs -f deployment/agents -n aegis-lens
kubectl logs -f deployment/orchestrator -n aegis-lens
```

---

## Environment Variables

### Required Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| APP_ENV | Application environment | development | Yes |
| APP_DEBUG | Debug mode | true | Yes |
| POSTGRES_HOST | PostgreSQL host | localhost | Yes |
| POSTGRES_PORT | PostgreSQL port | 5432 | Yes |
| POSTGRES_DB | PostgreSQL database | aegis | Yes |
| POSTGRES_USER | PostgreSQL user | aegis | Yes |
| POSTGRES_PASSWORD | PostgreSQL password | - | Yes |
| TIMESCALE_HOST | TimescaleDB host | localhost | Yes |
| TIMESCALE_PORT | TimescaleDB port | 5432 | Yes |
| TIMESCALE_DB | TimescaleDB database | aegis_metrics | Yes |
| TIMESCALE_USER | TimescaleDB user | aegis | Yes |
| TIMESCALE_PASSWORD | TimescaleDB password | - | Yes |
| NEO4J_HOST | Neo4j host | localhost | Yes |
| NEO4J_PORT | Neo4j port | 7687 | Yes |
| NEO4J_USER | Neo4j user | neo4j | Yes |
| NEO4J_PASSWORD | Neo4j password | - | Yes |
| REDIS_HOST | Redis host | localhost | Yes |
| REDIS_PORT | Redis port | 6379 | Yes |
| REDIS_PASSWORD | Redis password | - | Yes |
| JWT_SECRET | JWT signing secret | - | Yes |
| JWT_EXPIRATION | JWT expiration time (seconds) | 86400 | No |

### Optional Variables

| Variable | Description | Default |
|----------|-------------|---------|
| CORS_ORIGINS | Allowed CORS origins | * |
| SENTRY_DSN | Sentry DSN for error tracking | - |
| PROMETHEUS_ENABLED | Enable Prometheus metrics | false |
| LOG_LEVEL | Logging level | INFO |
| MAX_UPLOAD_SIZE | Max file upload size (MB) | 10 |

---

## SSL/TLS Configuration

### Using Let's Encrypt with Cert-Manager

#### Install Cert-Manager

```bash
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml
```

#### Create Cluster Issuer

```yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-prod
spec:
  acme:
    server: https://acme-v02.api.letsencrypt.org/directory
    email: admin@example.com
    privateKeySecretRef:
      name: letsencrypt-prod
    solvers:
    - http01:
        ingress:
          class: nginx
```

Apply the issuer:

```bash
kubectl apply -f cluster-issuer.yaml
```

### Manual SSL Configuration

#### Generate Self-Signed Certificate

```bash
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout tls.key -out tls.crt \
  -subj "/CN=aegislens.example.com"
```

#### Create Kubernetes Secret

```bash
kubectl create secret tls aegis-tls \
  --cert=tls.crt \
  --key=tls.key \
  -n aegis-lens
```

### Using Commercial SSL

1. Purchase SSL certificate from provider
2. Download certificate files
3. Create Kubernetes secret:

```bash
kubectl create secret tls aegis-tls \
  --cert=your-certificate.crt \
  --key=your-private-key.key \
  -n aegis-lens
```

---

## Monitoring Setup

### Health Checks

All services include health check endpoints:

| Service | Endpoint | Description |
|---------|----------|-------------|
| Agents | GET /health | Service health and dependencies |
| Orchestrator | GET /health | Service health and dependencies |
| Signaling | GET /health | Service health and WebSocket status |

### Prometheus Metrics

#### Install Prometheus

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm install prometheus prometheus-community/prometheus -n monitoring
```

#### Configure Service Monitors

Create `servicemonitor.yaml`:

```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: agents-monitor
  namespace: aegis-lens
spec:
  selector:
    matchLabels:
      app: agents
  endpoints:
  - port: http
    path: /metrics
---
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: orchestrator-monitor
  namespace: aegis-lens
spec:
  selector:
    matchLabels:
      app: orchestrator
  endpoints:
  - port: http
    path: /metrics
```

### Grafana Dashboards

#### Install Grafana

```bash
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
helm install grafana grafana/grafana -n monitoring
```

#### Import Dashboards

1. Access Grafana: `http://grafana.example.com`
2. Navigate to Dashboards → Import
3. Import dashboard configurations from `kubernetes/grafana/`

### Log Aggregation

#### ELK Stack

```bash
helm repo add elastic https://helm.elastic.co
helm repo update
helm install elasticsearch elastic/elasticsearch -n logging
helm install kibana elastic/kibana -n logging
helm install filebeat elastic/filebeat -n logging
```

#### Loki Stack

```bash
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
helm install loki grafana/loki-stack -n logging
```

---

## Backup Strategy

### Database Backups

#### PostgreSQL Backup

```bash
# Create backup
kubectl exec -n aegis-lens postgres-0 -- pg_dump -U aegis aegis > backup.sql

# Restore backup
cat backup.sql | kubectl exec -i -n aegis-lens postgres-0 -- psql -U aegis aegis
```

#### Automated Backups with CronJob

```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: postgres-backup
  namespace: aegis-lens
spec:
  schedule: "0 2 * * *"  # Daily at 2 AM
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: backup
            image: postgres:15
            command:
            - sh
            - -c
            - |
              pg_dump -U $POSTGRES_USER -h $POSTGRES_HOST $POSTGRES_DB | gzip > /backup/backup-$(date +%Y%m%d).sql.gz
            env:
            - name: POSTGRES_HOST
              value: "postgres-service"
            - name: POSTGRES_USER
              valueFrom:
                secretKeyRef:
                  name: postgres-secret
                  key: username
            - name: POSTGRES_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: postgres-secret
                  key: password
            - name: POSTGRES_DB
              valueFrom:
                configMapKeyRef:
                  name: aegis-config
                  key: POSTGRES_DB
            volumeMounts:
            - name: backup-storage
              mountPath: /backup
          volumes:
          - name: backup-storage
            persistentVolumeClaim:
              claimName: backup-pvc
          restartPolicy: OnFailure
```

#### Neo4j Backup

```bash
# Create backup
kubectl exec -n aegis-lens neo4j-0 -- neo4j-admin dump --database=neo4j --to=/backup/neo4j-backup.dump

# Restore backup
kubectl exec -n aegis-lens neo4j-0 -- neo4j-admin load --from=/backup/neo4j-backup.dump --database=neo4j --force
```

### Volume Snapshots

For cloud providers, use volume snapshots:

```bash
# AWS EBS snapshot
aws ec2 create-snapshot --volume-id vol-1234567890abcdef0

# GCE disk snapshot
gcloud compute disks snapshot disk-1 --zone us-central1-a

# Azure disk snapshot
az snapshot create --source disk-1 --name snapshot-1
```

---

## Troubleshooting

### Common Issues

#### Service Not Starting

**Problem:** Container fails to start

**Solutions:**
1. Check logs: `kubectl logs <pod-name> -n aegis-lens`
2. Verify environment variables
3. Check resource limits
4. Verify secret/configmap existence

#### Database Connection Issues

**Problem:** Cannot connect to database

**Solutions:**
1. Verify database is running: `kubectl get pods -n aegis-lens`
2. Check database logs
3. Verify credentials in secrets
4. Test connectivity from pod

#### High Memory Usage

**Problem:** Services consuming too much memory

**Solutions:**
1. Check resource limits
2. Review memory usage: `kubectl top pods -n aegis-lens`
3. Increase resource limits if needed
4. Check for memory leaks

#### Slow Performance

**Problem:** Services responding slowly

**Solutions:**
1. Check resource utilization
2. Review database query performance
3. Check network latency
4. Scale up replicas

### Logs Location

#### Kubernetes

```bash
# View pod logs
kubectl logs <pod-name> -n aegis-lens

# View all logs for a deployment
kubectl logs -f deployment/<deployment-name> -n aegis-lens

# View previous container logs
kubectl logs <pod-name> -n aegis-lens --previous
```

#### Docker Compose

```bash
# View service logs
docker-compose logs -f <service-name>

# View all logs
docker-compose logs -f
```

### Debugging Tips

#### Enable Debug Logging

Set `LOG_LEVEL=DEBUG` in environment variables

#### Port Forwarding

```bash
# Forward local port to pod
kubectl port-forward <pod-name> 8081:8081 -n aegis-lens

# Forward service
kubectl port-forward service/agents-service 8081:8081 -n aegis-lens
```

#### Exec into Container

```bash
# Shell access
kubectl exec -it <pod-name> -n aegis-lens -- /bin/bash

# Run command
kubectl exec <pod-name> -n aegis-lens -- python -m pytest
```

#### Check Events

```bash
# View namespace events
kubectl get events -n aegis-lens --sort-by='.lastTimestamp'

# View pod events
kubectl describe pod <pod-name> -n aegis-lens
```

---

## Support

For deployment support:
- **Documentation**: [GitHub Repository](https://github.com/Lucieran-Raven/aegis-lens)
- **Issues**: [GitHub Issues](https://github.com/Lucieran-Raven/aegis-lens/issues)
- **Email**: support@aegislens.ai

---

**Version:** 1.0.0  
**Last Updated:** 2024-01-01  
**Document Status:** Complete
