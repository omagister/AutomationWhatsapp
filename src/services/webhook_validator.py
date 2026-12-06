"""
Webhook signature validation
"""
import hmac
import hashlib


def verify_webhook_signature(payload: bytes, signature_header: str, app_secret: str) -> bool:
    """
    Verify webhook signature from Meta WhatsApp API
    
    Args:
        payload: Raw request body
        signature_header: X-Hub-Signature-256 header value
        app_secret: WhatsApp app secret
    
    Returns:
        bool: True if signature is valid
    """
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    
    app_secret_bytes = app_secret.encode()
    expected_signature = hmac.new(
        app_secret_bytes,
        payload,
        hashlib.sha256
    ).hexdigest()
    
    received_signature = signature_header.split("=")[1]
    
    # Use compare_digest to prevent timing attacks
    return hmac.compare_digest(expected_signature, received_signature)
