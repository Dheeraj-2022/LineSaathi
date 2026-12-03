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
from app.services.language import (DIGIT_WORDS, LETTER_NAMES, compact_code, compact_spoken_codes, extract_line_number, normalize,
                                   tokenize)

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


NOT_CODE_PREFIX = {"off", "for", "no", "pin", "set", "top", "low", "bay", "day", "ton", "kw", "hp", "bar", "rpm", "mm", "sec", "min", "hrs"}


def fault_code_tokens(text: str) -> list[str]:
    """Fault / alarm codes as manuals print them, rebuilt from how technicians say them.

    "F-A-8-1" / "F A eight one" -> fa81 · "O C 1" -> oc1 · "Err 2" -> err2, err02 · "OV3" -> ov3 · "5-0-9-0" -> 5090.
    Plain 1-2 digit numbers are not codes (they are line numbers or quantities) and are left out.
    """
    toks = tokenize(text)
    out: list[str] = []
    run: list[str] = []

    def unit(tok: str) -> str | None:
        """A spelled single character: a letter, a digit, or a spoken digit / letter name."""
        v = DIGIT_WORDS.get(tok) or LETTER_NAMES.get(tok) or (tok if len(tok) == 1 and tok.isascii() and tok.isalnum() else None)
        return v if v and len(v) == 1 else None

    def flush():
        code = "".join(run)
        if len(run) >= 2 and any(c.isdigit() for c in code) and not code.isdigit() or (code.isdigit() and len(code) >= 3):
            out.append(code)
        run.clear()

    for i, tok in enumerate(toks):
        u = unit(tok)
        if u is not None:
            run.append(u)
            continue
        flush()
        if re.fullmatch(r"[a-z]{1,4}\d{1,4}", tok) or (tok.isdigit() and len(tok) >= 3):
            out.append(tok)  # already written as a code: oc1, err02, ov3, 5090
        nxt = toks[i + 1] if i + 1 < len(toks) else ""
        if re.fullmatch(r"[a-z]{1,3}", tok) and tok not in STOPWORDS | NOT_CODE_PREFIX and re.fullmatch(r"\d{1,3}", nxt):
            out.append(tok + nxt)  # "err 2", "oc 1"
    flush()
    padded = [re.sub(r"^([a-z]+)(\d)$", r"\g<1>0\2", c) for c in out]  # Err2 is printed Err02
    return list(dict.fromkeys(out + [p for p in padded if p not in out]))


def expand_query(text: str) -> list[str]:
    toks = [t for t in tokenize(text) if t not in STOPWORDS and not t.isdigit()]
    out = list(toks)
    for t in toks:
        out.extend(SYNONYMS.get(t, []))
    out.extend(c for c in fault_code_tokens(text) if c not in out)
    return out


