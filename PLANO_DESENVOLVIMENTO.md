# 📋 Plano de Desenvolvimento - AutomationWhatsapp

## 📊 Visão Geral do Projeto

Sistema de **atendimento ao cliente 100% automatizado** via WhatsApp Cloud API (Meta), utilizando arquitetura híbrida com:
- Fluxos determinísticos (máquina de estados) para transações
- IA generativa (LLM) com RAG para dúvidas abertas
- Escalabilidade com Redis + Celery para processamento assíncrono

**Repositório:** https://github.com/omagister/AutomationWhatsapp  
**Stack:** Python + FastAPI + Redis + Celery + LangGraph/PydanticAI

---

## 🎯 Fases de Implementação

### **FASE 1: Fundação & Infraestrutura (Semana 1-2)**

#### 1.1 Setup do Projeto Python
- [ ] Inicializar projeto com `pyproject.toml` e gerenciadwor de dependências (Poetry/Pip)
- [ ] Estrutura de diretórios padrão:
  ```
  automacao_whatsapp/
  ├── src/
  │   ├── api/
  │   │   ├── __init__.py
  │   │   ├── webhooks.py
  │   │   └── health.py
  │   ├── core/
  │   │   ├── config.py
  │   │   ├── security.py
  │   │   └── constants.py
  │   ├── services/
  │   │   ├── whatsapp_service.py
  │   │   ├── message_handler.py
  │   │   └── idempotency_manager.py
  │   ├── agents/
  │   │   ├── state_machine.py
  │   │   └── llm_agent.py
  │   ├── tasks/
  │   │   └── celery_tasks.py
  │   └── main.py
  ├── tests/
  ├── docker/
  ├── .env.example
  └── requirements.txt
  ```
- [ ] Configurar logging estruturado (Python `logging` ou `structlog`)
- [ ] Setup do Git Hooks (pre-commit)

**Dependências:**
```
fastapi==0.115.0
uvicorn==0.30.0
httpx==0.27.0
redis==5.0.0
celery==5.4.0
pydantic==2.6.0
pydantic-settings==2.1.0
python-dotenv==1.0.0
langgraph==0.2.0  # ou PydanticAI
langchain==0.1.0
pytest==7.4.0
pytest-asyncio==0.23.0
```

#### 1.2 Configuração de Ambientes
- [ ] Arquivo `.env.example` com todas as variáveis necessárias:
  ```
  WHATSAPP_VERIFY_TOKEN=
  WHATSAPP_APP_SECRET=
  WHATSAPP_ACCESS_TOKEN=
  WHATSAPP_PHONE_NUMBER_ID=
  REDIS_URL=redis://localhost:6379
  CELERY_BROKER_URL=redis://localhost:6379
  ENVIRONMENT=development
  LOG_LEVEL=INFO
  ```
- [ ] Validação de configurações com Pydantic
- [ ] Suporte para diferentes profiles (dev, staging, prod)

#### 1.3 Containerização
- [ ] Dockerfile para aplicação FastAPI
- [ ] docker-compose.yml com serviços:
  - API (FastAPI)
  - Redis
  - Celery Worker
  - Celery Flower (monitoramento)
- [ ] Scripts de inicialização e saúde

#### 1.4 Conta & Verificação Meta
- [ ] ✅ **Já documentado:** Criar conta Meta for Developers
- [ ] ✅ **Já documentado:** Verificação empresarial com CNPJ
- [ ] ✅ **Já documentado:** Gerar System User Token
- [ ] ✅ **Já documentado:** Vincular número dedicado
- [ ] Teste de conectividade com a API (health check)

**Deliverables:**
- Repositório estruturado
- Docker-compose funcional
- Variáveis de ambiente configuradas
- Primeira execução bem-sucedida: `docker-compose up`

---

### **FASE 2: Core da API - Webhooks & Validação (Semana 2-3)**

#### 2.1 Endpoints Base
- [ ] `GET /webhook` → Verificação de token (Meta Challenge)
- [ ] `POST /webhook` → Recebimento de eventos
- [ ] `GET /health` → Status da aplicação
- [ ] `GET /metrics` → Prometheus metrics (opcional, nível 2)

