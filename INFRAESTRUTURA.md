# 🏗️ Plano de Infraestrutura - AutomationWhatsapp

## 1. Arquitetura de Alto Nível

```
┌─────────────────┐
│   WhatsApp      │
│   Cloud API     │
│   (Meta)        │
└────────┬────────┘
         │ HTTPS POST /webhook
         │
    ┌────▼──────────────────────────────┐
    │  API Gateway / Load Balancer      │
    │  (AWS ALB / GCP LB)               │
    └────┬───────────────────────────────┘
         │
    ┌────▼──────────────────────────────────────────────┐
    │         FastAPI Application (ECS/Cloud Run)       │
    │  - 2+ instances (HA)                              │
    │  - Auto-scaling (CPU/Memory)                      │
    │  - Health checks                                  │
    └────┬────────────────────────────────────┬──────────┘
         │                                    │
    ┌────▼──────────────────┐  ┌──────────────▼──────┐
    │ Redis Cluster         │  │  PostgreSQL (RDS)   │
    │ (ElastiCache/Memstore)│  │  - Multi-AZ         │
    │ - Cache               │  │  - Automated backup │
    │ - State Machine       │  │  - Read replicas    │
    │ - Message Queue       │  └─────────────────────┘
    └────┬──────────────────┘
         │
    ┌────▼──────────────────────────────────────┐
    │  Celery Workers (ECS/Cloud Run)           │
    │  - 2+ instances                           │
    │  - Auto-scaling based on queue depth      │
    │  - Long-running tasks                     │
    └────────────────────────────────────────────┘
         │
         │ (Optional) Vector DB
    ┌────▼──────────────────────────────────────┐
    │  Vector Store (Pinecone / Weaviate)       │
    │  - RAG embeddings                         │
    │  - Semantic search                        │
    └────────────────────────────────────────────┘

┌──────────────────────────────────────────────────┐
│          Observability Stack                     │
├──────────────────────────────────────────────────┤
│ Logs:   CloudWatch / GCP Logging / Azure Monitor │
│ Metrics: Prometheus (scrape) → Grafana           │
│ Traces:  Jaeger (self-hosted ou SaaS)            │
│ Alerts:  PagerDuty / OpsGenie                    │
└──────────────────────────────────────────────────┘
```

---

## 2. Ambientes de Deployment

### 2.1 Desenvolvimento (Local)
```
├── Docker Compose
│   ├── FastAPI (port 8000)
│   ├── Redis (port 6379)
│   ├── PostgreSQL (port 5432)
│   ├── Celery Worker
│   └── Flower Dashboard (port 5555)
│
└── .env.local
    ├── ENVIRONMENT=development
    ├── LOG_LEVEL=DEBUG
    └── [outras variáveis]
```

**Commands:**
```bash
docker-compose up                    # Start all services
docker-compose logs -f               # Watch logs
docker-compose exec api bash         # Access container
```

### 2.2 Staging (Teste)
- **Plataforma:** AWS ECS / GCP Cloud Run
- **Dados:** Clones anonimizados de produção
- **Escala:** 1-2 instâncias (reduzida)
- **Monitoramento:** Completo
- **Deploy:** Manual ou CI/CD (branch `staging`)
- **Webhooks Meta:** Apontam para staging endpoint

**Variáveis:**
```
ENVIRONMENT=staging
LOG_LEVEL=INFO
WHATSAPP_VERIFY_TOKEN=STAGING_TOKEN
DATABASE_URL=postgresql://staging-db:5432/whatsapp_staging
```

### 2.3 Produção
- **Plataforma:** AWS ECS Fargate / GCP Cloud Run
- **Dados:** Reais (clientes)
- **Escala:** 3-10 instâncias (auto-scaling)
- **Monitoramento:** 24/7 com alertas
- **Deploy:** Blue-Green (zero downtime)
- **Webhooks Meta:** Apontam para prod endpoint
- **Backup:** Diário + replicação cross-region

**Variáveis:**
```
ENVIRONMENT=production
LOG_LEVEL=WARNING
WHATSAPP_VERIFY_TOKEN=PROD_TOKEN
DATABASE_URL=postgresql://prod-db:5432/whatsapp_prod
REDIS_URL=redis://prod-redis-cluster:6379
```

