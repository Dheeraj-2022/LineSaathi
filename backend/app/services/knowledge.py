"""Read-only knowledge services. Everything here is grounded in stored records.

These functions back the agent's read-only tools and the REST API. They never
write. If information is missing they say so explicitly (``found: False``).
"""
from __future__ import annotations

import math
import re
from collections import Counter

from app.core.context import Tenant
from app.core.errors import NotFound
from app.core.util import parse_iso
from app.services.language import (compact_code, compact_spoken_codes, extract_line_number, normalize, tokenize)

# ------------------------------------------------------------------ vocabulary
SYNONYMS = {
    "band": ["stopped", "stop", "breakdown"], "ruk": ["stopped"], "nintide": ["stopped"], "ninnuduchu": ["stopped"],
    "tapak": ["leak", "leakage"], "leakage": ["leak"], "leaking": ["leak"], "rissa": ["leak"], "overheating": ["overheat"],
    "slipping": ["slip"], "stopped": ["stop"], "flowing": ["flow"],
    "garam": ["overheat", "temperature", "hot"], "hot": ["overheat", "temperature"], "awaaz": ["noise", "vibration"],
    "noise": ["vibration", "bearing"], "kampan": ["vibration"], "pressure": ["hydraulic", "pressure"], "drop": ["low", "loss"],
    "dabav": ["pressure"], "slow": ["speed", "low"], "dheere": ["slow", "speed"], "spark": ["electrical"],
    "trip": ["electrical", "overload"], "jam": ["jam", "stuck"], "atak": ["jam", "stuck"], "seal": ["seal", "leak"],
}
STOPWORDS = {"ka", "ke", "ki", "hai", "ho", "gaya", "gayi", "the", "a", "is", "of", "and", "line", "machine", "raha", "rahi",
             "bhi", "mein", "se", "aur", "jaisa", "last", "month", "pichhle", "mahine", "hua", "is", "to", "in", "on", "it"}


def expand_query(text: str) -> list[str]:
    toks = [t for t in tokenize(text) if t not in STOPWORDS and not t.isdigit()]
    out = list(toks)
    for t in toks:
        out.extend(SYNONYMS.get(t, []))
    return out


# ----------------------------------------------------------------- assets
def resolve_asset(tenant: Tenant, spoken: str, line_hint: str | None = None) -> dict:
    """Resolve a spoken machine reference to asset records.

    Returns ``status`` = identified | ambiguous | not_found. Never guesses: ambiguous
    references return every candidate so the technician can choose.
    """
    text = normalize(spoken)
    compact_text = compact_spoken_codes(spoken)
    line_no = (str(line_hint).lower().replace("line", "").strip() if line_hint else None) or extract_line_number(spoken)
    lines = {ln["id"]: ln for ln in tenant.list("lines")}
    assets = tenant.list("assets", [("active", "==", True)])
    scored: list[tuple[int, dict, list[str]]] = []
    for a in assets:
        why: list[str] = []
        score = 0
        code_c = compact_code(a["code"])
        if code_c and code_c in compact_text:
            score += 100
            why.append(f"code {a['code']}")
        for alias in a.get("aliases", []):
            na = normalize(alias)
            if na and re.search(rf"(^|\s){re.escape(na)}(\s|$)", text):
                score += 40 + len(na)
                why.append(f"alias '{alias}'")
        type_words = [normalize(w) for w in a.get("type_keywords", [])]
        if any(w and re.search(rf"(^|\s){re.escape(w)}(\s|$)", text) for w in type_words):
            score += 20
            why.append("machine type")
        line = lines.get(a["line_id"], {})
        line_match = line_no is not None and str(line.get("number")) == str(line_no)
        if line_no is not None:
            if line_match:
                score += 30
                why.append(f"on {line.get('name')}")
            elif score < 100:
                continue  # spoken line contradicts this asset; only an exact code overrides
        if score >= 20 and (score >= 40 or line_match or line_no is None):
            scored.append((score, a, why))
    scored.sort(key=lambda x: -x[0])

    def card(a, why):
        ln = lines.get(a["line_id"], {})
        return {"asset_id": a["id"], "code": a["code"], "name": a["name"], "line": ln.get("name"), "line_id": a["line_id"],
                "factory_id": a["factory_id"], "type": a["type"], "matched_on": why, "status": a.get("status", "running")}

    if not scored:
        return {"status": "not_found", "candidates": [], "line_hint": line_no,
                "message": "No registered machine matches that description. Ask the technician for the machine code or line."}
    top = scored[0][0]
    best = [s for s in scored if s[0] >= top - 5]
    if len(best) > 1 and top < 100:
        return {"status": "ambiguous", "candidates": [card(a, w) for _, a, w in best], "line_hint": line_no,
                "message": "More than one machine matches. Ask the technician which one."}
    s, a, w = scored[0]
    return {"status": "identified", "asset": card(a, w), "candidates": [card(a, w)], "line_hint": line_no}