#### 2.2 Validação de Assinatura
- [ ] Implementar verificação HMAC-SHA256 (`X-Hub-Signature-256`)
- [ ] Rejeitar mensagens com assinatura inválida
- [ ] Logging de todas as tentativas

#### 2.3 Parsing de Eventos
- [ ] Extrair dados de `message.text`
- [ ] Extrair dados de `message.interactive` (botões, listas)
- [ ] Suportar tipos de mídia: imagem, áudio, vídeo, documento
- [ ] Validar estrutura JSON recebida

#### 2.4 Idempotência
- [ ] Armazenar `message_id` no Redis com TTL de 24h
- [ ] Usar `SET ... NX` para verificar duplicatas
- [ ] Logging de mensagens duplicadas

#### 2.5 Testes
- [ ] Testes unitários para verificação de assinatura
- [ ] Testes de integração para parsing de eventos
- [ ] Mock da API Meta para testes sem chamadas reais

**Deliverables:**
- Webhook respondendo `200 OK` imediatamente
- Meta conseguindo validar o endpoint
- Eventos sendo logados corretamente
- Testes com cobertura > 80%

---

### **FASE 3: Máquina de Estados & Fluxos Determinísticos (Semana 3-4)**

#### 3.1 Gerenciador de Estados (Redis)
- [ ] Funções para:
  - `set_state(user_id, state_name, ttl=600)` → Armazena estado
  - `get_state(user_id)` → Recupera estado atual
  - `delete_state(user_id)` → Limpa estado
  - `get_window_ttl(user_id)` → Verifica janela de 24h
- [ ] Namespace clear (ex.: `state:5511999999999`)
- [ ] Expiração automática de estados inúteis

#### 3.2 Estados Padrão do Atendimento
Exemplo de máquina de estados:
```
START
  ↓
SHOW_MAIN_MENU → [2ª Via Boleto | Rastrear Pedido | Suporte | Falar com Humano]
  ↓
  ├─ BTN_2VIA_BOLETO → AWAITING_CPF → [valida] → BOLETO_CONSULTA → SHOW_BOLETO → END
  │
  ├─ BTN_RASTREAR → AWAITING_PEDIDO_ID → [valida] → PEDIDO_CONSULTA → SHOW_RASTREAMENTO → END
  │
  ├─ BTN_SUPORTE → TEXT_FREE (enviado para LLM)
  │
  └─ BTN_HUMANO → CREATE_TICKET → WAITING_HANDOVER
```

#### 3.3 Fluxo de Validação de Dados
- [ ] Validadores customizados:
  - `validate_cpf(input)` → 11 dígitos + algoritmo
  - `validate_email(input)` → Formato email
  - `validate_phone(input)` → Formato telefone
  - `validate_pedido_id(input)` → Formato interno
- [ ] Mensagens de erro amigáveis ao usuário
- [ ] Limite de tentativas (ex.: 3 tentativas, depois fallback)

#### 3.4 Consultas a APIs Internas
- [ ] Interface abstrata `InternalAPI`:
  ```python
  class InternalAPI:
      async def get_boleto(cpf: str) -> dict
      async def get_rastreamento(pedido_id: str) -> dict
      async def criar_ticket(user_data: dict) -> dict
  ```
- [ ] Implementações mock para testes
- [ ] Tratamento de erros e timeouts

#### 3.5 Resposta com Botões/Listas Interativas
- [ ] Wrapper para enviar mensagens com botões:
  ```python
  await send_interactive_message(
      to="5511999999999",
      type="button",
      body="O que você deseja?",
      buttons=[
          {"id": "BTN_2VIA", "title": "2ª Via de Boleto"},
          {"id": "BTN_RASTREAR", "title": "Rastrear Pedido"},
      ]
  )
  ```
- [ ] Suporte a listas (max 10 itens)
- [ ] Validação de tamanho/formato para Meta

#### 3.6 Testes
- [ ] Testes para cada transição de estado
- [ ] Testes de validação de entrada
- [ ] Mock de APIs internas
- [ ] Testes de timeout e fallback

**Deliverables:**
- Fluxo "2ª Via de Boleto" funcionando end-to-end
- Fluxo "Rastrear Pedido" funcionando end-to-end
- Estados persistindo corretamente em Redis
- Validações funcionando