---

## 3. Componentes de Infraestrutura

### 3.1 Escolha de Cloud Provider (Recomendação: AWS)

#### **AWS ECS (Elastic Container Service)**
Prós:
- Integração com ElastiCache (Redis), RDS, ALB
- Auto-scaling automático
- CloudWatch logs/metrics nativos
- Suporte a secrets (AWS Secrets Manager)

Cons:
- Curva de aprendizado maior

**Arquitetura:**
```
Application Load Balancer (ALB)
  ↓
ECS Cluster (Fargate launch type)
  ├── ECS Service (FastAPI)
  │   ├── Task 1 (vCPU: 1, Memory: 2GB)
  │   ├── Task 2 (vCPU: 1, Memory: 2GB)
  │   └── Task 3 (vCPU: 1, Memory: 2GB)
  │
  └── ECS Service (Celery Workers)
      ├── Task 1 (vCPU: 2, Memory: 4GB)
      └── Task 2 (vCPU: 2, Memory: 4GB)

ElastiCache (Redis Cluster)
  ├── 3 nós (1 primary + 2 replicas)
  └── Multi-AZ enabled

RDS (PostgreSQL)
  ├── Primary (Multi-AZ)
  ├── Read Replica (standby)
  └── Automated backups (30 dias)
```

#### **GCP Cloud Run** (Mais simples, serverless)
Prós:
- Sem gerenciar VPC/subnets
- Auto-scaling automático a zero
- Pricinge por execução

Cons:
- Stateless (pode ser problemático para Celery)
- Containers limitados a 32GB memory

#### **Azure Container Instances** (Intermediário)
Prós:
- Suporte a containers completo
- Integração com Azure DevOps

Cons:
- Menos automatizado que ECS/Cloud Run

---

### 3.2 Redis (Cache + State + Queue)

#### Topologia Recomendada: Redis Cluster
```
AWS ElastiCache: redis-cluster-prod
├── Node 1 (Primary) - Shard 1
│   ├── Node 2 (Replica)
│   └── Node 3 (Replica)
│
├── Node 4 (Primary) - Shard 2
│   ├── Node 5 (Replica)
│   └── Node 6 (Replica)
│
└── Automatic Failover + Multi-AZ
```

**Configuração:**
```
Node Type: cache.r7g.large (ARM64, otimizado para custo)
Engine Version: 7.2 (ou latest stable)
Multi-AZ: Enabled
Automatic Failover: Enabled
Subnet Group: Private subnets
Security Group: Allow inbound 6379 from ECS cluster only
```

**Uso em aplicação:**
```python
import redis.asyncio as redis

# Connection pooling
redis_client = redis.from_url(
    "rediss://prod-redis.xxxxx.ng.0001.use1.cache.amazonaws.com:6379",
    ssl=True,
    ssl_cert_reqs='required',
    socket_keepalive=True,
    socket_keepalive_options={
        1: 1,  # TCP_KEEPIDLE
        2: 1,  # TCP_KEEPINTVL
        3: 3,  # TCP_KEEPCNT
    }
)
```

**Monitoramento:**
- EngineCPUUtilization > 80%
- Evictions > 0 (sinal de falta de memória)
- NetworkBytesIn/Out
- ConnectionCount

---

### 3.3 PostgreSQL (Dados Persistentes)

#### Topologia Recomendada: RDS Multi-AZ
```
RDS PostgreSQL
├── Primary (us-east-1a)
│   └── Availability Zone: 1a
│
├── Standby (us-east-1b) [Synchronous Replication]
│   └── Automatic failover in < 2min
│
└── Read Replica (us-east-1c) [Analytics/Backups]
```

**Configuração:**
```
Instance Class: db.t4g.medium (ARM64, burstable)
Storage: 100GB (GP3, 3000 IOPS)
Multi-AZ: Yes
Backup Retention: 30 days
Preferred Backup Window: 03:00-04:00 UTC
Preferred Maintenance Window: sun:04:00-05:00 UTC
Enable CloudWatch Logs: PostgreSQL general log
Parameter Group: custom (see below)
```

