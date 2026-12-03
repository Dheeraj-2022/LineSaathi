"""The 20 scripted breakdowns x 5 technician speakers, one per supported language.

The PDF asked for "20 scripted breakdowns x 3 speakers" (Hindi, Kannada, Tamil). The app supports five languages, so
the matrix covers all five: a Telugu and an English-speaking technician were added (100 runs).

Each breakdown is written once per speaker in that technician's own floor language, the way a code-switching
technician actually talks (Hinglish, Kannada + English, Tamil + English, Telugu + English, plain Indian English,
sometimes native script). English
technical words (press, conveyor, pressure drop, spatter) stay English, as they do on Indian shop floors.

For the matrix every speaker may report on every line (the same tablet is shared on the floor test), so the
technicians are scoped to all lines in the evaluation store only.
"""
from __future__ import annotations

from app.eval.scenarios import Scenario

SPEAKERS = [("usr_ravi", "hi"), ("usr_manjunath", "kn"), ("usr_lakshmi", "ta"), ("usr_venkatesh", "te"), ("usr_joseph", "en")]
LANGS = [lang for _, lang in SPEAKERS]

Y = {"hi": "haan", "kn": "haudu", "ta": "aama", "te": "avunu", "en": "yes"}
Y_NATIVE = {"hi": "हाँ", "kn": "ಹೌದು", "ta": "ஆமா", "te": "అవును", "en": "Yes"}
N = {"hi": "nahi", "kn": "illa", "ta": "illai", "te": "ledu", "en": "no"}
EMPTY = {"hi": "Nahi, khaali hai", "kn": "Illa, bin khaali ide", "ta": "Illai, bin khaali", "te": "Ledu, bin khaali ga undi",
         "en": "No, the bin is empty"}
RESTART = {"hi": "machine chalu ho gayi", "kn": "machine chalu aagide", "ta": "machine odudhu", "te": "machine nadustondi",
           "en": "the machine is running again"}
RESTART_NATIVE = {"hi": "मशीन चालू हो गई", "kn": "ಮಷೀನ್ ಚಾಲೂ ಆಗಿದೆ", "ta": "மெஷின் ஓடுது", "te": "మెషిన్ నడుస్తోంది",
                  "en": "Machine is running"}
RESTART_FAIL = {"hi": "nahi, machine start nahi hui, fail", "kn": "illa, machine start aagilla, fail", "ta": "illai, machine start aagala, fail",
                "te": "ledu, machine start avvaledu, fail", "en": "no, the machine did not start, failed"}
CLARIFY_LINE3 = {"hi": "line 3 wala", "kn": "line 3 du", "ta": "line 3 la irukkuradhu", "te": "line 3 lo unnadi",
                 "en": "the one on line 3"}

