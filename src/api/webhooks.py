"""
WhatsApp webhook endpoints
"""
from fastapi import APIRouter, Request, HTTPException, Query
import structlog

from src.core.config import settings
from src.services.webhook_validator import verify_webhook_signature

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get("")
async def verify_webhook(
    hub_mode: str = Query(alias="hub.mode"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
    hub_challenge: str = Query(alias="hub.challenge"),
):
    """
    Webhook verification endpoint for Meta WhatsApp API
    
    This endpoint is called by Meta to verify the webhook URL
    """
    if hub_mode == "subscribe" and hub_verify_token == settings.WHATSAPP_VERIFY_TOKEN:
        logger.info("webhook_verified", mode=hub_mode)
        return int(hub_challenge)
    
    logger.warning("webhook_verification_failed", mode=hub_mode)
    raise HTTPException(status_code=403, detail="Invalid verification token")


@router.post("")
async def receive_webhook(request: Request):
    """
    Receive webhook events from Meta WhatsApp API
    """
    # Get raw body for signature verification
    raw_body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")
    
    # Verify signature
    if not verify_webhook_signature(raw_body, signature, settings.WHATSAPP_APP_SECRET):
        logger.warning("invalid_webhook_signature")
        raise HTTPException(status_code=401, detail="Invalid signature")
    
    # Parse JSON
    data = await request.json()
    
    # Log webhook receipt
    logger.info(
        "webhook_received",
        entries=len(data.get("entry", [])),
    )
    
    # TODO: Process webhook events asynchronously via Celery
    # for entry in data.get("entry", []):
    #     for change in entry.get("changes", []):
    #         value = change.get("value", {})
    #         for message in value.get("messages", []):
    #             process_whatsapp_message.delay(message)
    
    return {"status": "ok"}
