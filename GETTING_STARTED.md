# 🚀 Guia de Inicio Rápido

## Setup Local (Desenvolvimento)

### 1. Pré-requisitos
- Python 3.11+
- Docker & Docker Compose
- Git

### 2. Clonar o Repositório
```bash
git clone https://github.com/omagister/AutomationWhatsapp.git
cd AutomationWhatsapp
```

### 3. Configurar Variáveis de Ambiente
```bash
cp .env.example .env
# Editar .env com suas credenciais
nano .env
```

**Variáveis obrigatórias:**
```
WHATSAPP_VERIFY_TOKEN=seu_token_aqui
WHATSAPP_APP_SECRET=seu_secret_aqui
WHATSAPP_ACCESS_TOKEN=seu_access_token_aqui
WHATSAPP_PHONE_NUMBER_ID=seu_phone_id_aqui
```

### 4. Instalar Dependências (Opcional - Docker faz isto)
```bash
python -m venv venv
source venv/bin/activate  # ou `venv\Scripts\activate` no Windows
pip install -r requirements.txt
```

### 5. Iniciar com Docker Compose
```bash
make docker-up
# ou
docker-compose up -d
```

Isto inicia 8 serviços:
- **API (FastAPI):** http://localhost:8000
- **API Docs:** http://localhost:8000/docs
- **Flower (Celery):** http://localhost:5555
- **Grafana:** http://localhost:3000 (admin/admin)
- **Prometheus:** http://localhost:9090
- **Jaeger:** http://localhost:16686
- **Redis:** localhost:6379
- **PostgreSQL:** localhost:5432

### 6. Verificar Saúde
```bash
curl http://localhost:8000/health
```

Resposta esperada:
```json
{
  "status": "healthy",
  "app": "AutomationWhatsapp",
  "version": "1.0.0",
  "environment": "development"
}
```

### 7. Executar Testes
```bash
make test
# ou
pytest tests/ -v
```

### 8. Parar Serviços
```bash
make docker-down
# ou
docker-compose down
```

---

## 📚 Estrutura do Projeto

```
AutomationWhatsapp/
├── src/                        # Código fonte
│   ├── api/                    # Routers e endpoints
│   │   ├── health.py          # Health check endpoints
│   │   └── webhooks.py        # WhatsApp webhook
│   ├── core/                   # Configuração e utilities
│   │   ├── config.py          # Pydantic settings
│   │   └── logging_config.py  # Structlog setup
│   ├── services/               # Lógica de negócio
│   │   └── webhook_validator.py # Validação de assinatura
│   ├── agents/                 # LLM agents (future)
│   ├── tasks/                  # Celery tasks (future)
│   ├── models/                 # SQLAlchemy models (future)
│   └── main.py                # FastAPI app
├── tests/                      # Testes automatizados
│   ├── unit/
│   ├── integration/
│   └── load/
├── docker/                     # Configurações Docker
├── infrastructure/             # Terraform & IaC
├── docs/                       # Documentação
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── Makefile
├── README.md
├── PLANO_DESENVOLVIMENTO.md   # Fases do desenvolvimento
├── INFRAESTRUTURA.md          # Arquitetura AWS
└── arquitetura-whatsapp-cloud-api-python.md
```

---

## 🔧 Comandos Úteis

### Desenvolvimento
```bash
# Iniciar servidor de desenvolvimento
make dev

# Executar testes
make test

# Cobertura de testes
make test-cov

# Formatar código
make format

# Verificar linters
make lint
```

### Docker
```bash
# Iniciar containers
make docker-up

# Parar containers
make docker-down

# Ver logs
make docker-logs
make docker-logs-api
make docker-logs-celery

# Acessar bash na API
make docker-exec-api

# Acessar banco de dados
make docker-exec-db
```

### Git
```bash
# Instalar pre-commit hooks
make pre-commit

# Ver todos os comandos
make help
```

---

## 🌐 Configurar Webhook Meta

### 1. Acessar Meta for Developers
Ir para: https://developers.facebook.com/apps/

### 2. Adicionar Webhook
- Produto: WhatsApp
- Callback URL: `https://seu-dominio.com/webhook` (HTTPS obrigatório)
- Verify Token: Cole o valor de `WHATSAPP_VERIFY_TOKEN` do seu `.env`
- Subscribe Fields: 
  - `messages`
  - `message_status`
  - `message_template_status_update`

### 3. Testar Webhook
Meta vai fazer um POST com `hub.challenge` que nossa API responde automaticamente.

---

## 📊 Monitoramento

### Logs
Acesse: http://localhost:8000/docs
- Todos os logs aparecem em tempo real no console
- Formato JSON estruturado

### Métricas
Acesse: http://localhost:9090
- Métricas Prometheus
- Configure alertas no Grafana

### Traces
Acesse: http://localhost:16686
- Traces distribuídos com Jaeger
- Veja latência de cada operação

### Dashboard
Acesse: http://localhost:3000
- Grafana com dashboards pré-configurados
- Alertas e notificações

---

## 🐛 Troubleshooting

### Erro: "Connection refused" no Redis
```bash
# Verificar se Redis está rodando
docker-compose ps redis

# Reiniciar Redis
docker-compose restart redis
```

### Erro: "Database connection failed"
```bash
# Verificar se PostgreSQL está rodando
docker-compose ps db

# Ver logs
docker-compose logs db

# Resetar banco
docker-compose down -v
docker-compose up -d
```

### Erro: "Invalid webhook signature"
- Verifique se `WHATSAPP_APP_SECRET` está correto
- A assinatura é validada com HMAC-SHA256

### Porta já em uso
```bash
# Mudar porta no docker-compose.yml
# Por exemplo, alterar de 8000:8000 para 8001:8000
ports:
  - "8001:8000"
```

---

## 📖 Próximos Passos

1. **FASE 2:** Implementar handlers de mensagens
   - Ver: [PLANO_DESENVOLVIMENTO.md](./PLANO_DESENVOLVIMENTO.md#fase-2-core-da-api---webhooks--validação-semana-2-3)

2. **FASE 3:** Máquina de Estados
   - Exemplo: fluxo "2ª Via de Boleto"

3. **FASE 4:** Integração LLM
   - Setup OpenAI GPT-4
   - RAG com embeddings

4. **Produção:** Deploy no AWS
   - Ver: [INFRAESTRUTURA.md](./INFRAESTRUTURA.md)

---

## 📝 Logs de Exemplo

Quando uma mensagem chega:
```json
{
  "timestamp": "2026-12-06T15:30:45.123Z",
  "level": "INFO",
  "service": "whatsapp_api",
  "action": "webhook_received",
  "request_id": "req-12345",
  "entries": 1,
  "event": "message_received"
}
```

---

## ✅ Checklist de Setup

- [ ] Repositório clonado
- [ ] `.env` configurado
- [ ] Docker & docker-compose instalados
- [ ] `make docker-up` executado
- [ ] Verificado `http://localhost:8000/health` → 200 OK
- [ ] Visitado `http://localhost:8000/docs` → Swagger UI funciona
- [ ] Testes passando: `make test`
- [ ] Webhook Meta testado (challenge)

---

## 🤝 Precisando de Ajuda?

- Docs: [README.md](./README.md)
- Arquitetura: [INFRAESTRUTURA.md](./INFRAESTRUTURA.md)
- Plano: [PLANO_DESENVOLVIMENTO.md](./PLANO_DESENVOLVIMENTO.md)
- Issues: https://github.com/omagister/AutomationWhatsapp/issues

---

**Pronto para começar?** Execute: `make docker-up && sleep 5 && curl http://localhost:8000/health` 🚀