---

### **FASE 4: Integração com LLM & Agente IA (Semana 4-5)**

#### 4.1 Escolher Provedor LLM
- [ ] OpenAI (GPT-4 Turbo) → Mais caro, melhor qualidade
- [ ] Claude (Anthropic) → Excelente em context window
- [ ] Mistral / Groq → Mais barato
- [ ] Google Gemini → Integração com Search + IA

**Recomendação:** OpenAI GPT-4 Turbo (melhor custo-benefício para suporte técnico)

#### 4.2 Orquestrador LLM (LangGraph)
- [ ] Setup do LangGraph:
  ```python
  from langgraph.graph import StateGraph
  
  graph = StateGraph(AgentState)
  graph.add_node("retrieve_docs", retrieve_docs_node)
  graph.add_node("generate_response", generate_response_node)
  graph.add_node("validate_response", validate_response_node)
  graph.set_entry_point("retrieve_docs")
  ```
- [ ] Nós da rede:
  1. **Retrieve Docs** → Busca em base vetorial (FAQs, políticas)
  2. **Route Intent** → Classifica se precisa de IA ou fluxo fixo
  3. **Generate Response** → LLM gera resposta com RAG
  4. **Validate Response** → Valida se resposta é segura
  5. **Execute Tools** → Chama APIs internas (criar ticket, consultar CRM)

#### 4.3 Base Vetorial (RAG)
- [ ] Escolher embedding model:
  - OpenAI Embeddings (padrão)
  - Sentence Transformers (open-source)
- [ ] Store vetorial:
  - Pinecone (cloud, gerenciado)
  - Weaviate (self-hosted)
  - Redis Vector DB (já temos Redis)
- [ ] Pipeline de ingestão:
  ```
  PDFs/FAQs/Manuais → Chunk (500 tokens) → Embed → Store
  ```
- [ ] Implementar busca semântica:
  ```python
  async def retrieve_relevant_docs(query: str, top_k: int = 3) -> list[str]
  ```

#### 4.4 Function Calling (Tools)
- [ ] Definir tools disponíveis ao LLM:
  - `create_support_ticket(issue: str, priority: str) → ticket_id`
  - `get_faq_category(category: str) → [questions]`
  - `consult_crm(customer_id: str) → customer_data`
  - `send_email(to: str, subject: str, body: str) → success`
- [ ] Validação de argumentos before execution
- [ ] Fallback se tool falhar

#### 4.5 Prompt Engineering & Guardrails
- [ ] System prompt otimizado:
  ```
  Você é um agente de suporte amigável de uma empresa X.
  Você ajuda clientes com dúvidas sobre [domínio].
  REGRAS:
  - NUNCA compartilhe dados de outros clientes
  - NUNCA altere dados sem confirmação explícita
  - Peça confirmação antes de executar tools que modificam dados
  - Respostas devem ter máximo 2000 caracteres
  ```
- [ ] Validação de respostas (content policy)
- [ ] Limite de tokens por mensagem

#### 4.6 Monitoramento & Fallback
- [ ] Logging de todas as chamadas ao LLM
- [ ] Tracking de tokens (input + output)
- [ ] Fallback para resposta padrão se LLM falhar
- [ ] Alertas para respostas "não confiantes" (confidence < 0.7)

#### 4.7 Testes
- [ ] Testes com prompts maliciosos (prompt injection)
- [ ] Testes com documentos desatualizados
- [ ] Testes de função calling
- [ ] Testes de fallback

**Deliverables:**
- LangGraph rodando com pelo menos 3 nós
- Base vetorial populada com 50+ FAQs
- LLM respondendo perguntas abertas com contexto
- Logging completo de chamadas LLM

---

### **FASE 5: Fila & Processamento Assíncrono (Semana 5-6)**

#### 5.1 Substituir BackgroundTasks por Celery
- [ ] Configuração do Celery + Redis:
  ```python
  from celery import Celery
  
  app = Celery(
      'automacao_whatsapp',
      broker='redis://localhost:6379',
      backend='redis://localhost:6379'
  )
  ```
- [ ] Definir tasks:
  ```python
  @app.task(bind=True, max_retries=3)
  def process_whatsapp_message.delay(message_data: dict):
      try:
          # processamento
      except Exception as exc:
          raise self.retry(exc=exc, countdown=5)
  ```

