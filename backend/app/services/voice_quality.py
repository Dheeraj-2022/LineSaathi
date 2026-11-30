"""Voice quality on the shop floor: evidence for noisy-floor operation and barge-in.

Built from what the technician's tablet measures on every push-to-talk utterance (SNR, speech and noise
level, clipping, playback-stop time on barge-in) and from what the Live bridge records (barge-ins, time until
Gemini acknowledged the interruption, stale audio dropped). Read-back rejections ("nahi" to a read-back) are
grouped by the session's noise level as a proxy for mis-capture; the floor-test protocol in docs/TESTING.md
measures exact capture against a script.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

from app.core.context import Tenant
from app.core.util import now

BANDS = [("< 5 dB (very noisy)", -1e9, 5), ("5-10 dB (noisy)", 5, 10), ("10-20 dB (moderate)", 10, 20), (">= 20 dB (quiet)", 20, 1e9)]
STOP_RULE_PCT = 10  # PDF: stop or pivot if part numbers are mis-captured more than 1 time in 10 after tuning


def _pct(values: list[float], q: float) -> float | None:
    if not values:
        return None
    v = sorted(values)
    return round(v[min(len(v) - 1, int(round(q * (len(v) - 1))))], 1)


def voice_quality(t: Tenant, days: int = 30) -> dict:
    since = (now() - timedelta(days=days)).isoformat(timespec="milliseconds")
    ums = [u for u in t.list("voice_utterance_metrics") if u["at"] >= since]
    sessions = [s for s in t.list("voice_sessions") if s["started_at"] >= since]
    snr = [u["snr_db"] for u in ums if u.get("snr_db") is not None]
    clipped = [u for u in ums if (u.get("clipped_pct") or 0) > 1]
    stops = [u["playback_stop_ms"] for u in ums if u.get("barge_in") and u.get("playback_stop_ms") is not None]
    m = [s.get("metrics") or {} for s in sessions]
    barge = sum(x.get("barge_ins", 0) for x in m)
    acked = sum(x.get("barge_ins_acknowledged", 0) for x in m)
    ack_ms = [x["barge_in_ack_ms_median"] for x in m if x.get("barge_in_ack_ms_median") is not None]

    # session noise level = median SNR of its utterances
    per_session: dict[str, list[float]] = defaultdict(list)
    for u in ums:
        if u.get("snr_db") is not None:
            per_session[u["session_id"]].append(u["snr_db"])
    session_snr = {sid: _pct(v, 0.5) for sid, v in per_session.items()}
    proposals = [p for p in t.list("proposals") if p.get("created_at", "") >= since and p.get("session_id") in session_snr]
    bands = []
    for label, lo, hi in BANDS:
        sids = {sid for sid, v in session_snr.items() if v is not None and lo <= v < hi}
        decided = [p for p in proposals if p["session_id"] in sids and p["status"] != "pending_confirmation"]
        rejected = [p for p in decided if p["status"] == "cancelled"]
        bands.append({"band": label, "utterances": sum(len(per_session[s]) for s in sids), "sessions": len(sids),
                      "readbacks": len(decided), "rejected": len(rejected),
                      "rejected_pct": round(100 * len(rejected) / len(decided)) if decided else None})
    worst = max((b["rejected_pct"] for b in bands if b["rejected_pct"] is not None and b["readbacks"] >= 10), default=None)
    return {
        "period_days": days, "utterances": len(ums), "sessions": len(sessions),
        "snr_db": {"n": len(snr), "median": _pct(snr, 0.5), "p10": _pct(snr, 0.1)},
        "low_snr_share_pct": round(100 * sum(1 for s in snr if s < 5) / len(snr)) if snr else None,
        "clipping_share_pct": round(100 * len(clipped) / len(ums)) if ums else None,
        "barge_in": {"count": barge, "acknowledged": acked, "ack_ms_median": _pct(ack_ms, 0.5), "ack_ms_p95": _pct(ack_ms, 0.95),
                     "playback_stop_ms_median": _pct(stops, 0.5), "playback_stop_ms_max": max(stops) if stops else None,
                     "stale_audio_chunks_dropped": sum(x.get("stale_audio_chunks_dropped", 0) for x in m),
                     "false_triggers_possible": False,
                     "note": "Push-to-talk: only a button press can interrupt the agent, so machine noise cannot trigger a barge-in."},
        "by_noise_band": bands,
        "stop_rule": {"threshold_pct": STOP_RULE_PCT, "worst_band_rejected_pct": worst,
                      "status": "not enough data (needs >= 10 read-backs in a band)" if worst is None
                      else ("breached: tune vocabulary / mic placement" if worst > STOP_RULE_PCT else "within limit")},
    }
