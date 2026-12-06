# Arquitetura Técnica: WhatsApp Cloud API Oficial (Sem BSP) em Python

Este documento consolida a análise técnica, estrutura de custos, arquitetura recomendada e código-base para implementar um sistema de **atendimento ao cliente 100% automatizado** utilizando a **WhatsApp Cloud API oficial da Meta** diretamente (sem intermediários/BSP), desenvolvido em **Python**.

---

## 1. Viabilidade e Comparativo: Cloud API Direta vs. BSP

**Sim, é totalmente possível utilizar a API oficial do WhatsApp sem um BSP (Business Solution Provider)** por meio da **WhatsApp Cloud API** hospedada pela própria Meta. Como há equipe técnica interna, a integração direta é a escolha mais vantajosa para eliminar taxas de plataforma e manter controle total sobre a arquitetura.

| Critério | Cloud API Direta (Meta) | Com BSP |
| :--- | :--- | :--- |
| **Custo de plataforma** | Zero (paga-se apenas o consumo direto da Meta) | Mensalidade + *markup* por mensagem |
| **Controle técnico** | Total (*webhooks*, logs, arquitetura, dados) | Limitado ao painel e APIs do fornecedor |
| **Tempo de implantação** | Médio (exige desenvolvimento e infraestrutura) | Rápido (painel e fluxos prontos) |
| **Suporte** | Documentação e suporte padrão Meta | Suporte dedicado do parceiro |

### Pré-requisitos de Configuração na Meta
1. **Conta e Verificação Empresarial:** Criar ou utilizar um portfólio no **Meta Business Suite** e concluir a verificação da empresa com CNPJ e documentação oficial.
2. **Aplicativo no Meta for Developers:** Criar um aplicativo do tipo *Business*, adicionar o produto **WhatsApp** e gerar um *System User Token* permanente.
3. **Número de Telefone Exclusivo:** Vincular um número dedicado (que não esteja ativo no WhatsApp pessoal nem no WhatsApp Business App).
4. **Infraestrutura HTTPS:** Disponibilizar um *endpoint* público com certificado SSL válido para recebimento dos *webhooks* da Meta.
5. **Templates Aprovados:** Cadastrar modelos de mensagem no painel da Meta caso haja necessidade de iniciar conversas ou retomar contatos após 24 horas.

---

## 2. Estrutura de Custos da Meta (Brasil)

Na Cloud API direta não há mensalidade. A cobrança da Meta é feita por mensagem entregue e varia conforme a categoria e quem inicia a interação:

| Cenário no Atendimento | Regra da Meta | Custo Estimado (Brasil) |
| :--- | :--- | :--- |
| **Cliente chama a empresa (Janela de 24h)** | Abre uma janela de 24 horas a cada mensagem do cliente para respostas livres (texto, áudio, botões, listas). | **Grátis nas primeiras 1.000 mensagens/mês** por número; após a franquia, cerca de **R$ 0,035** por mensagem de serviço. |
| **Empresa retoma contato após 24h** | Exige o disparo de um **Template aprovado** (ex.: categoria *Utilidade* para atualização de protocolo/pedido). | Cerca de **R$ 0,035** por mensagem de utilidade entregue. |
| **Disparo promocional ativo** | Exige **Template de Marketing** aprovado. | Cerca de **R$ 0,3217** por mensagem entregue. |

*Nota: Os valores exatos em reais podem sofrer ajustes conforme a tabela vigente da Meta.*

---

## 3. Stack Recomendada em Python

Para suportar um atendimento **100% automatizado** com alta disponibilidade, baixa latência e tolerância a falhas:

* **API e Webhooks:** **FastAPI** + **Uvicorn** para receber eventos `POST` da Meta e validar a assinatura criptográfica (`X-Hub-Signature-256`).
* **Comunicação com Graph API:** **httpx** (assíncrono) para envio de mensagens de texto, botões interativos, listas e mídias.
* **Gerenciamento de Estado, Fila e Idempotência:** **Redis** + **Celery** (ou **ARQ**) para desacoplar o recebimento do *webhook* do processamento lógico, garantindo resposta `200 OK` imediata à Meta.
* **Motor de Atendimento Híbrido:** Combinação de máquina de estados determinística (no Redis) com orquestração de IA generativa (**LangGraph** ou **PydanticAI**).