**Tabelas Principais:**
```sql
-- Histórico de conversas
CREATE TABLE conversations (
    id UUID PRIMARY KEY,
    phone_number VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    metadata JSONB,
    INDEX (phone_number, created_at)
);

-- Mensagens
CREATE TABLE messages (
    id VARCHAR(50) PRIMARY KEY,
    conversation_id UUID NOT NULL REFERENCES conversations(id),
    direction ENUM('inbound', 'outbound'),
    message_type ENUM('text', 'media', 'interactive'),
    content TEXT,
    state_after VARCHAR(50),
    cost_centavos INT,
    created_at TIMESTAMP NOT NULL,
    INDEX (conversation_id, created_at)
);

-- Auditoria
CREATE TABLE audit_log (
    id BIGSERIAL PRIMARY KEY,
    action VARCHAR(100),
    actor VARCHAR(50),
    resource_type VARCHAR(50),
    resource_id VARCHAR(100),
    changes JSONB,
    created_at TIMESTAMP NOT NULL,
    INDEX (resource_type, resource_id, created_at)
);

-- Tokens LLM (para billing)
CREATE TABLE llm_usage (
    id BIGSERIAL PRIMARY KEY,
    conversation_id UUID NOT NULL,
    model VARCHAR(50),
    input_tokens INT,
    output_tokens INT,
    total_cost_usd DECIMAL(8, 6),
    created_at TIMESTAMP NOT NULL,
    INDEX (created_at)
);
```

**Monitoramento:**
- CPU Utilization > 80%
- Database Connections (max 100)
- Read/Write Latency P95 > 100ms
- Replication Lag (Multi-AZ)
- Storage space > 80%

---

### 3.4 Load Balancer (ALB)

```
AWS Application Load Balancer
├── Listener: 443 (HTTPS)
│   ├── Target Group: ECS FastAPI (port 8000)
│   │   ├── Health Check Path: /health
│   │   ├── Interval: 30 seconds
│   │   ├── Timeout: 5 seconds
│   │   └── Healthy Threshold: 2
│   │
│   └── Path-based Routing (optional):
│       ├── /webhook/* → ECS FastAPI
│       ├── /metrics/* → Prometheus (restrito)
│       └── /flower/* → Flower Dashboard (restrito)
│
├── Certificate: AWS ACM (auto-renew)
├── Security Group: Allow inbound 443 from 0.0.0.0/0
├── Stickiness: Disabled (stateless)
└── Access Logs: S3 bucket (s3://logs-whatsapp/alb/)
```

**Health Check:**
```python
@app.get("/health")
async def health():
    try:
        redis_status = await redis_client.ping()
        db_status = await db.scalar("SELECT 1")
        return {
            "status": "healthy",
            "redis": "ok" if redis_status else "error",
            "database": "ok" if db_status else "error",
        }
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}, 503
```

---

### 3.5 Auto-Scaling

#### FastAPI Service
```
Target Metric: Average CPU Utilization
├── Target: 70%
├── Scale-up: Adicionar instância se CPU > 70% por 2 min
├── Scale-down: Remover instância se CPU < 40% por 5 min
├── Min Instances: 2
├── Max Instances: 10
└── Cooldown Period: 60 seconds
```

#### Celery Workers
```
Target Metric: Queue Depth (aproximado via Redis LLEN)
├── Target: < 100 mensagens na fila
├── Scale-up: Adicionar worker se fila > 100
├── Scale-down: Remover worker se fila < 20
├── Min Instances: 2
├── Max Instances: 20
└── Cooldown Period: 120 seconds
```

---

## 4. Networking & Security

### 4.1 VPC Architecture
```
AWS VPC (10.0.0.0/16)
│
├── Public Subnets (NAT Gateway, Bastion)
│   ├── us-east-1a: 10.0.1.0/24 (ALB)
│   └── us-east-1b: 10.0.2.0/24 (ALB)
│
├── Private Subnets (ECS, RDS, Redis)
│   ├── us-east-1a: 10.0.10.0/24 (ECS, RDS, Redis)
│   └── us-east-1b: 10.0.11.0/24 (ECS, RDS, Redis)
│
└── Database Subnets
    ├── us-east-1a: 10.0.20.0/24
    └── us-east-1b: 10.0.21.0/24
```