def get_asset_by_code(tenant: Tenant, code: str) -> dict:
    target = compact_code(code)
    for a in tenant.list("assets"):
        if compact_code(a["code"]) == target:
            return a
    raise NotFound(f"Asset '{code}' is not registered in this organisation")


# ----------------------------------------------------------------- history
def asset_history(tenant: Tenant, asset_id: str, limit: int = 10) -> dict:
    asset = tenant.get("assets", asset_id)
    recs = tenant.list("maintenance_records", [("asset_id", "==", asset_id)], order_by="date", desc=True, limit=limit)
    causes = {c["code"]: c for c in tenant.list("cause_codes")}
    items = [{
        "id": r["id"], "date": r["date"], "symptom": r.get("symptom"), "cause_code": r.get("cause_code"),
        "cause": causes.get(r.get("cause_code"), {}).get("name", r.get("cause_text")), "action": r.get("action"),
        "parts": r.get("parts", []), "technician": r.get("technician_name"), "downtime_minutes": r.get("downtime_minutes"),
        "work_order_number": r.get("work_order_number"), "source": r.get("source"),
    } for r in recs]
    return {"found": bool(items), "asset_code": asset["code"], "asset_name": asset["name"], "records": items,
            "message": None if items else f"No maintenance history is recorded for {asset['code']}."}


def similar_breakdowns(tenant: Tenant, asset: dict, symptoms: str, limit: int = 5) -> list[dict]:
    """Same-type assets (incl. this one) whose past symptoms overlap with the current report."""
    q = set(expand_query(symptoms))
    same_type = {a["id"]: a for a in tenant.list("assets", [("type", "==", asset["type"])])}
    out = []
    for r in tenant.list("maintenance_records"):
        if r["asset_id"] not in same_type:
            continue
        overlap = q & set(expand_query(r.get("symptom", "") + " " + (r.get("cause_text") or "")))
        if overlap:
            out.append({"record_id": r["id"], "asset_code": same_type[r["asset_id"]]["code"], "date": r["date"],
                        "symptom": r.get("symptom"), "cause_code": r.get("cause_code"), "action": r.get("action"),
                        "parts": r.get("parts", []), "overlap": sorted(overlap), "score": len(overlap)})
    out.sort(key=lambda x: x["date"], reverse=True)
    out.sort(key=lambda x: -x["score"])
    return out[:limit]


# ----------------------------------------------------------------- manuals / SOPs (lexical RAG)
SAMPLE_PROVENANCE = "demo_sample"
SAMPLE_WEIGHT = 0.5


def chunk_applies(c: dict, asset: dict) -> bool:
    """Does a manual chunk (or library record) apply to this asset? Most specific tag wins: code > make/model > type."""
    if c.get("asset_codes"):
        return asset["code"] in c["asset_codes"]
    if c.get("model"):
        return compact_code(c["model"]) == compact_code(asset.get("model") or "") and (
            not c.get("make") or compact_code(c["make"]) == compact_code(asset.get("make") or ""))
    if c.get("asset_types"):
        return asset["type"] in c["asset_types"]
    return True


def citation(c: dict) -> str:
    pages = ""
    if c.get("page_start"):
        pages = f", p. {c['page_start']}" if c.get("page_end") in (None, c["page_start"]) else f", pp. {c['page_start']}-{c['page_end']}"
    rev = f" (rev. {c['revision']})" if c.get("revision") else ""
    return f"{c['title']}{rev}{', ' + c['section'] if c.get('section') else ''}{pages}"