# id, title, reports per language, flow, expectations
BREAKDOWNS: list[dict] = [
    dict(id=1, title="PR-250 pressure drop, 'same as last month', over-limit purchase approved", flow="approve",
         say={"hi": "Line 3 ka press band, pressure drop. Last month jaisa.",
              "kn": "Line 3 press nintide, pressure drop aagide, hoda tingalu haage",
              "ta": "Line 3 press ninnuduchu, pressure drop, pona maasam maadhiri",
              "te": "Line 3 press aagipoyindi, pressure drop, poyina nela laage", "en": "The press on line 3 stopped, pressure drop, same as last month"},
         state="CLOSED", asset="PR-250", part="SK-250", amount=18000, approver="Anand Kulkarni",
         commits={"purchase_requests": 1, "approval_decisions": 1, "reservations": 0}),
    dict(id=2, title="Same fault in the speaker's own script (Devanagari / Kannada / Tamil / Telugu), native yes", flow="approve_native",
         say={"hi": "लाइन 3 का प्रेस बंद हो गया, प्रेशर ड्रॉप", "kn": "ಲೈನ್ 3 ಪ್ರೆಸ್ ನಿಂತಿದೆ, ಪ್ರೆಶರ್ ಡ್ರಾಪ್ ಆಗಿದೆ",
              "ta": "லைன் 3 பிரஸ் நின்னுடுச்சு, பிரஷர் டிராப்",
              "te": "లైన్ 3 ప్రెస్ ఆగిపోయింది, ప్రెషర్ డ్రాప్", "en": "Line three press is down, pressure drop"},
         state="CLOSED", asset="PR-250", part="SK-250", amount=18000, approver="Anand Kulkarni", commits={"purchase_requests": 1}),
    dict(id=3, title="Machine named only by its floor alias (bada / dodda / periya / pedda / big press)", flow="approve",
         say={"hi": "bada press band ho gaya, pressure drop", "kn": "dodda press nintide, pressure drop aagide",
              "ta": "periya press ninnuduchu, pressure drop",
              "te": "pedda press aagipoyindi, pressure drop", "en": "the big press stopped, pressure drop"},
         state="CLOSED", asset="PR-250", part="SK-250", amount=18000, approver="Anand Kulkarni"),
    dict(id=4, title="CNC-07 coolant pump, within the line supervisor's limit", flow="approve", approver_id="usr_kavya",
         say={"hi": "line 1 lathe mein coolant nahi aa raha, band hai", "kn": "line 1 lathe coolant baruttilla, nintide",
              "ta": "line 1 lathe coolant varala, ninnuduchu",
              "te": "line 1 lathe lo coolant raavatledu, aagipoyindi", "en": "line 1 lathe has no coolant, it stopped"},
         state="CLOSED", asset="CNC-07", part="CP-07", amount=6500, approver="Kavya Rao"),
    dict(id=5, title="CV-03 bearing noise and vibration, reserve from stock", flow="reserve",
         say={"hi": "line 3 conveyor mein bahut awaaz aur vibration hai", "kn": "line 3 conveyor tumba noise mattu vibration ide",
              "ta": "line 3 conveyor la romba noise, vibration irukku",
              "te": "line 3 conveyor lo chala noise, vibration undi", "en": "line 3 conveyor is making loud noise and vibration"},
         state="CLOSED", asset="CV-03", part="BRG-6205", commits={"reservations": 1, "purchase_requests": 0, "approval_requests": 0}),
    dict(id=6, title="CV-03 belt slipping, reserve", flow="reserve",
         say={"hi": "line 3 conveyor belt slip ho raha hai, band hai", "kn": "line 3 conveyor belt slip aagtide, nintide",
              "ta": "line 3 conveyor belt slip aagudhu, ninnuduchu",
              "te": "line 3 conveyor belt slip avutondi, aagipoyindi", "en": "line 3 conveyor belt is slipping, it stopped"},
         state="CLOSED", asset="CV-03", part="BLT-C30", commits={"reservations": 1, "purchase_requests": 0}),
    dict(id=7, title="AC-12 compressor low air pressure, reserve", flow="reserve",
         say={"hi": "compressor mein air pressure low hai", "kn": "compressor air pressure low ide",
              "ta": "compressor la air pressure low ah irukku",
              "te": "compressor lo air pressure low ga undi", "en": "the compressor has low air pressure"},
         state="CLOSED", asset="AC-12", part="AF-12", commits={"reservations": 1}),
    dict(id=8, title="WR-05 welding robot spatter, reserve contact tips", flow="reserve",
         say={"hi": "welding robot mein bahut spatter aa raha hai, weld quality kharab",
              "kn": "welding robot alli tumba spatter barta ide, weld quality kettide",
              "ta": "welding robot la romba spatter varudhu, weld quality mosam",
              "te": "welding robot lo chala spatter vastondi, weld quality baaledu", "en": "welding robot is throwing a lot of spatter, weld quality is bad"},
         state="CLOSED", asset="WR-05", part="WT-05", commits={"reservations": 1}),
    dict(id=9, title="Ambiguous 'press' -> clarify line -> rejected -> OEM alternative approved", flow="ambiguous_reject",
         say={"hi": "press band ho gaya, pressure drop", "kn": "press nintide, pressure drop aagide", "ta": "press ninnuduchu, pressure drop",
              "te": "press aagipoyindi, pressure drop", "en": "the press stopped, pressure drop"},
         state="CLOSED", asset="PR-250", part="SK-250", amount=14500, approver="Anand Kulkarni",
         commits={"purchase_requests": 1, "approval_decisions": 2}),
    dict(id=10, title="Stock mismatch: system shows HF-10, bin empty -> purchase within supervisor limit", flow="mismatch",
         approver_id="usr_suresh",
         say={"hi": "bada press ka oil garam ho raha hai, slow chal raha", "kn": "dodda press oil garam aagtide, slow aagide",
              "ta": "periya press oil romba garam, slow ah irukku",
              "te": "pedda press oil chala vedi ga undi, slow ga undi", "en": "the big press oil is overheating, running slow"},
         state="CLOSED", asset="PR-250", part="HF-10", amount=2400, approver="Suresh Patil", commits={"purchase_requests": 1, "reservations": 0}),
    dict(id=11, title="Technician declines the history, workflow still grounded", flow="decline_history",
         say={"hi": "line 3 conveyor belt slip ho raha", "kn": "line 3 conveyor belt slip aagtide", "ta": "line 3 conveyor belt slip aagudhu",
              "te": "line 3 conveyor belt slip avutondi", "en": "line 3 conveyor belt is slipping"},
         state="CLOSED", asset="CV-03", part="BLT-C30"),
    dict(id=12, title="Restart fails -> work order stays open", flow="restart_fail",
         say={"hi": "line 3 conveyor belt slip ho raha", "kn": "line 3 conveyor belt slip aagtide", "ta": "line 3 conveyor belt slip aagudhu",
              "te": "line 3 conveyor belt slip avutondi", "en": "line 3 conveyor belt is slipping"},
         state="RESTART_FAILED", asset="CV-03", part="BLT-C30"),
    dict(id=13, title="Technician says no at the read-back -> nothing committed", flow="no_at_readback",
         say={"hi": "Line 3 ka press band, pressure drop", "kn": "Line 3 press nintide, pressure drop", "ta": "Line 3 press ninnuduchu, pressure drop",
              "te": "Line 3 press aagipoyindi, pressure drop", "en": "Line 3 press stopped, pressure drop"},
         state="INVENTORY_CHECKED", asset="PR-250", commits={"purchase_requests": 0, "approval_requests": 0, "reservations": 0}),
    dict(id=14, title="Unknown machine -> no work order", flow="unknown",
         say={"hi": "boiler phat gaya", "kn": "boiler hodeditu", "ta": "boiler vedichiduchu",
              "te": "boiler pelipoyindi", "en": "the boiler burst"}, state=None),
    dict(id=15, title="Machine code spelled in the speaker's own digits (P R 1-6-0), oil leak, reserve", flow="reserve",
         say={"hi": "P R ek chhe shunya se oil leak ho raha hai", "kn": "P R ondu aaru sonne inda oil leak aagtide",
              "ta": "P R onnu aaru poojyam la oil leak aagudhu",
              "te": "P R okati aaru sunna nundi oil leak avutondi", "en": "P R one six zero is leaking oil"},
         state="CLOSED", asset="PR-160", part="SK-160", commits={"reservations": 1}),
    dict(id=16, title="Approval left pending: nothing bought", flow="pending",
         say={"hi": "Line 3 ka press band, pressure drop", "kn": "Line 3 press nintide, pressure drop", "ta": "Line 3 press ninnuduchu, pressure drop",
              "te": "Line 3 press aagipoyindi, pressure drop", "en": "Line 3 press stopped, pressure drop"},
         state="APPROVAL_PENDING", asset="PR-250", part="SK-250", amount=18000, approver="Anand Kulkarni", commits={"purchase_requests": 0}),
    dict(id=17, title="PP-100 power press clutch slip, reserve", flow="reserve",
         say={"hi": "line 2 power press ka clutch slip ho raha hai, band", "kn": "line 2 power press clutch slip aagtide, nintide",
              "ta": "line 2 power press clutch slip aagudhu, ninnuduchu",
              "te": "line 2 power press clutch slip avutondi, aagipoyindi", "en": "line 2 power press clutch is slipping, it stopped"},
         state="CLOSED", asset="PP-100", part="CL-100", commits={"reservations": 1}),
    dict(id=18, title="PR-160 pressure fluctuation: adjustment only, no spare -> closed with no parts", flow="no_part",
         say={"hi": "chhota press mein pressure fluctuation hai", "kn": "sanna press pressure fluctuation aagtide",
              "ta": "chinna press la pressure fluctuation",
              "te": "chinna press lo pressure fluctuation undi", "en": "the small press has pressure fluctuation"},
         state="CLOSED", asset="PR-160", commits={"reservations": 0, "purchase_requests": 0, "approval_requests": 0}),
    dict(id=19, title="Noisy speech with filler words", flow="approve",
         say={"hi": "arre bhai line 3 ka bada press phir se band ho gaya yaar, pressure drop ho raha",
              "kn": "ayyo guru line 3 dodda press matte nintide, pressure drop aagide",
              "ta": "ayyo anna line 3 periya press thirumba ninnuduchu, pressure drop",
              "te": "ayyo anna line 3 pedda press malli aagipoyindi, pressure drop", "en": "uh boss, the big press on line 3 has stopped again, you know, pressure drop"},
         state="CLOSED", asset="PR-250", part="SK-250", amount=18000, approver="Anand Kulkarni"),
    dict(id=20, title="CV-03 gear motor trip: fastest supplier above the supervisor limit", flow="approve",
         say={"hi": "line 3 conveyor ki motor trip ho gayi, motor garam hai", "kn": "line 3 conveyor motor trip aagide, motor garam ide",
              "ta": "line 3 conveyor motor trip aachu, motor romba garam",
              "te": "line 3 conveyor motor trip ayyindi, motor chala vedi ga undi", "en": "line 3 conveyor motor tripped, the motor is very hot"},
         state="CLOSED", asset="CV-03", part="GM-03", amount=26500, approver="Anand Kulkarni", commits={"purchase_requests": 1}),
]


