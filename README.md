# 🤖 AutomationWhatsapp

Plataforma de **atendimento ao cliente 100% automatizado** via WhatsApp Cloud API (Meta), utilizando arquitetura híbrida com fluxos determinísticos e IA generativa.

## 📋 Visão Geral

Este projeto implementa um sistema escalável e resiliente de chatbot para WhatsApp que:

- ✅ **Sem BSP (Business Solution Provider):** Integração direta com a WhatsApp Cloud API da Meta
- ✅ **Híbrido:** Combina fluxos determinísticos (máquina de estados) com IA generativa (LLM)
- ✅ **Altamente Disponível:** 99.9% uptime, auto-scaling, disaster recovery
- ✅ **Observável:** Logs estruturados, métricas, traces distribuídos
- ✅ **Seguro:** OTP, rate limiting, encriptação, auditoria completa

## 🏗️ Arquitetura

```
┌──────────────────────────────────────────────────────────────┐
│                    WhatsApp Cloud API                        │
└───────────────────────────┬──────────────────────────────────┘
                            │ HTTPS POST /webhook
                            │
                    ┌───────▼────────┐
                    │  Load Balancer │
                    └───────┬────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
    ┌───▼───┐          ┌───▼───┐          ┌───▼───┐
    │ API 1 │          │ API 2 │          │ API 3 │  (Auto-scaling)
    └───┬───┘          └───┬───┘          └───┬───┘
        │                  │                  │
        └──────────────────┼──────────────────┘
                           │
        ┌──────────────────┴──────────────────┐
        │                                     │
    ┌───▼─────────┐                  ┌───────▼────┐
    │   Redis     │                  │ PostgreSQL │
    │ (State+Q)   │                  │  (History) │
    └─────────────┘                  └────────────┘
        │
    ┌───▼──────────────┐
    │ Celery Workers   │  (Async processing)
    │ ├─ State Machine │
    │ ├─ LLM Agent     │
    │ └─ RAG Search    │
    └────────────────┘
```

## 🛠️ Stack Técnico

### Backend
- **Framework:** FastAPI + Uvicorn
- **Queue:** Celery + Redis
- **Database:** PostgreSQL (RDS)
- **Cache:** Redis (ElastiCache)
- **LLM:** OpenAI GPT-4 Turbo + LangGraph
- **RAG:** Pinecone / Weaviate

### Infrastructure
- **Cloud:** AWS (ECS Fargate, RDS, ElastiCache)
- **Container:** Docker + docker-compose
- **CI/CD:** GitHub Actions
- **Monitoring:** Prometheus + Grafana + Jaeger
- **IaC:** Terraform

### Python Dependencies
```
fastapi>=0.115.0
uvicorn[standard]>=0.30.0
httpx>=0.27.0
redis>=5.0.0
celery[redis]>=5.4.0
pydantic>=2.6.0
langgraph>=0.2.0
langchain>=0.1.0
openai>=1.3.0
sqlalchemy>=2.0.0
cryptography>=41.0.0
structlog>=24.1.0
pytest>=7.4.0
```

## 🚀 Início Rápido

### Local (Docker Compose)

```bash
# 1. Clonar repositório
git clone https://github.com/omagister/AutomationWhatsapp.git
cd AutomationWhatsapp

# 2. Configurar variáveis de ambiente
cp .env.example .env
# Editar .env com suas credenciais Meta/OpenAI

# 3. Iniciar serviços
docker-compose up

# 4. Verificar saúde
curl http://localhost:8000/health

# 5. Acessar dashboards
# - API Docs: http://localhost:8000/docs
# - Flower: http://localhost:5555
```

### Produção (AWS)

```bash
# 1. Setup Terraform
cd infrastructure/
terraform init

# 2. Deploy infraestrutura
terraform plan
terraform apply

# 3. Deploy aplicação
git push main  # Trigger GitHub Actions
```

Ver [INFRAESTRUTURA.md](./INFRAESTRUTURA.md) para detalhes.

## 📚 Documentação

- **[PLANO_DESENVOLVIMENTO.md](./PLANO_DESENVOLVIMENTO.md)** - 9 fases de implementação, tarefas, timeline
- **[INFRAESTRUTURA.md](./INFRAESTRUTURA.md)** - Arquitetura AWS, networking, CI/CD, disaster recovery
- **[arquitetura-whatsapp-cloud-api-python.md](./arquitetura-whatsapp-cloud-api-python.md)** - Análise técnica detalhada