def retrievable_chunks(tenant: Tenant, asset: dict | None = None) -> list[dict]:
    """Manual/SOP chunks the agent may cite for this asset.

    * chunks of uploaded documents that are not ``ready`` (ingesting, failed, withdrawn) are excluded;
    * once a real (uploaded) document of a kind covers the asset, demo samples of that kind are dropped.
    """
    not_ready = {d["id"] for d in tenant.list("document_library") if d.get("status") != "ready"}
    chunks = [c for c in tenant.list("manuals") + tenant.list("sops") if c.get("document_id") not in not_ready]
    if asset:
        chunks = [c for c in chunks if chunk_applies(c, asset)]
    real_kinds = {c["doc_type"] for c in chunks if c.get("provenance", SAMPLE_PROVENANCE) != SAMPLE_PROVENANCE}
    return [c for c in chunks if not (c.get("provenance", SAMPLE_PROVENANCE) == SAMPLE_PROVENANCE and c["doc_type"] in real_kinds)]


def search_documents(tenant: Tenant, query: str, asset: dict | None = None, limit: int = 4) -> dict:
    """BM25 over manual and SOP sections that apply to the asset (see ``retrievable_chunks``).

    Every result carries a citation (title, revision, section, pages) and its provenance, so the
    agent can say "OEM manual BP-250 §7.2, p. 45" or that it is only reading demo sample text.
    Production path: swap for Vertex AI RAG Engine behind the same function.
    """
    chunks = retrievable_chunks(tenant, asset)
    q = expand_query(query)
    if not chunks or not q:
        return {"found": False, "results": [], "message": "No manual or SOP content is available for this machine."}
    docs = [tokenize(c["title"] + " " + c.get("section", "") + " " + c["content"]) for c in chunks]
    avgdl = sum(map(len, docs)) / len(docs)
    df = Counter(t for d in docs for t in set(d))
    n = len(docs)
    scored = []
    for c, d in zip(chunks, docs):
        tf = Counter(d)
        s = 0.0
        for t in q:
            if t in tf:
                idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
                s += idf * tf[t] * 2.2 / (tf[t] + 1.2 * (0.25 + 0.75 * len(d) / avgdl))
        if s > 0:
            if c.get("provenance", SAMPLE_PROVENANCE) == SAMPLE_PROVENANCE:
                s *= SAMPLE_WEIGHT  # the plant's own documents outrank demo samples
            scored.append((s, c))
    scored.sort(key=lambda x: -x[0])
    results = [{"id": c["id"], "doc_type": c["doc_type"], "title": c["title"], "section": c.get("section"),
                "content": c["content"], "safety": c.get("safety", False), "score": round(s, 2),
                "provenance": c.get("provenance", SAMPLE_PROVENANCE), "sample": c.get("provenance", SAMPLE_PROVENANCE) == SAMPLE_PROVENANCE,
                "page_start": c.get("page_start"), "page_end": c.get("page_end"), "document_id": c.get("document_id"),
                "citation": citation(c)} for s, c in scored[:limit]]
    return {"found": bool(results), "results": results,
            "only_samples": bool(results) and all(r["sample"] for r in results),
            "message": None if results else "The manuals and SOPs do not cover this symptom."}


# ----------------------------------------------------------------- diagnosis grounding
def diagnosis_candidates(tenant: Tenant, asset: dict, symptoms: str) -> dict:
    """Rank cause codes for this asset using history + the manual's troubleshooting map.

    This is evidence for the model (and the offline agent); the final diagnosis
    is still validated by the write gate.
    """
    q = set(expand_query(symptoms))
    causes = [c for c in tenant.list("cause_codes") if not c.get("asset_types") or asset["type"] in c["asset_types"]]
    history = tenant.list("maintenance_records", [("asset_id", "==", asset["id"])])
    out = []
    for c in causes:
        # a symptom phrase matches only when all of its words (or their synonyms) were reported
        kw_hits = set()
        for k in c.get("symptom_keywords", []):
            words = [w for w in tokenize(k) if w not in STOPWORDS]
            if words and all(w in q or any(s in q for s in SYNONYMS.get(w, [])) for w in words):
                kw_hits.add(k)
        past = [h for h in history if h.get("cause_code") == c["code"]]
        past_similar = [h for h in past if len(q & set(expand_query(h.get("symptom", "")))) >= 2]
        score = 10 * len(kw_hits) + 15 * len(past_similar) + 3 * len(past)
        if score <= 0:
            continue
        parts = []
        for h in sorted(past, key=lambda h: h["date"], reverse=True):
            for p in h.get("parts", []):
                if p["part_number"] not in [x["part_number"] for x in parts]:
                    parts.append({"part_number": p["part_number"], "quantity": p.get("quantity", 1), "source": f"history {h['date'][:10]}"})
        if not parts:
            for pn in asset.get("compatible_parts", []):
                part = tenant.first("spare_parts", [("part_number", "==", pn)])
                if part and part.get("category") in c.get("part_categories", []):
                    parts.append({"part_number": pn, "quantity": 1, "source": "asset bill of materials"})
        last = max(past, key=lambda h: h["date"]) if past else None
        out.append({"cause_code": c["code"], "cause": c["name"], "recommended_action": c.get("recommended_action"),
                    "score": score, "keyword_hits": sorted(kw_hits), "past_occurrences": len(past),
                    "last_occurrence": last["date"][:10] if last else None, "parts": parts,
                    "safety": c.get("safety_note")})
    out.sort(key=lambda x: -x["score"])
    total = sum(x["score"] for x in out) or 1
    for x in out:
        x["confidence"] = round(x["score"] / total, 2)
    return {"found": bool(out), "candidates": out[:3],
            "message": None if out else "No cause code matches these symptoms; ask the technician for more detail or escalate."}