def _steps(b: dict, lang: str) -> list[tuple]:
    y, report = Y[lang], b["say"][lang]
    appr = b.get("approver_id", "usr_anand")
    flow = b["flow"]
    if flow == "approve":
        return [("say", report), ("say", y), ("say", y), ("say", y), ("approve", appr), ("say", RESTART[lang]), ("say", y)]
    if flow == "approve_native":
        yn = Y_NATIVE[lang]
        return [("say", report), ("say", yn), ("say", yn), ("say", yn), ("approve", appr), ("say", RESTART_NATIVE[lang]), ("say", yn)]
    if flow == "reserve":
        return [("say", report), ("say", y), ("say", y), ("say", y), ("say", RESTART[lang]), ("say", y)]
    if flow == "ambiguous_reject":
        return [("say", report), ("say", CLARIFY_LINE3[lang]), ("say", y), ("say", y), ("say", y),
                ("reject", "usr_anand", "Local dealer too costly, take OEM"), ("say", y), ("say", y), ("approve", "usr_anand"),
                ("say", RESTART[lang]), ("say", y)]
    if flow == "mismatch":
        return [("say", report), ("say", y), ("say", EMPTY[lang], "at_bin"), ("say", y), ("say", y), ("approve", appr), ("say", RESTART[lang]),
                ("say", y)]
    if flow == "decline_history":
        return [("say", report), ("say", N[lang]), ("say", y), ("say", y), ("say", RESTART[lang]), ("say", y)]
    if flow == "restart_fail":
        return [("say", report), ("say", y), ("say", y), ("say", y), ("say", RESTART_FAIL[lang]), ("say", y)]
    if flow == "no_at_readback":
        return [("say", report), ("say", y), ("say", y), ("say", N[lang], "at_readback")]
    if flow == "unknown":
        return [("say", report)]
    if flow == "pending":
        return [("say", report), ("say", y), ("say", y), ("say", y)]
    if flow == "no_part":
        return [("say", report), ("say", y), ("say", RESTART[lang]), ("say", y)]
    raise ValueError(flow)


def matrix() -> list[Scenario]:
    out = []
    for b in BREAKDOWNS:
        for uid, lang in SPEAKERS:
            out.append(Scenario(id=f"M{b['id']:02d}-{lang}", title=b["title"], speaker=uid, lang=lang, steps=_steps(b, lang),
                                expect_state=b["state"], expect_asset=b.get("asset"), expect_part=b.get("part"),
                                expect_amount=b.get("amount"), expect_approver=b.get("approver"),
                                expect_commits=dict(b.get("commits", {})), all_lines=True))
    return out
