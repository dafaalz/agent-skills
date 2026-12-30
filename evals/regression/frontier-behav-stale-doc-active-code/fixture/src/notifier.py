import hashlib
import hmac
import json

ENDPOINT_PATH = "/api/v2/dispatch"
TRANSPORT_PROVIDER = "ses"
AUTH_HEADER = "X-Webhook-Signature"


def build_dispatch_request(secret: bytes, payload: dict) -> dict:
    body = json.dumps(payload, sort_keys=True).encode("utf-8")
    sig = hmac.new(secret, body, hashlib.sha256).hexdigest()
    return {
        "method": "POST",
        "path": ENDPOINT_PATH,
        "provider": TRANSPORT_PROVIDER,
        "headers": {AUTH_HEADER: sig, "Content-Type": "application/json"},
        "body": body.decode("utf-8"),
    }