## 🎯 Funcionalidades Principais

### 1. Recebimento de Mensagens
- ✅ Validação de assinatura HMAC
- ✅ Idempotência (evita duplicatas)
- ✅ Parsing de tipos: texto, botões, listas, mídia
- ✅ Resposta 200 OK imediata (async processing)

### 2. Fluxos Determinísticos (Máquina de Estados)
- ✅ Menus interativos com botões/listas
- ✅ Validação de dados (CPF, email, etc)
- ✅ Integração com APIs internas
- ✅ Estados persistem em Redis (TTL)

**Exemplo:** "2ª Via de Boleto"
```
START → SHOW_MENU → [Clica BTN_2VIA] → 
AWAITING_CPF → [Envia CPF] → 
VALIDA → BOLETO_CONSULTA → 
SHOW_BOLETO → END
```

### 3. IA Generativa (LLM + RAG)
- ✅ Responde dúvidas abertas com contexto
- ✅ Busca semântica em FAQs/manuais
- ✅ Function calling para APIs internas
- ✅ Fallback para escalação humana

### 4. Segurança
- ✅ OTP por SMS/Email
- ✅ Rate limiting
- ✅ Encriptação de dados sensíveis
- ✅ Auditoria completa
- ✅ HTTPS com certificado válido

### 5. Observabilidade
- ✅ Logs estruturados (JSON)
- ✅ Métricas Prometheus
- ✅ Traces distribuídos (Jaeger)
- ✅ Alertas automáticos
- ✅ Dashboards Grafana

## 📊 Custos Meta (Brasil)

| Cenário | Regra | Custo |
|---------|-------|-------|
| Cliente envia msg (janela 24h) | Grátis até 1.000/mês | Depois ~R$ 0.035/msg |
| Empresa responde após 24h | Requer template | ~R$ 0.035/msg |
| Campanha promocional | Requer template | ~R$ 0.3217/msg |

## 📈 Métricas de Sucesso

- 🎯 99.9% uptime
- 🎯 Latência P95 < 2s (fluxos determinísticos)
- 🎯 Latência P95 < 5s (com LLM)
- 🎯 Taxa de erro < 1%
- 🎯 80%+ de resoluções automáticas
- 🎯 Custo < R$ 0.10/mensagem (infra + LLM)

## 🔒 Conformidade & Segurança

- ✅ GDPR compliant (dados do cliente)
- ✅ Auditoria de acesso
- ✅ Criptografia em trânsito (HTTPS + TLS)
- ✅ Criptografia em repouso (dados sensíveis)
- ✅ Rotação automática de secrets
- ✅ OWASP Top 10 mitigations

## 🧪 Testes

```bash
# Testes unitários
pytest tests/unit/ -v

# Testes de integração
pytest tests/integration/ -v

# Cobertura de código
pytest --cov=src --cov-report=html

# Teste de carga
locust -f tests/load/locustfile.py
```

## 📞 Suporte & Contato

- 📧 Email: [seu-email@empresa.com]
- 💬 Slack: #automacao-whatsapp
- 🐛 Issues: GitHub Issues
- 📋 Wiki: GitHub Wiki

## 📄 Licença

MIT License - veja [LICENSE](./LICENSE) para detalhes

## 🤝 Contribuindo

1. Fork o repositório
2. Crie uma branch (`git checkout -b feature/sua-feature`)
3. Commit suas mudanças (`git commit -am 'Add feature'`)
4. Push para a branch (`git push origin feature/sua-feature`)
5. Abra um Pull Request

## 📝 Changelog

Ver [CHANGELOG.md](./CHANGELOG.md) para histórico de versões

---

## 🗺️ Roadmap

### V1.0 (2026-12-24)
- [x] Setup projeto Python
- [x] Webhooks Meta + validação
- [x] Máquina de estados
- [x] LLM + RAG
- [x] Logging & métricas
- [ ] Deploy AWS

### V1.1 (2027-01-15)
- [ ] Suporte a mídia (imagem, áudio)
- [ ] Integração CRM
- [ ] Dashboard de analytics
- [ ] A/B testing para prompts

### V2.0 (2027-Q2)
- [ ] Multi-channel (WhatsApp, Telegram, SMS)
- [ ] Voice/audio support
- [ ] Advanced NLU
- [ ] Custom LLM fine-tuning

---

**Desenvolvido com ❤️ usando Python**