### 4.2 Security Groups

```
SG-ALB (Application Load Balancer)
├── Inbound
│   ├── HTTPS (443) from 0.0.0.0/0
│   └── HTTP (80) from 0.0.0.0/0 → Redirect to 443
└── Outbound
    └── All traffic to SG-ECS

SG-ECS (FastAPI Containers)
├── Inbound
│   ├── TCP 8000 from SG-ALB
│   └── TCP 22 from SG-Bastion (SSH, debugging only)
└── Outbound
    ├── TCP 6379 (Redis) to SG-Redis
    ├── TCP 5432 (PostgreSQL) to SG-RDS
    └── HTTPS 443 to 0.0.0.0/0 (Meta API, OpenAI, etc)

SG-Redis
├── Inbound
│   └── TCP 6379 from SG-ECS
└── Outbound
    └── None (stateless)

SG-RDS
├── Inbound
│   └── TCP 5432 from SG-ECS
└── Outbound
    └── None (stateless)
```

### 4.3 Secrets Management (AWS Secrets Manager)

```
/prod/whatsapp/WHATSAPP_ACCESS_TOKEN
/prod/whatsapp/WHATSAPP_APP_SECRET
/prod/whatsapp/DATABASE_PASSWORD
/prod/whatsapp/OPENAI_API_KEY
/prod/whatsapp/REDIS_PASSWORD

Rotation Policy: Automatic, every 30 days
Access Control: IAM role (ECS task role only)
```

**Em Python:**
```python
import boto3

secrets_client = boto3.client('secretsmanager', region_name='us-east-1')

def get_secret(secret_name: str) -> str:
    response = secrets_client.get_secret_value(SecretId=secret_name)
    return response['SecretString']

WHATSAPP_ACCESS_TOKEN = get_secret('/prod/whatsapp/WHATSAPP_ACCESS_TOKEN')
```

---

## 5. CI/CD Pipeline

### 5.1 GitHub Actions Workflow

```yaml
name: Deploy to Production

on:
  push:
    branches: [main]
  workflow_dispatch:

env:
  AWS_REGION: us-east-1
  ECR_REGISTRY: ${{ secrets.AWS_ACCOUNT_ID }}.dkr.ecr.us-east-1.amazonaws.com
  ECR_REPOSITORY: automacao-whatsapp

jobs:
  lint-and-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: pip install -r requirements.txt
      
      - name: Lint (black, flake8, isort)
        run: |
          black --check src/
          flake8 src/
          isort --check-only src/
      
      - name: Run tests
        run: pytest tests/ --cov=src --cov-report=xml
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3

  build-and-push:
    needs: lint-and-test
    runs-on: ubuntu-latest
    if: github.event_name == 'push'
    steps:
      - uses: actions/checkout@v3
      
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v2
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: ${{ env.AWS_REGION }}
      
      - name: Login to ECR
        run: aws ecr get-login-password --region ${{ env.AWS_REGION }} | docker login --username AWS --password-stdin ${{ env.ECR_REGISTRY }}
      
      - name: Build Docker image
        run: |
          docker build -t ${{ env.ECR_REGISTRY }}/${{ env.ECR_REPOSITORY }}:${{ github.sha }} .
          docker tag ${{ env.ECR_REGISTRY }}/${{ env.ECR_REPOSITORY }}:${{ github.sha }} ${{ env.ECR_REGISTRY }}/${{ env.ECR_REPOSITORY }}:latest
      
      - name: Push to ECR
        run: |
          docker push ${{ env.ECR_REGISTRY }}/${{ env.ECR_REPOSITORY }}:${{ github.sha }}
          docker push ${{ env.ECR_REGISTRY }}/${{ env.ECR_REPOSITORY }}:latest

  deploy:
    needs: build-and-push
    runs-on: ubuntu-latest
    steps:
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v2
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: ${{ env.AWS_REGION }}
      
      - name: Update ECS service (Blue-Green Deploy)
        run: |
          aws ecs update-service \
            --cluster prod-cluster \
            --service whatsapp-api \
            --force-new-deployment \
            --region ${{ env.AWS_REGION }}
      
      - name: Wait for deployment
        run: |
          aws ecs wait services-stable \
            --cluster prod-cluster \
            --services whatsapp-api \
            --region ${{ env.AWS_REGION }}
      
      - name: Notify Slack
        if: always()
        uses: 8398a7/action-slack@v3
        with:
          status: ${{ job.status }}
          text: 'Deploy ${{ job.status }}: AutomationWhatsapp'
          webhook_url: ${{ secrets.SLACK_WEBHOOK }}
```

