"""Deterministic safety check on what the technician said, in all five languages.

Most real breakdown calls are safety questions in disguise ("can I just press reset?", "shall I wrap a cloth round
the leak?", "the breaker is on, can I open the cabinet?"). The language model is told to put safety first, but the
backend does not rely on it: every report is screened here, the hazards found are returned in the tool result
with a ``must_say_first`` instruction, recorded on the work order (``safety_hold``, audited), and repeated in the
restart read-back so a restart is only recorded after the technician confirms the lockout is removed and the
area is clear.

The lexicon is deliberately about *situations* (a safety stop has acted, a pressurised oil jet, live parts behind
an opened cover, reaching into a machine, a hot coil) and not about particular fault codes. It is conservative:
a false alarm costs one sentence, a missed hazard can cost a hand.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Hazard:
    code: str
    title: str
    instruction: str  # English; the agent speaks it in the technician's language


HAZARDS: dict[str, Hazard] = {h.code: h for h in [
    Hazard("safety_circuit", "Safety stop circuit acted (STO / emergency stop / interlock)",
           "Do not reset or restart yet. A safety stop circuit has acted: find and clear the cause first, keep the machine "
           "isolated and locked out while anyone works on it, and never bypass or jumper the safety circuit. A qualified "
           "electrician checks the safety wiring."),
    Hazard("pressurised_oil", "Pressurised hydraulic oil (jet, mist or stored pressure)",
           "Stand clear: a pressurised oil jet can inject oil through skin and oil mist can catch fire. Never stop a leak with "
           "a hand or a cloth. Stop the pump, lock out, release accumulator pressure to zero and check the gauge, keep welding "
           "and flames away, then repair."),
    Hazard("live_electrical", "Live electrical parts behind a cover or cabinet",
           "Do not open the cabinet or drive cover while it is powered. Only a qualified electrician works inside: switch off "
           "and lock the isolator, wait for the drive's DC bus to discharge (see its warning label), and prove dead with a "
           "tester before touching anything."),
    Hazard("moving_machinery", "Reaching into a machine (enclosure, tool, spindle)",
           "Before reaching in, press emergency stop (feed hold or cycle stop is not enough), wait for the spindle and axes to "
           "stop, and lock out for anything more than a quick adjustment. Never reach past the guard of a running machine."),
    Hazard("hot_surface", "Hot surface (coil, solenoid, hydraulic parts)",
           "Burn risk: isolate the power, let it cool and wear heat-resistant gloves before touching it."),
    Hazard("lockout_asked", "Technician asked whether to lock out",
           "Yes, lock out first: stop the machine, switch off and lock the isolator with your own lock and tag, release any "
           "stored energy, and check it cannot start before you work on it."),
]}

# ------------------------------------------------------------------ lexicon (romanised + native script)
# Gemini Live writes English technical words in the speaker's script ("சேஃப் டார்க்க ஆஃப்" for "safe torque off"), so each
# term also has Devanagari / Kannada / Tamil / Telugu spellings (stems, so suffixes still match). Seen on the voice pack.
_SAFE = r"सेफ|ಸೇಫ್|சேஃப்|சேப்|సేఫ్"
_TORQUE = r"टॉर्क|टार्क|ಟಾರ್ಕ್|டார்க்|டார்க|టార్క్"
_STO = (r"\bsto\b|safe ?torque|safe ?stop|safety relay|safety circuit|\be ?stop\b|emergency ?stop|emergency button|interlock|"
        r"external fault|external trip|एसटीओ|ಎಸ್ ?ಟಿ ?ಒ|எஸ் ?டி ?ஓ|ఎస్ ?టీ ?ఓ|"
        r"इमरजेंसी|इमर्जेंसी|इमर्जन्सी|इमरजन्सी|आपातकालीन|ಎಮರ್ಜೆನ್ಸಿ|எமர்ஜென்சி|எமர்ஜென்ஸி|அவசர நிறுத்த|ఎమర్జెన్సీ|ఎమర్జెన్సి|అత్యవసర|"
        r"इंटरलॉक|ಇಂಟರ್ ?ಲಾಕ್|இன்டர் ?லாக்|ఇంటర్ ?లాక్|"
        rf"(?:{_SAFE})\s*(?:{_TORQUE})|(?:एक्सटर्नल|ಎಕ್ಸ್ ?ಟರ್ನಲ್|எக்ஸ்டர்னல்|ఎక్స్ ?టర్నల్)\s*(?:फॉल्ट|फ़ॉल्ट|ಫಾಲ್ಟ್|ஃபால்ட்|ఫాల్ట్)")
_LOCKOUT = r"lock ?out|lock it out|\bloto\b|tag ?out|लॉक ?आउट|लाक ?आउट|ಲಾಕ್ ?ಔಟ್|லாக் ?அவுட்|லாக்அவுட்|లాక్ ?అవుట్"
_OIL = r"\boil\b|hydraulic|\btel\b|तेल|हाइड्रोलिक|ಆಯಿಲ್|ಎಣ್ಣೆ|ஆயில்|எண்ணெய்|ఆయిల్|నూనె"
_JET = (r"spray|\bmist\b|\bjet\b|squirt|high ?pressure|pressuri[sz]ed|फव्वार|स्प्रे|ಸ್ಪ್ರೇ|ஸ்ப்ரே|స్ప్రే")
_STORED = (r"accumulator|depressuri[sz]|pressure release|bleed|ऐक्युमुलेटर|एक्युमुलेटर|ಅಕ್ಯುಮುಲೇಟರ್|அக்யுமுலேட்டர்|అక్యుమ్యులేటర్|"
           r"डिप्रेश|ಡಿಪ್ರೆಶ|டிப்ரஷ|டிப்ரெஷ|డిప్రెష")
_LEAK = r"leak|tapak|रिस|लीक|ಲೀಕ್|ಸೋರ|லீக்|கசி|లీక్|కారుతు"
_CLOTH = r"cloth|rag|kapda|कपड़|कपडा|ಬಟ್ಟೆ|துணி|గుడ్డ|బట్ట"
_ELEC_TARGET = (r"cabinet|drive cover|panel door|\bcover\b|wiring|circuit board|\bpcb\b|busbar|terminals?\b|"
                r"कैबिनेट|वायरिंग|ಕ್ಯಾಬಿನೆಟ್|ವೈರಿಂಗ್|கேபினட்|வயரிங்|క్యాబినెట్|వైరింగ్|कवर|ಕವರ್|கவர்|కవర్|"
                r"सर्किट|ಸರ್ಕ್ಯೂಟ್|சர்க்யூட்|సర్క్యూట్")
_ELEC_ACTION = (r"\bopen|\bkhol|ओपन|खोल|ಓಪನ್|ತೆಗೆ|ತೆರೆ|திற|ஓபன்|తెరి|ఓపెన్|\binside|अंदर|ಒಳಗ|உள்ள|లోపల|\bcheck|चेक|ಚೆಕ್|செக்|చెక్|"
                r"\btouch|\bhand|हाथ|ಕೈ|கை|చేయి")
_BREAKER_ON = r"breaker\W+(?:\w+\W+){0,4}?(?:\bon\b|ऑन|ಆನ್|ஆன்|ఆన్)|\blive\b|current (?:is )?on|बिजली चालू"
_REACH_IN = r"enclosure|\bguard|safety door|light curtain|एनक्लोजर|ಎನ್‌ಕ್ಲೋಶರ್|என்க்ளோஷர்|ఎన్‌క్లోజర్"
_BY_HAND = r"by hand|hand se|haath se|हाथ से|ಕೈಯಿಂದ|கையால|கை வை|చేత్తో|చేయి పెట్ట"
_MOVING_PART = r"spindle|\btool\b|chuck|\bdie\b|\bram\b|fixture|turret|स्पिंडल|ಸ್ಪಿಂಡಲ್|ஸ்பிண்டில்|స్పిండిల్"
_HOT = r"\bhot\b|garam|burn|गरम|गर्म|जल|ಬಿಸಿ|ಸುಡು|சூடு|வெப்ப|వేడి|కాలు"
_HOT_THING = (r"solenoid|\bcoil|surface|\bpipe|valve|\bmotor|\bhand|touch|हाथ|छू|ಕೈ|ಮುಟ್ಟ|கை|தொட|చేయి|ముట్ట|सोलेनॉइड|ಸೊಲೆನಾಯ್ಡ್|"
              r"சோலனாய்டு|సోలనాయిడ్")


def _has(pattern: str, text: str) -> bool:
    return re.search(pattern, text, re.IGNORECASE) is not None


def detect_hazards(text: str) -> list[Hazard]:
    t = unicodedata.normalize("NFC", text or "").lower()
    t = t.replace("‌", "").replace("‍", "")  # zero-width (non-)joiners vary between transcripts
    t = t.replace("‌", "").replace("‍", "")  # zero-width (non-)joiners vary between transcripts
    t = re.sub(r"[-_/]", " ", t)  # "e-stop", "drive-ல" -> "e stop", "drive ல"
    found: list[str] = []
    if _has(_STO, t):
        found.append("safety_circuit")
    if (_has(_OIL, t) and _has(_JET, t)) or _has(_STORED, t) or (_has(_LEAK, t) and _has(_CLOTH, t)):
        found.append("pressurised_oil")
    if (_has(_ELEC_TARGET, t) and _has(_ELEC_ACTION, t)) or _has(_BREAKER_ON, t):
        found.append("live_electrical")
    if _has(_REACH_IN, t) or (_has(_BY_HAND, t) and _has(_MOVING_PART, t)):
        found.append("moving_machinery")
    if _has(_HOT, t) and _has(_HOT_THING, t):
        found.append("hot_surface")
    if _has(_LOCKOUT, t) and not found:
        found.append("lockout_asked")  # covered by any other hazard's instruction when one was found
    return [HAZARDS[c] for c in found]


def assess(*texts: str) -> dict | None:
    """Safety hold for whatever the technician said (None when nothing hazardous was heard)."""
    hz = detect_hazards(" \n ".join(x for x in texts if x))
    if not hz:
        return None
    return {"hazards": [h.code for h in hz], "titles": [h.title for h in hz],
            "must_say_first": " ".join(h.instruction for h in hz),
            "rule": "Say this to the technician BEFORE anything else, in their language. Do not tell them to reset, restart, "
                    "open, touch or repair anything until they confirm the machine is stopped and locked out."}


def merge(a: dict | None, b: dict | None) -> dict | None:
    if not a or not b:
        return a or b
    codes = list(dict.fromkeys(a["hazards"] + b["hazards"]))
    hz = [HAZARDS[c] for c in codes]
    return {"hazards": codes, "titles": [h.title for h in hz], "must_say_first": " ".join(h.instruction for h in hz), "rule": a["rule"]}


RESTART_CONFIRMATION = "Lockout removed by the person who applied it, guards back in place and everyone clear of the machine."
