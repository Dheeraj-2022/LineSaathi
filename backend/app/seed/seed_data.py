"""Demonstration seed data (Demo Auto Components Plant, Hosur).

These are demo records, not business rules: limits, prices and stock all live
in the database and are editable by the plant administrator.
Run: python -m app.seed.seed_data --reset
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone

from app.core.security import hash_password
from app.core.util import now
from app.db.store import DocumentStore
from app.services.admin import INTEGRATION_KINDS, default_settings

DEMO_PASSWORD = "LineSaathi@2026"
ORG = "org_demo"
OTHER_ORG = "org_shakti"


def _iso(y: int, m: int, d: int, hh: int = 10, mm: int = 0) -> str:
    return datetime(y, m, d, hh, mm, tzinfo=timezone.utc).isoformat(timespec="milliseconds")


def _ago(days: float) -> str:
    return (now() - timedelta(days=days)).isoformat(timespec="milliseconds")


DEMO_USERS = [
    # id, name, email, role, lines, language, limit
    ("usr_ravi", "Ravi Kumar", "ravi@demo.linesaathi.in", "technician", ["line_3", "line_4"], "hi", None),
    ("usr_lakshmi", "Lakshmi Narayanan", "lakshmi@demo.linesaathi.in", "technician", ["line_1", "line_2"], "ta", None),
    ("usr_manjunath", "Manjunath Gowda", "manjunath@demo.linesaathi.in", "technician", ["line_2", "line_3"], "kn", None),
    ("usr_suresh", "Suresh Patil", "suresh@demo.linesaathi.in", "supervisor", ["line_3", "line_4"], "hi", None),
    ("usr_kavya", "Kavya Rao", "kavya@demo.linesaathi.in", "supervisor", ["line_1", "line_2"], "kn", None),
    ("usr_anand", "Anand Kulkarni", "anand@demo.linesaathi.in", "maintenance_head", [], "en", None),
    ("usr_priya", "Priya Sharma", "admin@demo.linesaathi.in", "plant_admin", [], "en", None),
]

LINES = [("line_1", "Line 1", "1", "Machining"), ("line_2", "Line 2", "2", "Assembly"),
         ("line_3", "Line 3", "3", "Press shop"), ("line_4", "Line 4", "4", "Welding & utilities")]

ASSETS = [
    dict(id="ast_pr250", code="PR-250", name="Hydraulic Press 250T", type="hydraulic_press", line_id="line_3",
         make="Bharat Presses", model="BP-250", criticality="high", type_keywords=["press", "hydraulic press"],
         aliases=["bada press", "big press", "250 ton press", "main press", "PR 250", "dodda press", "periya press",
                  "pedda press", "बड़ा प्रेस", "ದೊಡ್ಡ ಪ್ರೆಸ್", "பெரிய பிரஸ்", "పెద్ద ప్రెస్"],
         compatible_parts=["SK-250", "HF-10", "PV-25", "HO-68"]),
    dict(id="ast_pr160", code="PR-160", name="Hydraulic Press 160T", type="hydraulic_press", line_id="line_1",
         make="Bharat Presses", model="BP-160", criticality="medium", type_keywords=["press", "hydraulic press"],
         aliases=["chhota press", "small press", "160 ton press", "PR 160", "chinna press", "sanna press", "చిన్న ప్రెస్"],
         compatible_parts=["SK-160", "HF-10", "HO-68"]),
    dict(id="ast_pp100", code="PP-100", name="Mechanical Power Press 100T", type="mechanical_press", line_id="line_2",
         make="Kirloskar", model="KMP-100", criticality="medium", type_keywords=["press", "power press"],
         aliases=["power press", "mechanical press", "PP 100"], compatible_parts=["CL-100", "BRG-6205"]),
    dict(id="ast_cnc07", code="CNC-07", name="CNC Turning Centre", type="cnc_lathe", line_id="line_1",
         make="Ace Micromatic", model="LT-2", criticality="high", type_keywords=["lathe", "cnc", "turning"],
         aliases=["lathe", "CNC", "turning machine", "CNC 7", "सीएनसी"], compatible_parts=["CP-07", "BRG-6205"]),
    dict(id="ast_cv03", code="CV-03", name="Press Shop Transfer Conveyor", type="conveyor", line_id="line_3",
         make="Elecon", model="BC-30", criticality="medium", type_keywords=["conveyor", "belt"],
         aliases=["conveyor", "belt conveyor", "transfer conveyor", "कन्वेयर"], compatible_parts=["BLT-C30", "BRG-6205", "GM-03"]),
    dict(id="ast_ac12", code="AC-12", name="Screw Air Compressor 37 kW", type="air_compressor", line_id="line_4",
         make="Elgi", model="EG-37", criticality="high", type_keywords=["compressor"],
         aliases=["compressor", "air compressor", "कंप्रेसर"], compatible_parts=["AF-12", "BLT-B52"]),
    dict(id="ast_wr05", code="WR-05", name="MIG Welding Robot", type="welding_robot", line_id="line_4",
         make="Fanuc", model="ARC Mate 100", criticality="medium", type_keywords=["robot", "welding"],
         aliases=["welding robot", "robot", "MIG robot"], compatible_parts=["WT-05"]),
]

PARTS = [
    ("SK-250", "Hydraulic seal kit (BP-250 main cylinder)", "seal_kit",
     [("Hosur Hydraulics (local dealer)", 18000, 1, "local_dealer"), ("Bharat Presses OEM", 14500, 10, "oem")]),
    ("SK-160", "Hydraulic seal kit (BP-160)", "seal_kit", [("Hosur Hydraulics (local dealer)", 12000, 1, "local_dealer")]),
    ("HF-10", "Hydraulic return-line filter 10 µm", "filter", [("Hosur Hydraulics (local dealer)", 2400, 1, "local_dealer")]),
    ("PV-25", "Pressure relief valve 250 bar", "valve", [("Bharat Presses OEM", 7800, 5, "oem")]),
    ("HO-68", "Hydraulic oil ISO VG 68 (20 L)", "oil", [("Servo Lubes distributor", 4200, 1, "local_dealer")]),
    ("CL-100", "Clutch plate (KMP-100)", "clutch", [("Kirloskar OEM", 8800, 7, "oem")]),
    ("BRG-6205", "Deep-groove ball bearing 6205-2RS", "bearing", [("SKF authorised dealer", 450, 1, "local_dealer")]),
    ("BLT-C30", "Conveyor belt 300 mm (BC-30)", "belt", [("Elecon OEM", 9500, 6, "oem")]),
    ("GM-03", "Conveyor gear motor 1.5 kW", "motor", [("Elecon OEM", 22000, 12, "oem"), ("Hosur Electricals (local dealer)", 26500, 2, "local_dealer")]),
    ("AF-12", "Compressor air filter element", "filter", [("Elgi service centre", 1100, 1, "local_dealer")]),
    ("BLT-B52", "V-belt B52", "belt", [("Hosur Electricals (local dealer)", 650, 1, "local_dealer")]),
    ("CP-07", "Coolant pump 0.37 kW", "pump", [("Ace Micromatic OEM", 6500, 4, "oem")]),
    ("WT-05", "MIG contact tips (pack of 25)", "consumable", [("Fanuc service", 1800, 2, "oem")]),
]

# part, location, on_hand, reorder, last counted (days ago)
INVENTORY = [
    ("SK-250", "Main Stores · Bin B-14", 0, 1, 27), ("SK-160", "Main Stores · Bin B-15", 1, 1, 27),
    ("HF-10", "Main Stores · Bin B-02", 4, 2, 27), ("PV-25", "Main Stores · Bin B-21", 1, 1, 27),
    ("HO-68", "Lube Room · Rack 1", 6, 4, 9), ("CL-100", "Main Stores · Bin C-03", 1, 1, 40),
    ("BRG-6205", "Main Stores · Bin A-07", 12, 6, 12), ("BLT-C30", "Main Stores · Rack R-2", 1, 1, 40),
    ("GM-03", "Main Stores · Rack R-4", 0, 1, 40), ("AF-12", "Utility Store · Shelf 3", 3, 2, 9),
    ("BLT-B52", "Utility Store · Shelf 4", 5, 2, 9), ("CP-07", "Main Stores · Bin C-11", 0, 1, 27),
    ("WT-05", "Welding crib", 10, 4, 5),
]

CAUSES = [
    ("HYD-SEAL-LEAK", "Hydraulic seal leak", "Hydraulic", ["hydraulic_press"],
     ["pressure drop", "pressure loss", "oil leak", "seal", "ram slow under load", "oil seepage"],
     "Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air", ["seal_kit"],
     "Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01)."),
    ("HYD-FILTER-CLOG", "Clogged hydraulic filter", "Hydraulic", ["hydraulic_press"],
     ["slow stroke", "overheat", "filter alarm", "pump noise"], "Replace return-line filter and check oil cleanliness", ["filter"],
     "Stop the pump and depressurise before changing the filter."),
    ("HYD-RELIEF-VALVE", "Pressure relief valve malfunction", "Hydraulic", ["hydraulic_press"],
     ["pressure fluctuation", "no pressure build up", "valve chatter"], "Inspect / reset relief valve; replace if setting will not hold", ["valve"],
     "Never adjust relief valve above nameplate pressure."),
    ("HYD-OIL-LOW", "Low hydraulic oil level", "Hydraulic", ["hydraulic_press"], ["low oil", "pump noise", "aeration"],
     "Top up ISO VG 68 oil and locate leak", ["oil"], None),
    ("MECH-CLUTCH", "Clutch wear", "Mechanical", ["mechanical_press"], ["clutch slip", "overrun", "brake noise"],
     "Replace clutch plate and adjust brake", ["clutch"], "Block the ram before working under the slide."),
    ("BRG-WEAR", "Bearing wear", "Mechanical", ["cnc_lathe", "conveyor", "mechanical_press"], ["noise", "vibration", "bearing heat"],
     "Replace bearing and check alignment / lubrication", ["bearing"], None),
    ("BELT-WEAR", "Belt worn or slipping", "Mechanical", ["conveyor", "air_compressor"], ["belt slip", "belt noise", "jam", "stopped"],
     "Replace belt and re-tension", ["belt"], "Isolate the drive before touching the belt."),
    ("MOTOR-OVERLOAD", "Motor overload trip", "Electrical", ["conveyor", "air_compressor", "cnc_lathe"],
     ["trip", "overheat", "motor hot", "breaker"], "Check load, reset overload, inspect motor windings", ["motor"],
     "Only a licensed electrician may open the motor terminal box."),
    ("COOLANT-PUMP", "Coolant pump failure", "Mechanical", ["cnc_lathe"], ["coolant", "overheat", "no coolant flow"],
     "Replace coolant pump", ["pump"], None),
    ("AIR-FILTER-CLOG", "Clogged air filter", "Pneumatic", ["air_compressor"], ["low air pressure", "slow", "filter"],
     "Replace air filter element", ["filter"], None),
    ("WELD-TIP-WEAR", "Worn contact tip", "Consumable", ["welding_robot"], ["spatter", "weld quality", "arc unstable", "tip"],
     "Replace contact tip and clean nozzle", ["consumable"], "Robot must be in T1 / teach mode with gate interlock active."),
    ("ELEC-FAULT", "Electrical fault", "Electrical", [], ["spark", "trip", "power", "electrical smell"],
     "Isolate and call electrical maintenance", [], "Electrical isolation by authorised person only."),
]

HISTORY = [
    ("ast_pr250", _iso(2026, 10, 14, 17, 10), "Pressure drop, ram slow under load, oil seepage at cylinder gland", "HYD-SEAL-LEAK",
     "Replaced seal kit SK-250, topped up oil, bled air", [("SK-250", 1)], "Ravi Kumar", 165, "WO-1027"),
    ("ast_pr250", _iso(2026, 7, 22, 9, 30), "Hydraulic oil overheating, slow stroke", "HYD-FILTER-CLOG",
     "Replaced return filter HF-10", [("HF-10", 1)], "Manjunath Gowda", 70, "WO-0988"),
    ("ast_pr250", _iso(2026, 3, 3, 14, 0), "Pressure drop under load", "HYD-SEAL-LEAK", "Replaced seal kit SK-250",
     [("SK-250", 1)], "Ravi Kumar", 190, "WO-0912"),
    ("ast_pr160", _iso(2026, 9, 10, 11, 0), "Pressure fluctuation during stroke", "HYD-RELIEF-VALVE", "Cleaned and reset relief valve",
     [], "Lakshmi Narayanan", 55, "WO-1011"),
    ("ast_cv03", _iso(2026, 11, 5, 8, 15), "Belt slipping, conveyor stopped", "BELT-WEAR", "Replaced conveyor belt BLT-C30",
     [("BLT-C30", 1)], "Ravi Kumar", 95, "WO-1036"),
    ("ast_cv03", _iso(2026, 10, 1, 16, 40), "Loud noise and vibration at tail pulley", "BRG-WEAR", "Replaced 2 bearings",
     [("BRG-6205", 2)], "Manjunath Gowda", 60, "WO-1019"),
    ("ast_cnc07", _iso(2026, 10, 20, 13, 0), "Coolant not flowing, tool overheating", "COOLANT-PUMP", "Replaced coolant pump CP-07",
     [("CP-07", 1)], "Lakshmi Narayanan", 240, "WO-1030"),
    ("ast_ac12", _iso(2026, 11, 15, 7, 0), "Low air pressure on line 4", "AIR-FILTER-CLOG", "Replaced air filter AF-12",
     [("AF-12", 1)], "Ravi Kumar", 30, "WO-1039"),
    ("ast_wr05", _iso(2026, 11, 20, 19, 0), "Arc unstable, heavy spatter", "WELD-TIP-WEAR", "Replaced contact tip",
     [("WT-05", 1)], "Ravi Kumar", 20, "WO-1040"),
]

MANUALS = [
    ("man_bp250_72", "manual", "Bharat Presses BP-250 O&M Manual", "§7.2 Troubleshooting - loss of pressure", ["hydraulic_press"], ["PR-250"],
     "If system pressure falls below 180 bar or the ram slows under load, the most common cause is worn main-cylinder piston or rod "
     "seals causing internal bypass. Look for oil seepage at the cylinder gland. Remedy: replace seal kit SK-250. Other causes, in "
     "order: clogged return filter HF-10 (check the filter indicator), relief valve PV-25 set too low or stuck open, low oil level.", False),
    ("man_bp250_74", "manual", "Bharat Presses BP-250 O&M Manual", "§7.4 Main cylinder seal replacement", ["hydraulic_press"], ["PR-250"],
     "1. Lower the ram onto blocks. 2. Apply LOTO and bleed the accumulator to 0 bar. 3. Remove gland bolts and extract the gland. "
     "4. Replace all seals from kit SK-250, lubricating with clean ISO VG 68 oil. 5. Inspect the rod for scoring (>0.05 mm needs "
     "re-chroming). 6. Refit, torque gland bolts to 210 Nm, refill oil, bleed air and run 10 idle strokes before production. "
     "Typical duration: 2 to 2.5 hours.", False),
    ("man_bp250_73", "manual", "Bharat Presses BP-250 O&M Manual", "§7.3 Hydraulic oil overheating", ["hydraulic_press"], ["PR-250"],
     "Oil temperature above 60 °C indicates a clogged return filter, low oil level or a relief valve continuously dumping. Replace HF-10 "
     "and verify oil level.", False),
    ("man_bp_51", "manual", "Bharat Presses hydraulic press manual", "§5.1 Hydraulic oil specification", ["hydraulic_press"], [],
     "Use ISO VG 68 anti-wear hydraulic oil (HO-68). Change every 4000 hours. Never mix grades.", False),
    ("man_bc30_4", "manual", "Elecon BC-30 Conveyor Manual", "§4 Belt tracking and slip", ["conveyor"], [],
     "Belt slip is caused by low tension, a worn belt or a glazed drive pulley. Check tension; replace belt BLT-C30 if cracked.", False),
    ("man_lt2_9", "manual", "Ace Micromatic LT-2 Manual", "§9 Coolant system", ["cnc_lathe"], [],
     "No coolant flow with the pump running indicates a failed pump CP-07 or a blocked strainer. Clean the strainer first.", False),
    ("man_eg37_6", "manual", "Elgi EG-37 Compressor Manual", "§6 Low delivery pressure", ["air_compressor"], [],
     "Low delivery pressure is usually caused by a clogged air filter (AF-12) or a slipping V-belt (BLT-B52).", False),
]

SOPS = [
    ("sop_loto_01", "sop", "SOP-LOTO-01 Lockout / Tagout for hydraulic presses", "Safety", ["hydraulic_press", "mechanical_press"], [],
     "Before any hydraulic work: stop the press, lower the ram onto safety blocks, isolate the main power and lock it, bleed the "
     "accumulator to 0 bar and verify with the gauge, hang a personal tag. Never work under an unsupported ram.", True),
    ("sop_hyd_03", "sop", "SOP-HYD-03 Hydraulic seal replacement", "Maintenance", ["hydraulic_press"], [],
     "Use only the OEM-specified seal kit for the press model. Record the kit batch number on the work order. After replacement run "
     "10 idle strokes and check for leaks at full pressure before handing back to production.", False),
    ("sop_store_02", "sop", "SOP-STORES-02 Emergency local purchase", "Stores", [], [],
     "When a breakdown spare is out of stock, a local purchase may be raised against the work order. Amounts above the supervisor "
     "limit need maintenance head approval. Stores must recount the bin within 24 hours whenever a mismatch is reported.", False),
    ("sop_restart_01", "sop", "SOP-PROD-01 Handover to production after repair", "Production", [], [],
     "The technician confirms the machine has restarted and produced a good first part. The supervisor is informed and the work "
     "order is closed with cause, action and parts consumed.", False),
]


def seed(store: DocumentStore, *, reset: bool = False) -> dict:
    if hasattr(store, "deferred"):  # local store: one file write instead of one per document
        with store.deferred():
            return _seed(store, reset=reset)
    return _seed(store, reset=reset)


def _seed(store: DocumentStore, *, reset: bool = False) -> dict:
    if reset and hasattr(store, "reset"):
        store.reset()
    if not store.is_empty() and not reset:
        return {"seeded": False}
    ts = now().isoformat(timespec="milliseconds")
    pw = hash_password(DEMO_PASSWORD)
    created_at = _iso(2026, 1, 5)

    def put(coll: str, doc_id: str, data: dict):
        store.set(coll, doc_id, {**data, "id": doc_id})

    # ---- organisations
    # demo_data: every record in this org is illustrative. The UI labels it, and analytics never presents it as plant evidence.
    put("organizations", ORG, {"name": "Demo Auto Components Pvt Ltd", "created_at": created_at, "settings": default_settings(),
                               "onboarding_complete": True, "demo_data": True})
    put("factories", "fac_hosur", {"org_id": ORG, "name": "Demo Auto Components Plant", "location": "SIPCOT, Hosur, Tamil Nadu",
                                    "timezone": "Asia/Kolkata", "created_at": created_at})
    for lid, name, num, area in LINES:
        put("lines", lid, {"org_id": ORG, "factory_id": "fac_hosur", "name": name, "number": num, "area": area, "created_at": created_at})
    for uid, name, email, role, lines, lang, limit in DEMO_USERS:
        put("users", uid, {"org_id": ORG, "name": name, "email": email, "role": role, "line_ids": lines, "factory_id": "fac_hosur",
                           "preferred_language": lang, "approval_limit": limit, "password_hash": pw, "active": True, "created_at": created_at})
    for a in ASSETS:
        a = dict(a)
        aid = a.pop("id")
        put("assets", aid, {**a, "org_id": ORG, "factory_id": "fac_hosur", "status": "running", "active": True, "created_at": created_at})
    for pn, name, cat, sups in PARTS:
        put("spare_parts", f"prt_{pn.lower().replace('-', '')}", {
            "org_id": ORG, "part_number": pn, "name": name, "category": cat, "unit": "nos", "created_at": created_at,
            "suppliers": [{"name": s, "price": p, "lead_time_days": lt, "type": ty} for s, p, lt, ty in sups]})
    for pn, loc, qty, reorder, counted in INVENTORY:
        put("inventory", f"inv_{pn.lower().replace('-', '')}", {
            "org_id": ORG, "part_number": pn, "location": loc, "on_hand": float(qty), "reserved": 0.0, "reorder_level": float(reorder),
            "last_counted_at": _ago(counted), "last_counted_by": "Stores", "mismatch_flag": False, "physical_count": None})
    cats = sorted({c[2] for c in CAUSES})
    for c in cats:
        put("failure_categories", f"fc_{c.lower()}", {"org_id": ORG, "code": c.upper(), "name": c})
    for code, name, cat, types, kws, action, pcats, safety in CAUSES:
        put("cause_codes", f"cc_{code.lower()}", {"org_id": ORG, "code": code, "name": name, "category": cat, "asset_types": types,
                                                   "symptom_keywords": kws, "recommended_action": action, "part_categories": pcats,
                                                   "safety_note": safety})
    for i, (aid, date, symptom, cc, action, parts, tech, down, won) in enumerate(HISTORY):
        cause_name = next(c[1] for c in CAUSES if c[0] == cc)
        put("maintenance_records", f"mr_seed_{i:02d}", {
            "org_id": ORG, "asset_id": aid, "asset_code": next(a["code"] for a in ASSETS if a["id"] == aid), "date": date,
            "symptom": symptom, "cause_code": cc, "cause_text": cause_name, "action": action,
            "parts": [{"part_number": p, "quantity": q} for p, q in parts], "technician_name": tech, "downtime_minutes": down,
            "work_order_number": won, "source": "legacy_cmms_import", "created_at": date})
    for did, dtype, title, section, types, codes, content, safety in MANUALS:
        put("manuals", did, {"org_id": ORG, "doc_type": dtype, "title": title, "section": section, "asset_types": types,
                             "asset_codes": codes, "content": content, "safety": safety, "provenance": "demo_sample"})
    for did, dtype, title, section, types, codes, content, safety in SOPS:
        put("sops", did, {"org_id": ORG, "doc_type": dtype, "title": title, "section": section, "asset_types": types,
                          "asset_codes": codes, "content": content, "safety": safety, "provenance": "demo_sample"})
    put("counters", f"{ORG}:wo", {"org_id": ORG, "value": 1041})
    put("counters", f"{ORG}:pr", {"org_id": ORG, "value": 310})
    for kind, label in INTEGRATION_KINDS.items():
        put("integration_configs", f"{ORG}_{kind}", {"org_id": ORG, "kind": kind, "label": label, "mode": "csv_import" if kind == "tally" else "development",
                                                     "enabled": kind in ("cmms", "erp", "tally"), "settings": {}, "updated_at": ts})

    # ---- a second, unrelated tenant (used to prove organisation isolation)
    put("organizations", OTHER_ORG, {"name": "Shakti Castings Ltd", "created_at": created_at, "settings": default_settings(),
                                     "onboarding_complete": True})
    put("factories", "fac_shakti", {"org_id": OTHER_ORG, "name": "Shakti Foundry", "location": "Kolhapur", "timezone": "Asia/Kolkata"})
    put("lines", "line_s1", {"org_id": OTHER_ORG, "factory_id": "fac_shakti", "name": "Line 3", "number": "3", "area": "Moulding"})
    put("users", "usr_shakti_tech", {"org_id": OTHER_ORG, "name": "Vikram Jadhav", "email": "vikram@shakti.example", "role": "technician",
                                     "line_ids": ["line_s1"], "factory_id": "fac_shakti", "preferred_language": "hi", "approval_limit": None,
                                     "password_hash": pw, "active": True, "created_at": created_at})
    put("users", "usr_shakti_head", {"org_id": OTHER_ORG, "name": "Meera Desai", "email": "meera@shakti.example", "role": "maintenance_head",
                                     "line_ids": [], "factory_id": "fac_shakti", "preferred_language": "en", "approval_limit": None,
                                     "password_hash": pw, "active": True, "created_at": created_at})
    put("assets", "ast_shakti_press", {"org_id": OTHER_ORG, "code": "PR-250", "name": "Moulding Press", "type": "hydraulic_press",
                                       "line_id": "line_s1", "factory_id": "fac_shakti", "aliases": ["bada press"], "type_keywords": ["press"],
                                       "compatible_parts": ["SK-250"], "status": "running", "active": True})
    put("spare_parts", "prt_shakti_sk250", {"org_id": OTHER_ORG, "part_number": "SK-250", "name": "Seal kit", "category": "seal_kit",
                                            "suppliers": [{"name": "Kolhapur Hydraulics", "price": 9000, "lead_time_days": 1, "type": "local_dealer"}]})
    put("inventory", "inv_shakti_sk250", {"org_id": OTHER_ORG, "part_number": "SK-250", "location": "Stores", "on_hand": 5.0, "reserved": 0.0,
                                          "reorder_level": 1.0, "last_counted_at": _ago(3), "mismatch_flag": False, "physical_count": None})
    return {"seeded": True, "organizations": 2}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true", help="wipe the local store before seeding")
    args = ap.parse_args()
    from app.db.store import get_store

    print(seed(get_store(), reset=args.reset))