# ----------------------------------------------------------------- assets
def spells_code(term: str, codes: set[str]) -> bool:
    """'PR 250', 'PR-250 drive', 'Haas VF': the term contains a machine code (compacted)."""
    ct = compact_code(term)
    return any(c and c in ct for c in codes)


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
    # An alias that is another machine's TYPE word ("lathe", "CNC") does not name one machine any more: once the plant
    # has several CNC machines it only counts as a type match. (Live voice pack: "Haas" was mis-heard in Kannada and
    # Tamil, "CNC" / "lathe" was all that was left, and a work order was opened on the wrong CNC.)
    type_words_of = {a["id"]: {normalize(w) for w in a.get("type_keywords", []) if w} for a in assets}
    all_codes = {compact_code(a["code"]) for a in assets}
    scored: list[tuple[int, dict, list[str]]] = []
    for a in assets:
        why: list[str] = []
        score = 0
        code_c = compact_code(a["code"])
        if code_c and code_c in compact_text:
            score += 100
            why.append(f"code {a['code']}")
        seen_alias: set[str] = set()
        named = False  # the technician named the make or model ("Delta VFD", "ACS880", "BL61"), not just a machine type
        make_words = {w for w in normalize(a.get("make") or "").split() if len(w) >= 3}
        model_c = compact_code(a.get("model") or "")
        for alias in a.get("aliases", []):
            na = normalize(alias)
            if not na or na in seen_alias:  # a native-script alias can normalise to the same words: count it once
                continue
            seen_alias.add(na)
            if any(na in words for oid, words in type_words_of.items() if oid != a["id"]):
                continue  # generic word shared with other machines: scored through type_keywords below
            if re.search(rf"(^|\s){re.escape(na)}(\s|$)", text):
                score += 40 + len(na)
                # "PR 250" / "PR-250 drive" spell a machine code: evidence of the same kind as a code (see _code_only)
                why.append(f"{'code alias' if spells_code(alias, all_codes) else 'alias'} '{alias}'")
                ca = compact_code(na)
                named = named or bool(make_words & set(na.split())) or bool(model_c and len(ca) >= 3 and (ca in model_c or model_c in ca))
        if named:
            score += 25
            why.append("make/model named")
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
    # Only a spoken machine code is decisive. Several alias hits can also add up past 100 (two identical
    # "ABB ACS880" drives on different lines), and that must still be a question, never a guess.
    top_is_code = compact_code(scored[0][1]["code"]) in compact_text
    # A code that contradicts a make/model named in the same words is not decisive: at 0 dB the transcript read
    # "Delta VFD-25 drive" (the recogniser borrowed the code VFD-25 from its vocabulary); Delta names DLT-04.
    rivals = [(s, a, w) for s, a, w in scored[1:] if "make/model named" in w and a["id"] != scored[0][1]["id"]]
    if top_is_code and rivals and "make/model named" not in scored[0][2]:
        return {"status": "ambiguous", "candidates": [card(scored[0][1], scored[0][2])] + [card(a, w) for _, a, w in rivals[:3]],
                "line_hint": line_no, "message": "The machine code and the make/model named do not match. Ask the technician which one."}
    if len(best) > 1 and not (top_is_code and sum(1 for _, a, _ in best if compact_code(a["code"]) in compact_text) == 1):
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
# A technician at a stopped machine needs the remedy, not the parameter list that also mentions the code: when the
# query reports a fault, sections written as cause -> remedy tables are preferred.
FAULT_INTENT = re.compile(r"\b(fault|trip|tripped|alarm|error|err\w*|fail\w*|overload|over.?current|over.?voltage|under.?voltage|"
                          r"overheat\w*|short|leak\w*|band|ruk\w*|stopped|not working|kharab)\b", re.IGNORECASE)
REMEDY_TEXT = re.compile(r"\b(troubleshoot\w*|remed\w*|countermeasure\w*|possible causes?|abnormal causes?|corrective|"
                         r"cause\s*(?:/|and)?\s*(?:remedy|action|solution)|check whether|solution)\b", re.IGNORECASE)
REMEDY_BOOST = 1.6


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
    fault_query = bool(FAULT_INTENT.search(query) or fault_code_tokens(query))
    scored = []
    for c, d in zip(chunks, docs):
        tf = Counter(d)
        s = 0.0
        for t in q:
            if t in tf:
                idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
                s += idf * tf[t] * 2.2 / (tf[t] + 1.2 * (0.25 + 0.75 * len(d) / avgdl))
        if s > 0 and fault_query and REMEDY_TEXT.search(c.get("section", "") + " " + c["content"]):
            s *= REMEDY_BOOST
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
    """Machine names (aliases), part numbers and line names for speech recognition biasing.

    Only words technicians say. The product name used to be first here, and in 5 dB floor noise Gemini Live heard
    "Line 2 press drive" as "LineSaathi press drive" (voice-pack bench, 2 Dec 2026), which corrupts line numbers.
    Asset codes are left out: on the 3 Dec Vertex bench the recogniser wrote "CNC-07" for a spoken "Haas mill" and
    "VFD-25" for "Delta VFD" (6 of 80 runs), filling words it lost with a code from this list, and a work order followed.
    A machine is named by what people call it; a code a technician does say is still matched (letters and digits),
    and in Live mode it is read back before a work order is opened on it (tools.Toolbox.identify_asset).
    """
    terms: list[str] = []
    assets = tenant.list("assets")
    codes = {compact_code(a["code"]) for a in assets}
    for a in assets:
        terms.extend(al for al in a.get("aliases", []) if not spells_code(al, codes))  # "PR 250 drive" is a code too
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