---

## 6. Backup & Disaster Recovery

### 6.1 Backup Strategy

```
Daily Backups (Automated)
├── RDS PostgreSQL
│   ├── Automated backup (30 days retention)
│   ├── Cross-region replica
│   └── Manual snapshot before major changes
│
├── Redis
│   ├── RDB snapshots (daily, stored in S3)
│   └── AOF (Append-Only File) for durability
│
└── Application Logs
    ├── CloudWatch Logs (90 days)
    └── S3 Glacier (7 years for compliance)
```

### 6.2 RTO/RPO

| Component | RTO | RPO | Method |
|-----------|-----|-----|--------|
| FastAPI | < 5 min | 0 | Auto-scaling |
| Redis | < 2 min | 0 | Multi-AZ failover |
| PostgreSQL | < 2 min | 5 min | Multi-AZ + replicas |
| Overall | < 15 min | 5 min | Blue-Green + failover |

### 6.3 Disaster Recovery Plan

```
Scenario 1: Single AZ Failure
├── Detection: Health checks fail
├── Action: Auto-failover to standby AZ
└── Time: < 2 minutes

Scenario 2: Data Corruption in Primary DB
├── Detection: Backup integrity checks
├── Action: Restore from previous clean snapshot
├── Validation: Run test suite on restored DB
└── Cutover: Blue-Green deploy

Scenario 3: Cyber Attack / Ransomware
├── Detection: Anomalous query patterns
├── Action: Isolate affected resources
├── Recovery: Restore from clean backup
└── Hardening: Review security groups & IAM
```

---

## 7. Monitoramento & Observabilidade

### 7.1 Logging Architecture

```
Application Logs
│
├── stdout/stderr (JSON format)
│   └── CloudWatch Logs (retention: 90 days)
│
├── Structured Logs (via structlog)
│   ├── Level: DEBUG, INFO, WARNING, ERROR, CRITICAL
│   ├── Fields: timestamp, request_id, service, action, user_id, result
│   └── CloudWatch Logs Insights for queries
│
└── Audit Logs (PostgreSQL)
    ├── All data modifications
    ├── Retention: 1 year
    └── Immutable (append-only)
```

**Example Log Entry:**
```json
{
  "timestamp": "2026-12-06T15:30:45.123Z",
  "level": "INFO",
  "service": "whatsapp_api",
  "action": "handle_incoming_message",
  "request_id": "req-12345-abcde",
  "user_phone": "5511999999999",
  "state_before": "SHOW_MENU",
  "state_after": "AWAITING_CPF",
  "processing_time_ms": 145,
  "redis_calls": 2,
  "result": "success"
}
```

### 7.2 Metrics (Prometheus)

```
# Application Metrics
whatsapp_messages_received_total{state="text"} 1500
whatsapp_messages_sent_total{type="text"} 1200
whatsapp_message_processing_duration_seconds_bucket{le="0.5"} 150
whatsapp_message_processing_duration_seconds_bucket{le="1.0"} 200

# LLM Metrics
llm_api_calls_total{model="gpt-4"} 300
llm_input_tokens_total{model="gpt-4"} 50000
llm_output_tokens_total{model="gpt-4"} 15000
llm_api_latency_seconds_bucket{model="gpt-4",le="5"} 290
llm_cost_usd_total{model="gpt-4"} 5.25

# System Metrics
process_cpu_seconds_total 120.5
process_resident_memory_bytes 500000000  # 500 MB
redis_connected_clients 15
redis_used_memory_bytes 1000000000  # 1 GB
database_connections 10
```

