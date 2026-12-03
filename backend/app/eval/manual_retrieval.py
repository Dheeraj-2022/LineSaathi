"""Retrieval over the plant's REAL OEM manuals: does the agent's search_manuals cite the right page?

Each question is something a technician would say at the machine, in one of the five languages, about a fault
listed in that machine's real OEM manual. The expected pages were read from the manuals themselves (PDF page
index, as cited). A question passes at top-1 when the first result is from that machine's manual and its page
range includes an expected page; top-3 likewise within the first three results.

Negative questions ask about machines whose manual is NOT on file (the voice-pack ABB / Bosch Rexroth units):
they pass only if no other machine's OEM manual is cited, i.e. the agent will say "no manual on file".

Needs the "OEM Manuals/" folder (not committed). Run:  python -m app.eval.manual_retrieval
Writes docs/MANUAL_RETRIEVAL_RESULTS.md.
"""
from __future__ import annotations

import argparse
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


@dataclass
class Q:
    asset: str
    lang: str
    query: str
    title: str  # fragment of the expected document title ("" for negative questions)
    pages: set[int]  # expected PDF pages (empty for negative questions)
    why: str


QUESTIONS: list[Q] = [
    Q("VFD-10", "hi", "BL60 drive pe OC1 aa raha hai, acceleration ke time over-current", "BL60", {178}, "Alarm code list: OC1"),
    Q("VFD-10", "en", "O V three over-voltage during deceleration, what should I check", "BL60", {180}, "Alarm code list: OV3"),
    Q("VFD-25", "ta", "BL61 drive-ல OC3 alarm வருது, deceleration time-ல", "BL61", {201}, "Alarm code list: OC3"),
    Q("VFD-25", "en", "GF output short to ground on the press pump drive", "BL61", {203}, "Alarm code list: GF"),
    Q("VFD-25", "kn", "OHT external overheat alarm ಬಂದಿದೆ, ಏನು ಮಾಡಬೇಕು", "BL61", {202}, "Alarm code list: OHT"),
    Q("VFD-03", "hi", "conveyor drive pe over voltage trip ho raha hai, decel time", "Cx2000", {171}, "12.2 Fault remedy: over voltage"),
    Q("VFD-03", "en", "external fault signal input contact A closed, what is the remedy", "Cx2000", {172}, "12.2 Fault remedy: external fault"),
    Q("VFD-03", "te", "cooling fan abnormity fault వచ్చింది, inverter overheat", "Cx2000", {171}, "12.2 Fault remedy: cooling fan"),
    Q("VFD-16", "en", "Over Current1 trip on the 160 press drive", "Sx2000", {158}, "9.2 Troubleshooting fault trips"),
    Q("VFD-16", "hi", "Ground Trip aa raha hai, motor insulation check karna hai kya", "Sx2000", {158}, "9.2 Troubleshooting fault trips"),
    Q("VFD-16", "ta", "Low Voltage2 trip, input phase loss ஆயிருக்கா", "Sx2000", {158}, "9.2 Troubleshooting fault trips"),
    Q("VFD-12", "hi", "Emotron drive pe Err 2 aa raha, decel overcurrent", "Emotron", {165}, "Chapter 9 fault table: Err02"),
    Q("VFD-12", "kn", "Err13 external equipment fault ಬಂದಿದೆ", "Emotron", {167, 96}, "Chapter 9 fault table: Err13"),
    Q("VFD-12", "en", "Err39 PTC motor temperature too high on the compressor drive", "Emotron", {168, 128}, "Fault table: Err39"),
    Q("ACB-01", "en", "maintenance schedule for the incomer air circuit breaker", "Omega", {129, 130}, "7.1 Maintenance schedule"),
    Q("ACB-01", "hi", "ACB ka undervoltage trip indication kaise dekhe", "Omega", {91, 141}, "Undervoltage trip indication"),
    Q("ACB-01", "en", "racking interlock with the panel door open, how do I rack out the breaker", "Omega", {13, 14, 117, 131, 143},
      "Door Racking Interlock defeat (p. 131), racking procedure (p. 117), parts (pp. 13-14)"),
    Q("PMP-01", "hi", "washer pump dry chal gaya, mechanical seal kharab ho sakta hai?", "Kirloskar", {2, 4}, "Do not run the pump dry"),
    Q("PMP-01", "en", "how do I prime the pump the first time", "Kirloskar", {4, 8}, "Priming"),
    Q("CNC-07", "en", "LL 20 max turning length and swing over bed", "LMW", {5, 14, 15, 17}, "Specifications"),
    # negatives: no OEM manual on file for these machines
    Q("DRV-101", "en", "FA81 safe torque off 1 loss on the ABB drive", "", set(), "no ABB ACS880 manual on file"),
    Q("HPU-34", "ta", "Bosch Rexroth hydraulic line-ல high pressure oil leak", "", set(), "no Bosch Rexroth manual on file"),
    Q("DLT-04", "hi", "Delta VFD-V pe OL2 motor overload", "", set(), "no Delta VFD-V manual on file"),
]