#### 5.2 Garantir Idempotência em Tasks
- [ ] Usar `message_id` como chave única
- [ ] Verificar se já foi processada antes de executar
- [ ] Atualizar status em Redis: `task_status:{message_id}`

#### 5.3 Monitoramento com Flower
- [ ] Configurar Flower dashboard
- [ ] Alertas para tasks em dead letter queue
- [ ] Métricas de latência por task

#### 5.4 Retry Policy
- [ ] Configurar backoff exponencial
- [ ] Máximo de tentativas (ex.: 5)
- [ ] Dead letter queue para falhas permanentes

#### 5.5 Testes
- [ ] Testes de task retry
- [ ] Testes de idempotência
- [ ] Simular falhas de rede

**Deliverables:**
- Celery + Flower rodando
- Todas as operações assíncronas via tasks
- Monitoramento visual funcional

---

### **FASE 6: Segurança & Autenticação (Semana 6)**

#### 6.1 Validação de Dados Sensíveis
- [ ] Nunca confiar apenas em número do WhatsApp
- [ ] Implementar OTP por SMS/Email:
  ```python
  async def send_otp(user_phone: str) -> bool
  async def verify_otp(user_phone: str, otp: str) -> bool
  ```
- [ ] Armazenar OTP em Redis com TTL de 10min

#### 6.2 Rate Limiting
- [ ] Limitar requisições por número do WhatsApp
- [ ] Usar `aioredis` para rate limiter:
  ```python
  async def is_rate_limited(user_id: str, limit: int = 10, window: int = 60) -> bool
  ```
- [ ] Limites diferentes por tipo de ação

#### 6.3 Encriptação de Dados em Repouso
- [ ] Encriptar dados sensíveis (CPF, email, telefone)
- [ ] Usar `cryptography` lib
- [ ] Armazenar chaves em variáveis de ambiente

#### 6.4 Auditoria & Logs
- [ ] Logs de todas as operações:
  - Quem (número do WhatsApp)
  - O quê (ação realizada)
  - Quando (timestamp)
  - Resultado (sucesso/falha)
- [ ] Rotação de logs (ex.: 7 dias)
- [ ] Integração com ELK Stack (opcional)