---

## 4. Estratégia de Atendimento: Modelo Híbrido

Para equilibrar previsibilidade, custo de tokens e experiência do usuário, recomenda-se uma **arquitetura híbrida** em vez de depender exclusivamente de fluxos fixos ou exclusivamente de LLMs:

| Critério | Fluxos Fixos (Máquina de Estados) | IA Generativa (LLM + APIs/RAG) | Híbrido (Recomendado) |
| :--- | :--- | :--- | :--- |
| **Previsibilidade** | Total (segue regras exatas) | Média (depende de *prompts* e *guardrails*) | Alta nas transações, flexível nas dúvidas |
| **Custo operacional** | Praticamente zero (apenas servidor) | Custo por token a cada interação | Otimizado (IA atua apenas quando necessário) |
| **Experiência do usuário** | Ótima com botões/listas; rígida em texto | Natural, entende linguagem informal | Combina agilidade visual com linguagem natural |
| **Complexidade em Python** | Baixa (`Redis` + dicionário de estados) | Média/Alta (`LangGraph` + *tools*) | Média (roteador de intenção + estados) |

### Funcionamento das Camadas
1. **Camada Interativa (Botões e Listas Nativas):** Menus rápidos para as demandas mais frequentes (ex.: *2ª Via de Boleto*, *Rastrear Pedido*, *Suporte Técnico*), reduzindo erros de digitação.
2. **Camada Determinística (Estados no Redis):** Quando o cliente entra em um fluxo transacional (ex.: informar CPF ou número de pedido), o estado salvo no Redis intercepta a resposta e valida os dados diretamente via código/API sem acionar a LLM.
3. **Camada de IA Generativa (LLM + RAG + Function Calling):** Acionada para dúvidas abertas ou solicitações fora do menu padrão. Consulta uma base vetorial (FAQs, manuais, políticas) e executa *tools* Python conectadas ao banco de dados ou APIs internas.

---

## 5. Boas Práticas e Pontos Críticos

* **Idempotência no Webhook:** A Meta pode reenviar o mesmo evento caso não receba `200 OK` rapidamente. Armazene o `message.id` no Redis com TTL (ex.: 24h) usando `SET ... NX` para evitar respostas duplicadas.
* **Controle da Janela de 24 Horas:** Registre o *timestamp* da última mensagem recebida por cliente. Bloqueie envios de texto livre caso o TTL expire, exigindo o uso de *templates* aprovados.
* **Filas Distribuídas em Produção:** Substitua tarefas em memória (`BackgroundTasks`) por **Celery** ou **ARQ** com Redis em produção, evitando perda de mensagens durante atualizações ou reinicializações de contêineres.
* **Segurança e Autenticação na IA:** Nunca permita que o agente LLM consulte ou altere dados sensíveis apenas com base no número de telefone do WhatsApp. Exija um segundo fator de validação (ex.: token OTP enviado por e-mail/SMS ou confirmação de dados cadastrais).
* **Fallback Automático:** Como não haverá transbordo humano em tempo real, implemente uma *tool* de abertura de ticket/protocolo no CRM ou banco de dados sempre que o bot não conseguir resolver a demanda.

---

## 6. Esqueleto de Implementação (FastAPI + Redis + Roteamento Híbrido)

