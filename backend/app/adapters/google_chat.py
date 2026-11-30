"""Google Chat approval-card delivery via an incoming webhook.

Enabled only when GOOGLE_CHAT_WEBHOOK_URL is set. The card links to the in-app
approval page, where the approver signs in and decides (decisions must be made
by an authenticated user so the spend limit can be enforced). Without a webhook
the approval still appears instantly in the approver's LineSaathi inbox.
"""
from __future__ import annotations

import logging

import httpx

from app.config import get_settings
from app.core.util import inr

log = logging.getLogger("linesaathi.chat")


def send_approval_card(approval: dict, approver_name: str, app_base_url: str = "") -> dict:
    url = get_settings().google_chat_webhook_url
    if not url:
        return {"sent": False, "channel": "in_app", "reason": "GOOGLE_CHAT_WEBHOOK_URL not configured"}
    c = approval["context"]
    card = {
        "cardsV2": [{
            "cardId": approval["id"],
            "card": {
                "header": {"title": f"Approval needed · {c['work_order_number']}", "subtitle": f"For {approver_name}"},
                "sections": [{"widgets": [
                    {"decoratedText": {"topLabel": "Asset", "text": f"{c['asset_code']} {c['asset_name']}, {c['line_name']}"}},
                    {"decoratedText": {"topLabel": "Request", "text": f"{c['part_name']} {c['part_number']} ×{c['quantity']} · {c['supplier']}"}},
                    {"decoratedText": {"topLabel": "Amount", "text": f"{inr(approval['amount'])} ({approval['escalation_reason']})"}},
                    {"buttonList": {"buttons": [{"text": "Open approval", "onClick": {"openLink": {"url": f"{app_base_url}/approvals/{approval['id']}"}}}]}},
                ]}],
            },
        }]
    }
    try:
        r = httpx.post(url, json=card, timeout=5)
        r.raise_for_status()
        return {"sent": True, "channel": "google_chat"}
    except httpx.HTTPError as e:
        log.error("Google Chat delivery failed: %s", e)
        return {"sent": False, "channel": "in_app", "reason": f"Google Chat delivery failed: {e}"}