#### 6.5 Certificados & HTTPS
- [ ] ✅ **Já documentado:** Certificado SSL válido
- [ ] Renovação automática (Certbot/Let's Encrypt)
- [ ] Teste de segurança com SSL Labs

#### 6.6 Testes de Segurança
- [ ] OWASP Top 10 (injection, auth, etc.)
- [ ] Teste de prompt injection
- [ ] Teste de rate limiting

**Deliverables:**
- OTP funcionando
- Rate limiting ativo
- Auditoria completa de operações sensíveis
- Relatório de segurança

---

### **FASE 7: Observabilidade & Monitoramento (Semana 6-7)**

#### 7.1 Logging Estruturado
- [ ] Usar `structlog` ou Python `logging.JSONFormatter`
- [ ] Correlate logs com `request_id` (uuid)
- [ ] Níveis: DEBUG, INFO, WARNING, ERROR, CRITICAL

#### 7.2 Métricas (Prometheus)
- [ ] Métricas principais:
  - `whatsapp_messages_received_total` (counter)
  - `whatsapp_messages_sent_total` (counter)
  - `llm_api_calls_total` (counter)
  - `llm_tokens_used` (gauge)
  - `webhook_processing_duration_seconds` (histogram)
  - `state_machine_state_changes` (counter)
- [ ] Expor em `/metrics`

#### 7.3 Traces Distribuídos (Jaeger/OpenTelemetry)
- [ ] Instrumentar funções críticas:
  - `receive_webhook()`
  - `handle_incoming_message()`
  - `send_whatsapp_message()`
  - Chamadas ao LLM
- [ ] Jaeger local para visualizar traces

#### 7.4 Alertas
- [ ] Configurar alertas no Grafana:
  - Webhook processing time > 5s
  - LLM API latência > 10s
  - Taxa de erro > 5%
  - Redis connection failed
- [ ] Notificações via email/Slack

#### 7.5 Dashboards
- [ ] Grafana dashboard com:
  - Throughput de mensagens
  - Latência P50/P95/P99
  - Taxa de erro por fluxo
  - Uso de tokens LLM
  - Performance de Redis

**Deliverables:**
- Logs estruturados em JSON
- Métricas em Prometheus
- Dashboard Grafana funcional
- Alertas configurados

---

### **FASE 8: Testes End-to-End & Produção (Semana 7-8)**

#### 8.1 Testes Automatizados
- [ ] Cobertura mínima: 80%
- [ ] Tipos:
  - Unitários (services, utils)
  - Integração (API + Redis)
  - E2E (simular conversas completas)
- [ ] Usar `pytest` + `pytest-asyncio`

#### 8.2 Simulador de Conversas
- [ ] Script Python para simular múltiplas conversas:
  ```python
  async def simulate_conversation():
      # 1. Enviar mensagem de hello
      # 2. Usuário clica em "2ª Via Boleto"
      # 3. Sistema pede CPF
      # 4. Usuário envia CPF válido
      # 5. Sistema mostra boleto
  ```
- [ ] Métricas de sucesso (latência, taxa de erro)

#### 8.3 Teste de Carga
- [ ] Usar `locust` ou `k6` para simular 100-1000 usuários simultâneos
- [ ] Medir:
  - Throughput máximo (msgs/sec)
  - Latência P95/P99
  - Uso de memória/CPU
  - Comportamento do Redis sob carga

#### 8.4 Preparar Ambientes
- [ ] **Staging:** Espelho da produção, com dados fake
- [ ] **Produção:** Com backups e failover

#### 8.5 Checklist de Deploy
- [ ] [ ] Código revisado (code review)
- [ ] [ ] Testes passando (CI/CD)
- [ ] [ ] Variáveis de ambiente configuradas
- [ ] [ ] Migrações de banco (se houver)
- [ ] [ ] Backups realizados
- [ ] [ ] Monitoramento ativo
- [ ] [ ] Plano de rollback pronto

#### 8.6 Documentação
- [ ] README.md com setup e quickstart
- [ ] API docs (Swagger/OpenAPI)
- [ ] Runbook de operações (troubleshooting)
- [ ] Arquitetura visual (Miro/Excalidraw)

**Deliverables:**
- Teste de carga > 1000 rps
- Cobertura de testes > 80%
- Documentação completa
- Deploy checklist

---

### **FASE 9: Deploy & Go-Live (Semana 8-9)**

#### 9.1 Infraestrutura
- [ ] Escolher plataforma:
  - **AWS:** ECS/Fargate + RDS (optional) + ElastiCache
  - **GCP:** Cloud Run + Memorystore
  - **Azure:** Container Instances + Cache for Redis
  - **Self-hosted:** VPS + Docker Swarm/Kubernetes

**Recomendação:** AWS ECS + ElastiCache (melhor custo/performance)

#### 9.2 CI/CD Pipeline
- [ ] GitHub Actions com jobs:
  1. **Lint:** `black`, `flake8`, `isort`
  2. **Test:** `pytest` com cobertura
  3. **Build:** Docker image
  4. **Push:** Registrar imagem (ECR/DockerHub)
  5. **Deploy:** Trigger ECS/Cloud Run

#### 9.3 Database (se necessário)
- [ ] PostgreSQL para dados persistentes:
  - Histórico de conversas
  - Dados de clientes (encriptados)
  - Logs de auditoria
- [ ] Backups automáticos (daily)
- [ ] Replicação (HA setup)

#### 9.4 Secrets Management
- [ ] Usar AWS Secrets Manager / Azure Key Vault / Google Secret Manager
- [ ] Nunca committar secrets
- [ ] Rotação automática de tokens

#### 9.5 Scaling & Auto-healing
- [ ] Configurar auto-scaling:
  - Min instances: 2 (HA)
  - Max instances: 10 (carga máxima)
  - Trigger: CPU > 70% ou memória > 80%
- [ ] Health checks a cada 10s
- [ ] Reiniciar containers falhando

#### 9.6 Disaster Recovery
- [ ] RTO (Recovery Time Objective): < 15min
- [ ] RPO (Recovery Point Objective): < 5min
- [ ] Backups multi-região
- [ ] Teste de failover mensal

#### 9.7 Go-Live
- [ ] [ ] Testar webhook com Meta (staging)
- [ ] [ ] Bluegreen deploy (zero downtime)
- [ ] [ ] Monitorar primeiras 24h
- [ ] [ ] Ter on-call team pronto
- [ ] [ ] Comunicar com stakeholders

**Deliverables:**
- Pipeline CI/CD 100% automatizado
- Infraestrutura redundante
- Sistema em produção recebendo mensagens reais
- Monitoramento ativo

---

## 📦 Dependências & Stack Final

### Python
```toml
[tool.poetry.dependencies]
python = "^3.11"
fastapi = "^0.115.0"
uvicorn = { extras = ["standard"], version = "^0.30.0" }
httpx = "^0.27.0"
redis = "^5.0.0"
celery = { extras = ["redis"], version = "^5.4.0" }
pydantic = "^2.6.0"
pydantic-settings = "^2.1.0"
python-dotenv = "^1.0.0"
langgraph = "^0.2.0"
langchain = "^0.1.0"
openai = "^1.3.0"
sqlalchemy = "^2.0.0"  # se usar DB
cryptography = "^41.0.0"
structlog = "^24.1.0"
prometheus-client = "^0.19.0"
opentelemetry-api = "^1.21.0"
opentelemetry-sdk = "^1.21.0"
opentelemetry-exporter-jaeger = "^1.21.0"
```

### Infraestrutura
- **API Server:** FastAPI + Uvicorn
- **Message Queue:** Celery + Redis
- **Cache & State:** Redis
- **Database:** PostgreSQL (opcional)
- **Vector DB:** Pinecone / Weaviate / Redis Vector
- **LLM:** OpenAI GPT-4 Turbo
- **Monitoring:** Prometheus + Grafana + Jaeger
- **Container:** Docker + docker-compose
- **CI/CD:** GitHub Actions
- **Cloud:** AWS ECS / GCP Cloud Run / Azure Container Instances

---

## 🚀 Timeline Resumida

| Fase | Duração | Foco |
|------|---------|------|
| 1 | Semana 1-2 | Fundação, Docker, Meta setup |
| 2 | Semana 2-3 | Webhooks, validação, idempotência |
| 3 | Semana 3-4 | Máquina de estados, fluxos |
| 4 | Semana 4-5 | LLM, LangGraph, RAG |
| 5 | Semana 5-6 | Celery, processamento assíncrono |
| 6 | Semana 6 | Segurança, OTP, rate limiting |
| 7 | Semana 6-7 | Observabilidade, logs, métricas |
| 8 | Semana 7-8 | Testes, carga, documentação |
| 9 | Semana 8-9 | Deploy, CI/CD, go-live |

**Total: ~8-9 semanas** de desenvolvimento contínuo

---

## 📈 Métricas de Sucesso

- ✅ 99.9% de uptime
- ✅ Latência P95 < 2s para fluxos determinísticos
- ✅ Latência P95 < 5s para LLM
- ✅ Taxa de erro < 1%
- ✅ 80%+ de respostas automáticas (sem escalação)
- ✅ Custo < R$ 0.10 por mensagem (incluindo infra + LLM)

---

## 📞 Próximos Passos

1. **Semana 1:** Implementar FASE 1 (setup + Docker)
2. **Semana 2:** Implementar FASE 2 (webhooks)
3. **Semana 3:** Implementar FASE 3 (máquina de estados)
4. **Semana 4-5:** Implementar FASE 4 (LLM)
5. ...

---

## 📝 Notas Importantes

- **Nunca** confiar apenas em número do WhatsApp para operações sensíveis → sempre OTP
- **Sempre** validar assinatura HMAC do webhook
- **Sempre** usar máquina de estados para transações críticas
- **Sempre** ter fallback para transbordo humano
- **Sempre** logar todas as operações
- **Nunca** reenviar a mesma mensagem 2x (idempotência!)
- **Sempre** testar em staging antes de produção
- **Sempre** ter on-call team para produção

---

**Versão:** 1.0  
**Data:** 2026-12-06  
**Autor:** Copilot  
**Status:** Plano Inicial