```python
import hmac
import hashlib
import os
from datetime import datetime, timezone
from fastapi import FastAPI, Request, HTTPException, BackgroundTasks, Query
import httpx
import redis.asyncio as redis

app = FastAPI()

# Variáveis de ambiente
VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN", "")
APP_SECRET = os.getenv("WHATSAPP_APP_SECRET", "").encode()
ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN", "")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
GRAPH_API_URL = f"https://graph.facebook.com/v21.0/{PHONE_NUMBER_ID}/messages"

# Conexão Redis (idempotência, janela de 24h e máquina de estados)
rdb = redis.from_url("redis://localhost:6379", decode_responses=True)


def verify_signature(payload: bytes, signature_header: str) -> bool:
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = hmac.new(APP_SECRET, payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header.split("=")[1])


@app.get("/webhook")
async def verify_webhook(
    mode: str = Query(alias="hub.mode"),
    token: str = Query(alias="hub.verify_token"),
    challenge: str = Query(alias="hub.challenge"),
):
    if mode == "subscribe" and token == VERIFY_TOKEN:
        return int(challenge)
    raise HTTPException(status_code=403, detail="Token de verificação inválido")


@app.post("/webhook")
async def receive_webhook(request: Request, background_tasks: BackgroundTasks):
    raw_body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")

    if not verify_signature(raw_body, signature):
        raise HTTPException(status_code=401, detail="Assinatura inválida")

    data = await request.json()
    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for message in value.get("messages", []):
                msg_id = message["id"]
                sender = message["from"]

                # 1. Idempotência: ignora eventos duplicados da Meta
                is_new = await rdb.set(f"msg:{msg_id}", "1", ex=86400, nx=True)
                if not is_new:
                    continue

                # 2. Renova janela de 24h (TTL = 86400 segundos)
                now_iso = datetime.now(timezone.utc).isoformat()
                await rdb.set(f"window:{sender}", now_iso, ex=86400)

                # 3. Enfileira o processamento assíncrono (usar Celery/ARQ em produção)
                background_tasks.add_task(handle_incoming_message, sender, message)

    return {"status": "ok"}


def extract_user_input(message: dict) -> str:
    msg_type = message.get("type")
    if msg_type == "text":
        return message.get("text", {}).get("body", "").strip()
    if msg_type == "interactive":
        interactive = message.get("interactive", {})
        if interactive.get("type") == "button_reply":
            return interactive.get("button_reply", {}).get("id", "")
        if interactive.get("type") == "list_reply":
            return interactive.get("list_reply", {}).get("id", "")
    return ""


async def handle_incoming_message(sender: str, message: dict):
    user_input = extract_user_input(message)
    current_state = await rdb.get(f"state:{sender}")

    # 1. Fluxo Fixo Ativo (Máquina de Estados no Redis)
    if current_state == "AWAITING_CPF":
        digits = "".join(filter(str.isdigit, user_input))
        if len(digits) == 11:
            await rdb.delete(f"state:{sender}")
            # Exemplo: consulta determinística à API financeira interna
            await send_whatsapp_message(
                sender, f"CPF {digits} validado. Localizamos sua fatura em aberto."
            )
        else:
            await send_whatsapp_message(
                sender, "CPF inválido. Por favor, digite apenas os 11 números:"
            )
        return

    # 2. Atalhos de Botões/Listas Interativas
    if user_input == "BTN_2VIA_BOLETO":
        await rdb.set(f"state:{sender}", "AWAITING_CPF", ex=600)
        await send_whatsapp_message(
            sender, "Por favor, informe seu CPF (apenas números):"
        )
        return

    # 3. Texto livre ou dúvidas abertas -> Agente LLM com RAG e Function Calling
    ai_reply = await run_support_agent(sender=sender, query=user_input)
    await send_whatsapp_message(sender, ai_reply)


async def run_support_agent(sender: str, query: str) -> str:
    # Placeholder para integração com LangGraph / PydanticAI / SDK do provedor LLM
    return f"Recebemos sua solicitação: '{query}'. Como posso ajudar?"


async def send_whatsapp_message(
    to: str, text: str, template_name: str | None = None
):
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }

    window_open = await rdb.exists(f"window:{to}")

    if window_open:
        payload = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": text},
        }
    elif template_name:
        payload = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": "pt_BR"},
            },
        }
    else:
        raise ValueError(
            "Janela de 24h expirada. É obrigatório informar um template_name aprovado."
        )

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(GRAPH_API_URL, json=payload, headers=headers)
        response.raise_for_status()
        return response.json()
```
