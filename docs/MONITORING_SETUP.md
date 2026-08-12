# AEGIS LENS - Monitoring Setup

## Table of Contents

1. [Overview](#overview)
2. [Health Checks](#health-checks)
3. [Logging](#logging)
4. [Metrics](#metrics)
5. [Alerts](#alerts)
6. [Dashboards](#dashboards)
7. [Performance Monitoring](#performance-monitoring)
8. [Security Monitoring](#security-monitoring)

---

## Overview

This document describes the comprehensive monitoring setup for AEGIS LENS production deployment. Monitoring is essential for ensuring system reliability, performance, and security.

### Monitoring Stack

- **Prometheus**: Metrics collection and storage
- **Grafana**: Visualization and dashboards
- **AlertManager**: Alert routing and notification
- **Loki**: Log aggregation (alternative to ELK)
- **Grafana Tempo**: Distributed tracing (optional)
- **Node Exporter**: System-level metrics

### Monitoring Goals

- **Availability**: Ensure 99.9% uptime
- **Performance**: Maintain sub-second response times
- **Reliability**: Detect and resolve issues quickly
- **Security**: Monitor for suspicious activity
- **Capacity**: Plan for growth

---

## Health Checks

### Service Health Endpoints

All services expose health check endpoints:

| Service | Endpoint | Description |
|---------|----------|-------------|
| Agents | GET /health | Service health, database connectivity |
| Orchestrator | GET /health | Service health, all dependencies |
| Signaling | GET /health | Service health, WebSocket status |
| Candidate UI | GET /health | Frontend health |
| HR Dashboard | GET /health | Frontend health |

### Health Check Implementation

#### Agents Service

```python
from fastapi import FastAPI
from fastapi.responses import JSONResponse
import psycopg2
import redis

app = FastAPI()

@app.get("/health")
async def health_check():
    health_status = {
        "status": "healthy",
        "service": "agents",
        "timestamp": datetime.utcnow().isoformat(),
        "dependencies": {}
    }
    
    # Check PostgreSQL
    try:
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST"),
            database=os.getenv("POSTGRES_DB"),
            user=os.getenv("POSTGRES_USER"),
            password=os.getenv("POSTGRES_PASSWORD")
        )
        conn.close()
        health_status["dependencies"]["postgres"] = "connected"
    except Exception as e:
        health_status["status"] = "unhealthy"
        health_status["dependencies"]["postgres"] = f"error: {str(e)}"
    
    # Check Redis
    try:
        r = redis.Redis(
            host=os.getenv("REDIS_HOST"),
            port=int(os.getenv("REDIS_PORT", 6379)),
            password=os.getenv("REDIS_PASSWORD")
        )
        r.ping()
        health_status["dependencies"]["redis"] = "connected"
    except Exception as e:
        health_status["status"] = "unhealthy"
        health_status["dependencies"]["redis"] = f"error: {str(e)}"
    
    status_code = 200 if health_status["status"] == "healthy" else 503
    return JSONResponse(content=health_status, status_code=status_code)
```

#### Orchestrator Service

```python
@app.get("/health")
async def health_check():
    health_status = {
        "status": "healthy",
        "service": "orchestrator",
        "timestamp": datetime.utcnow().isoformat(),
        "dependencies": {}
    }
    
    dependencies = {
        "postgres": check_postgres(),
        "timescale": check_timescale(),
        "neo4j": check_neo4j(),
        "redis": check_redis(),
        "agents": check_agents()
    }
    
    health_status["dependencies"] = dependencies
    
    if any(dep != "connected" for dep in dependencies.values()):
        health_status["status"] = "degraded"
    
    status_code = 200 if health_status["status"] == "healthy" else 503
    return JSONResponse(content=health_status, status_code=status_code)
```

### Kubernetes Health Checks

#### Liveness Probe

```yaml
livenessProbe:
  httpGet:
    path: /health
    port: 8081
  initialDelaySeconds: 30
  periodSeconds: 10
  timeoutSeconds: 5
  failureThreshold: 3
```

#### Readiness Probe

```yaml
readinessProbe:
  httpGet:
    path: /health
    port: 8081
  initialDelaySeconds: 5
  periodSeconds: 5
  timeoutSeconds: 3
  failureThreshold: 3
```

### Health Check Monitoring

#### Prometheus Blackbox Exporter

```yaml
# blackbox.yml
modules:
  http_2xx:
    prober: http
    timeout: 5s
    http:
      valid_http_versions: ["HTTP/1.1", "HTTP/2"]
      valid_status_codes: [200]
      method: GET
```

```yaml
# Prometheus configuration
scrape_configs:
  - job_name: 'blackbox'
    metrics_path: /probe
    params:
      module: [http_2xx]
    static_configs:
      - targets:
        - http://agents-service:8081/health
        - http://orchestrator-service:8082/health
        - http://signaling-service:8083/health
    relabel_configs:
      - source_labels: [__address__]
        target_label: __param_target
      - source_labels: [__param_target]
        target_label: instance
      - target_label: __address__
        replacement: blackbox-exporter:9115
```

---

## Logging

### Structured Logging

All services use structured JSON logging:

```python
import logging
import json
from pythonjsonlogger import jsonlogger

# Configure JSON logging
logger = logging.getLogger("aegis")
handler = logging.StreamHandler()
formatter = jsonlogger.JsonFormatter(
    '%(asctime)s %(name)s %(levelname)s %(message)s'
)
handler.setFormatter(formatter)
logger.addHandler(handler)
logger.setLevel(logging.INFO)

# Usage
logger.info("Interview created", extra={
    "session_id": session_id,
    "candidate_id": candidate_id,
    "position": position
})
```

### Log Levels

| Level | Usage |
|-------|-------|
| DEBUG | Detailed diagnostic information |
| INFO | General informational messages |
| WARNING | Warning messages for potential issues |
| ERROR | Error events that might affect operation |
| CRITICAL | Critical events that require immediate attention |

### Log Aggregation with Loki

#### Install Loki

```bash
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
helm install loki grafana/loki-stack -n logging
```

#### Configure Promtail

```yaml
# promtail-config.yaml
server:
  http_listen_port: 9080

clients:
  - url: http://loki:3100/loki/api/v1/push

scrape_configs:
  - job_name: kubernetes-pods
    kubernetes_sd_configs:
      - role: pod
    relabel_configs:
      - source_labels: [__meta_kubernetes_pod_label_app]
        target_label: app
      - source_labels: [__meta_kubernetes_pod_name]
        target_label: pod
      - source_labels: [__meta_kubernetes_namespace]
        target_label: namespace
```

### Log Retention Policy

```yaml
# Loki configuration
limits_config:
  retention_period: 30d
  retention_size: 50GB
```

### Log Querying

#### Loki Query Language (LogQL)

```
# Query all logs from agents service
{app="agents"}

# Query errors from orchestrator
{app="orchestrator"} |= "ERROR"

# Query by time range
{app="agents"} | line_format "{{.message}}" > 5m

# Query with filters
{app="orchestrator"} |= "ERROR" |~ "database"
```

### ELK Stack Alternative

#### Install ELK

```bash
helm repo add elastic https://helm.elastic.co
helm repo update
helm install elasticsearch elastic/elasticsearch -n logging
helm install kibana elastic/kibana -n logging
helm install filebeat elastic/filebeat -n logging
```

#### Filebeat Configuration

```yaml
filebeat.inputs:
  - type: container
    paths:
      - /var/log/containers/*.log
    processors:
      - add_kubernetes_metadata:
          host: ${NODE_NAME}
          matchers:
            - logs_path:
                logs_path: "/var/log/containers/"
```

---

## Metrics

### Prometheus Metrics

#### Application Metrics

```python
from prometheus_client import Counter, Histogram, Gauge, start_http_server

# Define metrics
interviews_created = Counter(
    'interviews_created_total',
    'Total number of interviews created'
)

interview_duration = Histogram(
    'interview_duration_seconds',
    'Interview duration in seconds',
    buckets=[60, 300, 600, 1800, 3600]
)

active_sessions = Gauge(
    'active_sessions',
    'Number of active interview sessions'
)

trust_score = Histogram(
    'trust_score',
    'Trust score distribution',
    buckets=[0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
)

# Use metrics
interviews_created.inc()
interview_duration.observe(duration)
active_sessions.set(count)
trust_score.observe(score)

# Start metrics server
start_http_server(9090)
```

#### System Metrics with Node Exporter

```bash
helm install node-exporter prometheus-community/prometheus-node-exporter -n monitoring
```

### Prometheus Configuration

```yaml
# prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  # Application metrics
  - job_name: 'agents'
    kubernetes_sd_configs:
      - role: pod
        namespaces:
          names:
            - aegis-lens-prod
    relabel_configs:
      - source_labels: [__meta_kubernetes_pod_label_app]
        regex: agents
        action: keep
      - source_labels: [__meta_kubernetes_pod_ip]
        target_label: __address__
        replacement: $1:9090

  - job_name: 'orchestrator'
    kubernetes_sd_configs:
      - role: pod
        namespaces:
          names:
            - aegis-lens-prod
    relabel_configs:
      - source_labels: [__meta_kubernetes_pod_label_app]
        regex: orchestrator
        action: keep
      - source_labels: [__meta_kubernetes_pod_ip]
        target_label: __address__
        replacement: $1:9090

  # System metrics
  - job_name: 'node-exporter'
    kubernetes_sd_configs:
      - role: pod
        namespaces:
          names:
            - monitoring
    relabel_configs:
      - source_labels: [__meta_kubernetes_pod_label_app]
        regex: node-exporter
        action: keep

  # Kubernetes metrics
  - job_name: 'kubernetes-nodes'
    kubernetes_sd_configs:
      - role: node
  - job_name: 'kubernetes-pods'
    kubernetes_sd_configs:
      - role: pod
```

### Key Metrics to Monitor

#### Application Metrics

| Metric | Type | Description |
|--------|------|-------------|
| interviews_created_total | Counter | Total interviews created |
| interviews_completed_total | Counter | Total interviews completed |
| interview_duration_seconds | Histogram | Interview duration distribution |
| active_sessions | Gauge | Current active sessions |
| trust_score | Histogram | Trust score distribution |
| agent_analysis_duration | Histogram | Agent analysis time |
| api_request_duration | Histogram | API request latency |
| api_request_errors_total | Counter | API error count |

#### System Metrics

| Metric | Type | Description |
|--------|------|-------------|
| node_cpu_seconds_total | Counter | CPU usage |
| node_memory_MemAvailable_bytes | Gauge | Available memory |
| node_filesystem_avail_bytes | Gauge | Available disk space |
| node_network_receive_bytes_total | Counter | Network received |
| node_network_transmit_bytes_total | Counter | Network transmitted |

#### Database Metrics

| Metric | Type | Description |
|--------|------|-------------|
| pg_stat_database_numbackends | Gauge | Active connections |
| pg_stat_database_xact_commit | Counter | Committed transactions |
| pg_stat_database_xact_rollback | Counter | Rolled back transactions |
| pg_stat_activity_count | Gauge | Active queries |

---

## Alerts

### AlertManager Configuration

```yaml
# alertmanager.yml
global:
  resolve_timeout: 5m

route:
  group_by: ['alertname', 'cluster', 'service']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 12h
  receiver: 'default'

  routes:
    - match:
        severity: critical
      receiver: 'pagerduty'
    - match:
        severity: warning
      receiver: 'slack'

receivers:
  - name: 'default'
    email_configs:
      - to: 'alerts@aegislens.ai'
        from: 'alertmanager@aegislens.ai'
        smarthost: 'smtp.example.com:587'
        auth_username: 'alerts@aegislens.ai'
        auth_password: 'password'

  - name: 'pagerduty'
    pagerduty_configs:
      - service_key: 'PAGERDUTY_SERVICE_KEY'

  - name: 'slack'
    slack_configs:
      - api_url: 'SLACK_WEBHOOK_URL'
        channel: '#alerts'
```

### Alert Rules

```yaml
# alert-rules.yml
groups:
  - name: application_alerts
    interval: 30s
    rules:
      # Service down
      - alert: ServiceDown
        expr: up{job=~"agents|orchestrator|signaling"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Service {{ $labels.job }} is down"
          description: "Service {{ $labels.job }} has been down for more than 1 minute"

      # High error rate
      - alert: HighErrorRate
        expr: rate(api_request_errors_total[5m]) > 0.1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High error rate on {{ $labels.job }}"
          description: "Error rate is {{ $value }} errors/sec"

      # High latency
      - alert: HighLatency
        expr: histogram_quantile(0.95, rate(api_request_duration_seconds_bucket[5m])) > 2
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High latency on {{ $labels.job }}"
          description: "95th percentile latency is {{ $value }}s"

      # Database connection issues
      - alert: DatabaseConnectionFailure
        expr: pg_stat_database_numbackends == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Database connection failure"
          description: "No active database connections"

  - name: system_alerts
    interval: 30s
    rules:
      # High CPU usage
      - alert: HighCPUUsage
        expr: 100 - (avg by(instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100) > 80
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High CPU usage on {{ $labels.instance }}"
          description: "CPU usage is {{ $value }}%"

      # High memory usage
      - alert: HighMemoryUsage
        expr: (1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100 > 80
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High memory usage on {{ $labels.instance }}"
          description: "Memory usage is {{ $value }}%"

      # Disk space low
      - alert: DiskSpaceLow
        expr: (node_filesystem_avail_bytes / node_filesystem_size_bytes) * 100 < 20
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Low disk space on {{ $labels.instance }}"
          description: "Disk space is {{ $value }}% available"

  - name: business_alerts
    interval: 30s
    rules:
      # No interviews in 24 hours
      - alert: NoInterviews
        expr: increase(interviews_created_total[24h]) == 0
        for: 1h
        labels:
          severity: warning
        annotations:
          summary: "No interviews created in 24 hours"
          description: "System may not be functioning correctly"

      # Low trust scores
      - alert: LowTrustScores
        expr: histogram_quantile(0.5, rate(trust_score_bucket[1h])) < 0.6
        for: 1h
        labels:
          severity: info
        annotations:
          summary: "Low trust scores detected"
          description: "Median trust score is {{ $value }}"
```

### Alert Severity Levels

| Severity | Response Time | Notification |
|----------|---------------|--------------|
| Critical | 15 minutes | PagerDuty, SMS, Email |
| Warning | 1 hour | Slack, Email |
| Info | Daily | Email digest |

---

## Dashboards

### Grafana Installation

```bash
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
helm install grafana grafana/grafana -n monitoring \
  --set persistence.enabled=true \
  --set persistence.size=10Gi \
  --set adminPassword=admin
```

### Dashboard Configurations

#### Overview Dashboard

```json
{
  "dashboard": {
    "title": "AEGIS LENS Overview",
    "panels": [
      {
        "title": "Active Sessions",
        "targets": [
          {
            "expr": "active_sessions"
          }
        ],
        "type": "stat"
      },
      {
        "title": "Interviews Created (24h)",
        "targets": [
          {
            "expr": "increase(interviews_created_total[24h])"
          }
        ],
        "type": "stat"
      },
      {
        "title": "Trust Score Distribution",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(trust_score_bucket[5m]))"
          }
        ],
        "type": "graph"
      },
      {
        "title": "API Request Rate",
        "targets": [
          {
            "expr": "rate(api_request_duration_seconds_count[5m])"
          }
        ],
        "type": "graph"
      }
    ]
  }
}
```

#### Service Health Dashboard

```json
{
  "dashboard": {
    "title": "Service Health",
    "panels": [
      {
        "title": "Service Status",
        "targets": [
          {
            "expr": "up{job=~\"agents|orchestrator|signaling\"}"
          }
        ],
        "type": "stat"
      },
      {
        "title": "Request Latency",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(api_request_duration_seconds_bucket[5m]))"
          }
        ],
        "type": "graph"
      },
      {
        "title": "Error Rate",
        "targets": [
          {
            "expr": "rate(api_request_errors_total[5m])"
          }
        ],
        "type": "graph"
      }
    ]
  }
}
```

#### Database Dashboard

```json
{
  "dashboard": {
    "title": "Database Performance",
    "panels": [
      {
        "title": "Active Connections",
        "targets": [
          {
            "expr": "pg_stat_database_numbackends"
          }
        ],
        "type": "graph"
      },
      {
        "title": "Transaction Rate",
        "targets": [
          {
            "expr": "rate(pg_stat_database_xact_commit[5m])"
          }
        ],
        "type": "graph"
      },
      {
        "title": "Query Duration",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(pg_stat_statement_duration_seconds_bucket[5m]))"
          }
        ],
        "type": "graph"
      }
    ]
  }
}
```

### Import Dashboards

```bash
# Import via Grafana UI
# Navigate to Dashboards → Import
# Upload dashboard JSON files

# Or import via API
curl -X POST http://grafana.example.com/api/dashboards/db \
  -H "Content-Type: application/json" \
  -d @dashboard.json
```

---

## Performance Monitoring

### Application Performance Monitoring (APM)

#### Distributed Tracing with Grafana Tempo

```bash
helm install tempo grafana/tempo -n monitoring
```

#### Instrumentation

```python
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

# Configure tracing
provider = TracerProvider()
processor = BatchSpanProcessor(OTLPSpanExporter(endpoint="http://tempo:4317"))
provider.add_span_processor(processor)
trace.set_tracer_provider(provider)

# Instrument FastAPI
FastAPIInstrumentor.instrument_app(app)
```

### Performance Metrics

#### Key Performance Indicators (KPIs)

| KPI | Target | Measurement |
|-----|--------|-------------|
| API Response Time (p95) | < 500ms | API latency histogram |
| API Response Time (p99) | < 1s | API latency histogram |
| Interview Analysis Time | < 30s | Agent analysis duration |
| WebSocket Connection Time | < 2s | Signaling metrics |
| Database Query Time (p95) | < 100ms | Database query duration |
| Error Rate | < 0.1% | API error counter |

### Load Testing

#### k6 Script

```javascript
import http from 'k6/http';
import { check, sleep } from 'k6';

export let options = {
  stages: [
    { duration: '2m', target: 10 },
    { duration: '5m', target: 50 },
    { duration: '2m', target: 0 },
  ],
  thresholds: {
    http_reqs: ['rate>10'],
    http_req_duration: ['p(95)<500'],
  },
};

export default function () {
  let res = http.get('https://api.aegislens.example.com/health');
  check(res, {
    'status was 200': (r) => r.status == 200,
  });
  sleep(1);
}
```

#### Run Load Test

```bash
k6 run k6/load-test.js
```

---

## Security Monitoring

### Security Metrics

| Metric | Description |
|--------|-------------|
| Failed authentication attempts | Number of failed logins |
| Rate limit violations | Number of rate limit hits |
| Suspicious activity | Anomalous behavior patterns |
| API abuse | Excessive API usage |
| Data access patterns | Unusual data access |

### Security Alerts

```yaml
# security-alerts.yml
groups:
  - name: security_alerts
    rules:
      # Brute force attack
      - alert: BruteForceAttack
        expr: rate(failed_auth_attempts_total[5m]) > 10
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Possible brute force attack"
          description: "{{ $value }} failed auth attempts per second"

      # Rate limit abuse
      - alert: RateLimitAbuse
        expr: rate(rate_limit_violations_total[5m]) > 5
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Rate limit abuse detected"
          description: "{{ $value }} violations per second"

      # Unusual data access
      - alert: UnusualDataAccess
        expr: rate(data_access_total[1h]) > 1000
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Unusual data access pattern"
          description: "{{ $value }} data accesses per hour"
```

### Audit Logging

```python
# Audit log for sensitive operations
logger.info("User action", extra={
    "action": "delete_candidate",
    "user_id": user_id,
    "candidate_id": candidate_id,
    "timestamp": datetime.utcnow().isoformat(),
    "ip_address": request.client.host,
    "user_agent": request.headers.get("user-agent")
})
```

---

## Monitoring Best Practices

### Alert Management

- **Avoid alert fatigue**: Set appropriate thresholds
- **Use severity levels**: Critical, warning, info
- **Group related alerts**: Reduce notification noise
- **Set appropriate intervals**: Balance responsiveness and noise
- **Document alert procedures**: Clear runbooks for each alert

### Metric Design

- **Use meaningful names**: Clear metric names
- **Include labels**: Contextual information
- **Choose appropriate types**: Counter, Gauge, Histogram
- **Document metrics**: Purpose and usage
- **Review regularly**: Remove unused metrics

### Dashboard Design

- **Focus on key metrics**: Don't overwhelm
- **Use consistent layouts**: Easy to read
- **Include context**: Time ranges, filters
- **Color coding**: Visual indicators
- **Mobile friendly**: Responsive design

---

## Support

For monitoring support:
- **Email**: ops@aegislens.ai
- **Slack**: #monitoring
- **Documentation**: [Grafana Docs](https://grafana.com/docs/), [Prometheus Docs](https://prometheus.io/docs/)

---

**Version:** 1.0.0  
**Last Updated:** 2024-01-01  
**Document Status:** Complete