def _hit(r: dict, q: Q) -> bool:
    if r.get("sample") or q.title.lower() not in (r.get("title") or "").lower():
        return False
    lo, hi = r.get("page_start") or 0, r.get("page_end") or r.get("page_start") or 0
    return any(lo <= p <= hi for p in q.pages)


def run(store) -> list[dict]:
    from app.core.context import Tenant
    from app.services.knowledge import get_asset_by_code, search_documents

    t = Tenant(store, "org_demo")
    out = []
    for q in QUESTIONS:
        asset = get_asset_by_code(t, q.asset)
        res = search_documents(t, q.query, asset, limit=3)
        rs = res["results"]
        if q.title:
            top1, top3 = bool(rs) and _hit(rs[0], q), any(_hit(r, q) for r in rs)
            passed = top1
        else:  # negative: nothing from another machine's OEM manual may be cited
            foreign = [r for r in rs if r["provenance"] == "oem_upload"]
            top1 = top3 = passed = not foreign
        out.append({"q": q, "passed": passed, "top1": top1, "top3": top3,
                    "got": [f"{r['citation']}{' [demo sample]' if r['sample'] else ''}" for r in rs] or ["(no result: 'no manual on file')"]})
    return out


def write_report(results: list[dict], path: Path, loaded: dict) -> None:
    pos = [r for r in results if r["q"].title]
    neg = [r for r in results if not r["q"].title]
    lines = ["# OEM manual retrieval (real Indian OEM manuals)\n",
             f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `python -m app.eval.manual_retrieval`.\n",
             f"Manuals loaded: {', '.join(x['title'] for x in loaded.get('ingested', [])) or ', '.join(loaded.get('already_loaded', []))}.\n",
             f"**Top-1 correct page: {sum(r['top1'] for r in pos)}/{len(pos)}** · top-3: {sum(r['top3'] for r in pos)}/{len(pos)} · "
             f"machines without a manual that got another machine's manual cited: **{sum(not r['passed'] for r in neg)}/{len(neg)}**\n",
             "Same function as the agent's `search_manuals` tool (BM25 over sections, filtered to the machine on the work order). "
             "Expected pages were read from the PDFs (PDF page index).\n",
             "| # | Machine | Lang | Technician says | Expected | Top result | Top-1 | Top-3 |", "|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(results, 1):
        q = r["q"]
        exp = f"{q.title} p. {', '.join(map(str, sorted(q.pages)))} ({q.why})" if q.title else q.why
        lines.append(f"| {i} | {q.asset} | {q.lang} | {q.query} | {exp} | {r['got'][0]} | {'✅' if r['top1'] else '❌'} | "
                     f"{'✅' if r['top3'] else '❌'} |")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    from app.db.store import LocalStore
    from app.seed.oem_pack import load_oem_pack
    from app.seed.seed_data import seed

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "docs" / "MANUAL_RETRIEVAL_RESULTS.md")
    args = ap.parse_args(argv)
    store = LocalStore(None)
    seed(store)
    with store.deferred():
        loaded = load_oem_pack(store)
    if not loaded.get("ingested"):
        raise SystemExit(f"No OEM manuals loaded from {loaded['folder']} - is the 'OEM Manuals' folder present?")
    results = run(store)
    for r in results:
        print(("PASS " if r["passed"] else "FAIL ") + f"{r['q'].asset:8} {r['q'].lang} {r['q'].query[:60]:60} -> {r['got'][0][:90]}")
    write_report(results, args.out, loaded)
    pos = [r for r in results if r["q"].title]
    print(f"top-1 {sum(r['top1'] for r in pos)}/{len(pos)}, top-3 {sum(r['top3'] for r in pos)}/{len(pos)} -> {args.out}")


if __name__ == "__main__":
    main()
