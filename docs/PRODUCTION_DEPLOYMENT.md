# AEGIS LENS - Production Deployment

## Table of Contents

1. [Deployment Checklist](#deployment-checklist)
2. [Pre-Deployment Preparation](#pre-deployment-preparation)
3. [Deployment Process](#deployment-process)
4. [Post-Deployment Verification](#post-deployment-verification)
5. [Rollback Procedure](#rollback-procedure)
6. [Monitoring and Maintenance](#monitoring-and-maintenance)

---

## Deployment Checklist

### Pre-Deployment

- [ ] All tests passing (unit, integration, E2E)
- [ ] All CI/CD workflows passing
- [ ] Code review completed
- [ ] Security audit completed
- [ ] Performance testing completed
- [ ] Documentation updated
- [ ] Release notes prepared
- [ ] Backup strategy verified
- [ ] Monitoring configured
- [ ] Alert rules set up
- [ ] SSL/TLS certificates obtained
- [ ] Environment variables configured
- [ ] Database migrations prepared
- [ ] Rollback plan documented

### Infrastructure

- [ ] Production servers provisioned
- [ ] Database instances created
- [ ] Storage volumes provisioned
- [ ] Network configuration complete
- [ ] Firewall rules configured
- [ ] DNS records configured
- [ ] Load balancer configured
- [ ] CDN configured (if applicable)

### Application

- [ ] Docker images built and pushed
- [ ] Kubernetes manifests prepared
- [ ] ConfigMaps created
- [ ] Secrets created
- [ ] Service accounts created
- [ ] RBAC policies configured
- [ ] Ingress configured
- [ ] HPA configured

### Databases

- [ ] PostgreSQL instance running
- [ ] TimescaleDB instance running
- [ ] Neo4j instance running
- [ ] Redis instance running
- [ ] Database migrations applied
- [ ] Initial data seeded
- [ ] Backup jobs scheduled
- [ ] Replication configured (if applicable)

### Security

- [ ] SSL/TLS certificates installed
- [ ] Encryption at rest enabled
- [ ] Encryption in transit enabled
- [ ] Authentication configured
- [ ] Authorization configured
- [ ] API rate limiting configured
- [ ] WAF rules configured (if applicable)
- [ ] Security headers configured

---

## Pre-Deployment Preparation

### Environment Setup

#### 1. Create Production Namespace

```bash
kubectl create namespace aegis-lens-prod
kubectl config set-context --current --namespace=aegis-lens-prod
```

#### 2. Create Secrets

```bash
# Database secrets
kubectl create secret generic postgres-secret \
  --from-literal=password=<secure_password> \
  -n aegis-lens-prod

kubectl create secret generic timescale-secret \
  --from-literal=password=<secure_password> \
  -n aegis-lens-prod

kubectl create secret generic neo4j-secret \
  --from-literal=password=<secure_password> \
  -n aegis-lens-prod

kubectl create secret generic redis-secret \
  --from-literal=password=<secure_password> \
  -n aegis-lens-prod

# Application secrets
kubectl create secret generic app-secret \
  --from-literal=jwt-secret=<secure_jwt_secret> \
  --from-literal=encryption-key=<secure_encryption_key> \
  -n aegis-lens-prod

# SSL certificates
kubectl create secret tls aegis-tls \
  --cert=path/to/certificate.crt \
  --key=path/to/private.key \
  -n aegis-lens-prod
```

#### 3. Create ConfigMap

```bash
kubectl create configmap aegis-config \
  --from-literal=APP_ENV=production \
  --from-literal=APP_DEBUG=false \
  --from-literal=POSTGRES_HOST=postgres-service \
  --from-literal=POSTGRES_PORT=5432 \
  --from-literal=POSTGRES_DB=aegis \
  --from-literal=POSTGRES_USER=aegis \
  --from-literal=TIMESCALE_HOST=timescale-service \
  --from-literal=TIMESCALE_PORT=5432 \
  --from-literal=TIMESCALE_DB=aegis_metrics \
  --from-literal=TIMESCALE_USER=aegis \
  --from-literal=NEO4J_HOST=neo4j-service \
  --from-literal=NEO4J_PORT=7687 \
  --from-literal=NEO4J_USER=neo4j \
  --from-literal=REDIS_HOST=redis-service \
  --from-literal=REDIS_PORT=6379 \
  -n aegis-lens-prod
```

### Database Preparation

#### 1. Initialize Databases

```bash
# Connect to PostgreSQL
kubectl exec -it postgres-0 -n aegis-lens-prod -- psql -U aegis -d aegis

# Run migrations
\i /path/to/migrations/postgres.sql
```

```bash
# Connect to TimescaleDB
kubectl exec -it timescale-0 -n aegis-lens-prod -- psql -U aegis -d aegis_metrics

# Run migrations
\i /path/to/migrations/timescale.sql
```

```bash
# Connect to Neo4j
kubectl exec -it neo4j-0 -n aegis-lens-prod -- cypher-shell -u neo4j -p <password>

# Run migrations
CALL apoc.cypher.runFile('/path/to/migrations/neo4j.cyp');
```

#### 2. Seed Initial Data

```bash
# Seed reference data
kubectl exec -it postgres-0 -n aegis-lens-prod -- psql -U aegis -d aegis -f /path/to/seeds/postgres.sql
```

### Image Building and Pushing

```bash
# Build and push Agents image
docker build -t aegislens/agents:latest ./packages/agents
docker build -t aegislens/agents:v1.0.0 ./packages/agents
docker push aegislens/agents:latest
docker push aegislens/agents:v1.0.0

# Build and push Orchestrator image
docker build -t aegislens/orchestrator:latest ./packages/orchestrator
docker build -t aegislens/orchestrator:v1.0.0 ./packages/orchestrator
docker push aegislens/orchestrator:latest
docker push aegislens/orchestrator:v1.0.0

# Build and push Signaling image
docker build -t aegislens/signaling:latest ./packages/signaling
docker build -t aegislens/signaling:v1.0.0 ./packages/signaling
docker push aegislens/signaling:latest
docker push aegislens/signaling:v1.0.0

# Build and push Candidate UI image
docker build -t aegislens/candidate-ui:latest ./packages/candidate-ui
docker build -t aegislens/candidate-ui:v1.0.0 ./packages/candidate-ui
docker push aegislens/candidate-ui:latest
docker push aegislens/candidate-ui:v1.0.0

# Build and push HR Dashboard image
docker build -t aegislens/hr-dashboard:latest ./packages/hr-dashboard
docker build -t aegislens/hr-dashboard:v1.0.0 ./packages/hr-dashboard
docker push aegislens/hr-dashboard:latest
docker push aegislens/hr-dashboard:v1.0.0
```

---

## Deployment Process

### Option 1: Kubernetes Deployment

#### Deploy Databases

```bash
# Apply database deployments
kubectl apply -f kubernetes/postgres-deployment.yaml
kubectl apply -f kubernetes/timescale-deployment.yaml
kubectl apply -f kubernetes/neo4j-deployment.yaml
kubectl apply -f kubernetes/redis-deployment.yaml

# Wait for databases to be ready
kubectl wait --for=condition=ready pod -l app=postgres -n aegis-lens-prod --timeout=300s
kubectl wait --for=condition=ready pod -l app=timescale -n aegis-lens-prod --timeout=300s
kubectl wait --for=condition=ready pod -l app=neo4j -n aegis-lens-prod --timeout=300s
kubectl wait --for=condition=ready pod -l app=redis -n aegis-lens-prod --timeout=300s
```

#### Deploy Application Services

```bash
# Apply application deployments
kubectl apply -f kubernetes/agents-deployment.yaml
kubectl apply -f kubernetes/orchestrator-deployment.yaml
kubectl apply -f kubernetes/signaling-deployment.yaml

# Wait for services to be ready
kubectl wait --for=condition=ready pod -l app=agents -n aegis-lens-prod --timeout=300s
kubectl wait --for=condition=ready pod -l app=orchestrator -n aegis-lens-prod --timeout=300s
kubectl wait --for=condition=ready pod -l app=signaling -n aegis-lens-prod --timeout=300s
```

#### Deploy Frontend Applications

```bash
# Apply frontend deployments
kubectl apply -f kubernetes/candidate-ui-deployment.yaml
kubectl apply -f kubernetes/hr-dashboard-deployment.yaml

# Wait for frontends to be ready
kubectl wait --for=condition=ready pod -l app=candidate-ui -n aegis-lens-prod --timeout=300s
kubectl wait --for=condition=ready pod -l app=hr-dashboard -n aegis-lens-prod --timeout=300s
```

#### Configure Ingress

```bash
# Apply ingress configuration
kubectl apply -f kubernetes/ingress.yaml

# Verify ingress
kubectl get ingress -n aegis-lens-prod
```

#### Configure Auto-scaling

```bash
# Apply HPA configurations
kubectl apply -f kubernetes/agents-hpa.yaml
kubectl apply -f kubernetes/orchestrator-hpa.yaml

# Verify HPA
kubectl get hpa -n aegis-lens-prod
```

### Option 2: Docker Compose Deployment

#### Start Databases

```bash
# Load production environment
export $(cat .env.production | xargs)

# Start databases
docker-compose -f docker-compose.prod.yml up -d postgres timescaledb neo4j redis

# Wait for databases to be healthy
docker-compose -f docker-compose.prod.yml ps
```

#### Start Application Services

```bash
# Start application services
docker-compose -f docker-compose.prod.yml up -d agents orchestrator signaling

# Wait for services to be healthy
docker-compose -f docker-compose.prod.yml ps
```

#### Start Frontend Applications

```bash
# Start frontend applications
docker-compose -f docker-compose.prod.yml up -d candidate-ui hr-dashboard

# Verify all services
docker-compose -f docker-compose.prod.yml ps
```

#### Start Nginx (Reverse Proxy)

```bash
# Start nginx
docker-compose -f docker-compose.prod.yml up -d nginx

# Verify
docker-compose -f docker-compose.prod.yml ps
```

---

## Post-Deployment Verification

### Health Checks

#### Check Service Health

```bash
# Kubernetes
kubectl get pods -n aegis-lens-prod
kubectl get services -n aegis-lens-prod

# Docker Compose
docker-compose -f docker-compose.prod.yml ps
```

#### Check Health Endpoints

```bash
# Agents health
curl https://api.aegislens.example.com/agents/health

# Orchestrator health
curl https://api.aegislens.example.com/orchestrator/health

# Signaling health
curl https://signaling.aegislens.example.com/health
```

#### Check Database Connectivity

```bash
# PostgreSQL
kubectl exec -it postgres-0 -n aegis-lens-prod -- pg_isready -U aegis

# TimescaleDB
kubectl exec -it timescale-0 -n aegis-lens-prod -- pg_isready -U aegis

# Neo4j
kubectl exec -it neo4j-0 -n aegis-lens-prod -- cypher-shell -u neo4j -p <password> "RETURN 1"

# Redis
kubectl exec -it redis-0 -n aegis-lens-prod -- redis-cli ping
```

### Functional Testing

#### Test Interview Flow

1. **Create Interview via API**
```bash
curl -X POST https://api.aegislens.example.com/orchestrator/interviews \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{
    "candidate_name": "Test Candidate",
    "candidate_email": "test@example.com",
    "position": "Software Engineer",
    "interview_type": "technical"
  }'
```

2. **Test Candidate UI Access**
```bash
curl -I https://candidate.aegislens.example.com
```

3. **Test HR Dashboard Access**
```bash
curl -I https://dashboard.aegislens.example.com
```

4. **Test WebSocket Connection**
```javascript
const ws = new WebSocket('wss://signaling.aegislens.example.com/ws');
ws.onopen = () => console.log('Connected');
ws.onerror = (error) => console.error('Error:', error);
```

### Performance Verification

#### Load Testing

```bash
# Install k6
# https://k6.io/docs/getting-started/installation/

# Run load test
k6 run k6/load-test.js
```

#### Monitor Resources

```bash
# Kubernetes
kubectl top pods -n aegis-lens-prod
kubectl top nodes

# Docker Compose
docker stats
```

### Security Verification

#### SSL/TLS Check

```bash
# Check SSL certificate
openssl s_client -connect api.aegislens.example.com:443 -servername api.aegislens.example.com

# Check SSL rating
# https://www.ssllabs.com/ssltest/
```

#### Security Headers Check

```bash
curl -I https://api.aegislens.example.com/health
```

Verify headers:
- Strict-Transport-Security
- X-Content-Type-Options
- X-Frame-Options
- X-XSS-Protection
- Content-Security-Policy

---

## Rollback Procedure

### Kubernetes Rollback

#### Rollback to Previous Version

```bash
# Check deployment history
kubectl rollout history deployment/agents -n aegis-lens-prod
kubectl rollout history deployment/orchestrator -n aegis-lens-prod

# Rollback to previous revision
kubectl rollout undo deployment/agents -n aegis-lens-prod
kubectl rollout undo deployment/orchestrator -n aegis-lens-prod

# Rollback to specific revision
kubectl rollout undo deployment/agents -n aegis-lens-prod --to-revision=2
kubectl rollout undo deployment/orchestrator -n aegis-lens-prod --to-revision=2

# Verify rollback
kubectl rollout status deployment/agents -n aegis-lens-prod
kubectl rollout status deployment/orchestrator -n aegis-lens-prod
```

#### Emergency Rollback

```bash
# Scale down to zero
kubectl scale deployment/agents --replicas=0 -n aegis-lens-prod
kubectl scale deployment/orchestrator --replicas=0 -n aegis-lens-prod

# Apply previous version
kubectl apply -f kubernetes/agents-deployment-v1.0.0.yaml
kubectl apply -f kubernetes/orchestrator-deployment-v1.0.0.yaml

# Scale up
kubectl scale deployment/agents --replicas=3 -n aegis-lens-prod
kubectl scale deployment/orchestrator --replicas=3 -n aegis-lens-prod
```

### Docker Compose Rollback

```bash
# Stop current deployment
docker-compose -f docker-compose.prod.yml down

# Pull previous images
docker pull aegislens/agents:v1.0.0
docker pull aegislens/orchestrator:v1.0.0

# Update docker-compose.prod.yml to use previous tags
# Then start
docker-compose -f docker-compose.prod.yml up -d
```

### Database Rollback

```bash
# PostgreSQL rollback
kubectl exec -it postgres-0 -n aegis-lens-prod -- psql -U aegis -d aegis -f /backups/rollback.sql

# TimescaleDB rollback
kubectl exec -it timescale-0 -n aegis-lens-prod -- psql -U aegis -d aegis_metrics -f /backups/rollback.sql

# Neo4j rollback
kubectl exec -it neo4j-0 -n aegis-lens-prod -- cypher-shell -u neo4j -p <password> -f /backups/rollback.cyp
```

---

## Monitoring and Maintenance

### Monitoring Setup

#### Prometheus Metrics

```bash
# Install Prometheus
helm install prometheus prometheus-community/prometheus -n monitoring

# Install ServiceMonitors
kubectl apply -f kubernetes/servicemonitors.yaml
```

#### Grafana Dashboards

```bash
# Install Grafana
helm install grafana grafana/grafana -n monitoring

# Import dashboards
kubectl apply -f kubernetes/grafana-dashboards.yaml
```

#### Alerting

```bash
# Install AlertManager
helm install alertmanager prometheus-community/alertmanager -n monitoring

# Configure alert rules
kubectl apply -f kubernetes/alert-rules.yaml
```

### Log Aggregation

#### ELK Stack

```bash
# Install ELK
helm install elasticsearch elastic/elasticsearch -n logging
helm install kibana elastic/kibana -n logging
helm install filebeat elastic/filebeat -n logging
```

#### Loki Stack

```bash
# Install Loki
helm install loki grafana/loki-stack -n logging
```

### Backup Strategy

#### Automated Backups

```bash
# Create backup CronJob
kubectl apply -f kubernetes/backup-cronjob.yaml
```

#### Manual Backup

```bash
# PostgreSQL backup
kubectl exec postgres-0 -n aegis-lens-prod -- pg_dump -U aegis aegis > backup-$(date +%Y%m%d).sql

# TimescaleDB backup
kubectl exec timescale-0 -n aegis-lens-prod -- pg_dump -U aegis aegis_metrics > timescale-backup-$(date +%Y%m%d).sql

# Neo4j backup
kubectl exec neo4j-0 -n aegis-lens-prod -- neo4j-admin dump --database=neo4j --to=/backup/neo4j-backup-$(date +%Y%m%d).dump
```

### Maintenance Tasks

#### Weekly Tasks

- [ ] Review logs for errors
- [ ] Check disk space usage
- [ ] Verify backup integrity
- [ ] Review performance metrics
- [ ] Check for security updates

#### Monthly Tasks

- [ ] Review and update dependencies
- [ ] Test disaster recovery procedures
- [ ] Review and optimize database performance
- [ ] Audit user access
- [ ] Review and update documentation

#### Quarterly Tasks

- [ ] Security audit
- [ ] Performance review
- [ ] Capacity planning
- [ ] Cost optimization review
- [ ] Architecture review

---

## Troubleshooting

### Common Issues

#### Service Not Starting

```bash
# Check pod logs
kubectl logs <pod-name> -n aegis-lens-prod

# Check events
kubectl describe pod <pod-name> -n aegis-lens-prod

# Check resource limits
kubectl describe deployment <deployment-name> -n aegis-lens-prod
```

#### Database Connection Issues

```bash
# Test connectivity
kubectl exec -it <pod-name> -n aegis-lens-prod -- nc -zv postgres-service 5432

# Check database logs
kubectl logs postgres-0 -n aegis-lens-prod
```

#### High Memory Usage

```bash
# Check resource usage
kubectl top pods -n aegis-lens-prod

# Increase limits
kubectl set resources deployment agents --limits=memory=2Gi -n aegis-lens-prod
```

---

## Support

For production deployment support:
- **Email**: support@aegislens.ai
- **Documentation**: [GitHub Repository](https://github.com/Lucieran-Raven/aegis-lens)
- **Issues**: [GitHub Issues](https://github.com/Lucieran-Raven/aegis-lens/issues)

---

**Version:** 1.0.0  
**Last Updated:** 2024-01-01  
**Document Status:** Complete