### 7.3 Alerts (CloudWatch + SNS + PagerDuty)

```
Alert: Webhook Processing Latency High
├── Condition: P95 > 5 seconds for 5 minutes
├── Action: Page on-call engineer
└── Escalation: 15 min if not acknowledged

Alert: Error Rate High
├── Condition: Error rate > 5% for 2 minutes
├── Action: Send Slack notification
└── Escalation: Page if continues > 10 min

Alert: Redis Memory High
├── Condition: Memory > 80% of max
├── Action: Send email alert
└── Manual: Trigger cache cleanup

Alert: Database Replication Lag
├── Condition: Replication lag > 1 second
├── Action: Send Slack notification
└── Investigation: Check network/CPU on standby
```

---

## 8. Cost Estimation (AWS)

### Monthly Costs (Estimated)

| Service | Config | Monthly Cost |
|---------|--------|--------------|
| **ECS Fargate (FastAPI)** | 3 tasks × 1vCPU × 2GB × 24h | $80 |
| **ECS Fargate (Celery)** | 2 tasks × 2vCPU × 4GB × 24h | $160 |
| **ElastiCache (Redis)** | cache.r7g.large × 3 nodes | $150 |
| **RDS (PostgreSQL)** | db.t4g.medium Multi-AZ | $200 |
| **ALB** | Standard | $20 |
| **Data Transfer Out** | ~100GB/month | $10 |
| **CloudWatch** | Logs + Metrics + Alarms | $50 |
| **OpenAI API** | 100K tokens/day × $0.03 | $90 |
| **Secrets Manager** | Rotation | $3 |
| **Backup Storage** | RDS + Snapshots | $20 |
| **Total** | | **~$783/month** |

---

## 9. Infrastructure as Code (Terraform)

```hcl
# main.tf
terraform {
  required_version = ">= 1.0"
  
  cloud {
    organization = "your-org"
    workspaces {
      name = "prod"
    }
  }
  
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# ECS Cluster
module "ecs_cluster" {
  source = "./modules/ecs_cluster"
  
  cluster_name = "prod-cluster"
  services = [
    {
      name  = "whatsapp-api"
      image = "${var.ecr_registry}/automacao-whatsapp:latest"
      port  = 8000
      cpu   = 1024
      memory = 2048
    },
    {
      name  = "celery-worker"
      image = "${var.ecr_registry}/automacao-whatsapp:latest"
      port  = 5555
      cpu   = 2048
      memory = 4096
    }
  ]
}

# RDS PostgreSQL
module "rds" {
  source = "./modules/rds"
  
  identifier = "whatsapp-prod-db"
  engine = "postgres"
  engine_version = "15.4"
  instance_class = "db.t4g.medium"
  allocated_storage = 100
  multi_az = true
}

# Redis Cluster
module "redis" {
  source = "./modules/elasticache"
  
  cluster_id = "whatsapp-prod-redis"
  node_type = "cache.r7g.large"
  num_cache_nodes = 3
  parameter_group_name = "default.redis7"
}
```

---

## 10. Checklist de Deployment

- [ ] VPC criada com subnets públicas/privadas
- [ ] Security groups configurados
- [ ] Load Balancer criado e testado
- [ ] RDS Multi-AZ configurado
- [ ] Redis Cluster criado
- [ ] ECS Cluster criado
- [ ] IAM roles para ECS tasks
- [ ] Secrets Manager com todas as credenciais
- [ ] CloudWatch Logs configurado
- [ ] Alertas criados (email + Slack)
- [ ] Backups automatizados ativados
- [ ] DNS apontando para ALB
- [ ] Certificado SSL válido
- [ ] CI/CD pipeline testado
- [ ] Teste de failover realizado
- [ ] On-call documentation pronta
- [ ] Runbooks de operação criados

---

**Versão:** 1.0  
**Data:** 2026-12-06  
**Autor:** Copilot  
**Status:** Plano Inicial