# ----------------------------------------------------------------- parts & inventory
def find_part(tenant: Tenant, part_number_or_speech: str) -> dict | None:
    target = compact_spoken_codes(part_number_or_speech)
    parts = tenant.list("spare_parts")
    for p in parts:
        if compact_code(p["part_number"]) == compact_code(part_number_or_speech):
            return p
    # longest code contained in the spoken text wins
    hits = [p for p in parts if compact_code(p["part_number"]) in target]
    hits.sort(key=lambda p: -len(p["part_number"]))
    return hits[0] if hits else None


def extract_part_numbers(tenant: Tenant, spoken: str) -> list[str]:
    target = compact_spoken_codes(spoken)
    found = [p["part_number"] for p in tenant.list("spare_parts") if compact_code(p["part_number"]) in target]
    # drop codes that are substrings of a longer captured code
    return [c for c in found if not any(c != o and compact_code(c) in compact_code(o) for o in found)]


def inventory_status(tenant: Tenant, part_number: str, required_qty: float = 1) -> dict:
    part = find_part(tenant, part_number)
    if not part:
        return {"found": False, "part_number": part_number, "message": f"Part '{part_number}' is not in the spare-parts catalogue."}
    rows = tenant.list("inventory", [("part_number", "==", part["part_number"])])
    locs = []
    total_avail = 0.0
    for r in rows:
        avail = max(0.0, float(r["on_hand"]) - float(r.get("reserved", 0)))
        if r.get("mismatch_flag") and r.get("physical_count") is not None:
            avail = max(0.0, min(avail, float(r["physical_count"]) - float(r.get("reserved", 0))))
        total_avail += avail
        days = None
        if r.get("last_counted_at"):
            from app.core.util import now
            days = (now() - parse_iso(r["last_counted_at"])).days
        locs.append({"inventory_id": r["id"], "location": r["location"], "on_hand": r["on_hand"], "reserved": r.get("reserved", 0),
                     "available": avail, "last_counted_at": r.get("last_counted_at"), "days_since_count": days,
                     "mismatch_flag": r.get("mismatch_flag", False), "physical_count": r.get("physical_count")})
    suppliers = sorted(part.get("suppliers", []), key=lambda s: (s.get("lead_time_days", 99), s["price"]))
    return {"found": True, "part_number": part["part_number"], "part_name": part["name"], "unit": part.get("unit", "nos"),
            "required_quantity": required_qty, "available": total_avail, "sufficient": total_avail >= required_qty,
            "locations": locs, "suppliers": suppliers,
            "message": None if rows else f"{part['part_number']} has no stock record in any store."}


def custom_vocabulary(tenant: Tenant, max_terms: int = 120) -> list[str]:
    """Asset aliases, machine codes and part numbers for speech recognition biasing."""
    terms: list[str] = ["LineSaathi"]
    for a in tenant.list("assets"):
        terms.append(a["code"])
        terms.extend(a.get("aliases", []))
    for p in tenant.list("spare_parts"):
        terms.extend([p["part_number"], p["name"]])
    for ln in tenant.list("lines"):
        terms.append(ln["name"])
    seen, out = set(), []
    for t in terms:
        if t and t.lower() not in seen:
            seen.add(t.lower())
            out.append(t)
    return out[:max_terms]
