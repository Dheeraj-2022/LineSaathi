"""Multilingual normalisation for Hindi / Kannada / Tamil / Telugu / English and code-switched speech.

Speech transcripts may arrive in native script (Devanagari, Kannada, Tamil, Telugu) or
romanised. We normalise both to a romanised keyword space used for alias matching,
intent detection and part-number capture. This is deliberately lexical and
deterministic: identities are always resolved against the database, never guessed.
"""
from __future__ import annotations

import re
import unicodedata

SUPPORTED_LANGUAGES = {"hi": "Hindi / Hinglish", "en": "English", "kn": "Kannada", "ta": "Tamil", "te": "Telugu"}

# Native-script tokens -> romanised equivalents (domain vocabulary only).
NATIVE_MAP = {
    # Hindi (Devanagari)
    "लाइन": "line", "लाईन": "line", "प्रेस": "press", "बड़ा": "bada", "बड़ा": "bada", "बडा": "bada", "छोटा": "chhota",
    "बंद": "band", "प्रेशर": "pressure", "ड्रॉप": "drop", "ड्रोप": "drop", "दबाव": "pressure", "हाँ": "haan", "हां": "haan",
    "हा": "haan", "जी": "ji", "नहीं": "nahi", "नही": "nahi", "ना": "na", "मशीन": "machine", "खाली": "khaali", "चालू": "chalu",
    "ठीक": "theek", "सील": "seal", "लीक": "leak", "तेल": "oil", "कंप्रेसर": "compressor", "कन्वेयर": "conveyor",
    "मोटर": "motor", "गरम": "garam", "आवाज़": "awaaz", "आवाज": "awaaz", "पिछले": "pichhle", "महीने": "mahine",
    "जैसा": "jaisa", "वाला": "wala", "का": "ka", "की": "ki", "के": "ke", "है": "hai", "हो": "ho", "गया": "gaya",
    "गई": "gayi", "गयी": "gayi", "रहा": "raha", "रही": "rahi", "शुरू": "shuru", "स्टार्ट": "start", "कैंसल": "cancel",
    "रद्द": "cancel", "सही": "sahi", "बिल्कुल": "bilkul", "करो": "karo", "कर": "kar", "दो": "do", "स्टॉक": "stock",
    "पार्ट": "part", "किट": "kit", "एस": "s", "के.": "k", "लेथ": "lathe", "वेल्डिंग": "welding", "रोबोट": "robot",
    # Kannada
    "ಲೈನ್": "line", "ಪ್ರೆಸ್": "press", "ದೊಡ್ಡ": "dodda", "ಹೌದು": "haudu", "ಇಲ್ಲ": "illa", "ಬೇಡ": "beda", "ನಿಂತಿದೆ": "nintide",
    "ನಿಂತು": "nintu", "ಪ್ರೆಶರ್": "pressure", "ಡ್ರಾಪ್": "drop", "ಆಗಿದೆ": "aagide", "ಸರಿ": "sari", "ಚಾಲೂ": "chalu",
    "ಶುರು": "shuru", "ಯಂತ್ರ": "machine", "ಮಷೀನ್": "machine", "ಖಾಲಿ": "khaali", "ಲೀಕ್": "leak", "ಸೀಲ್": "seal",
    "ಕಂಪ್ರೆಸರ್": "compressor", "ಹೋದ": "hoda", "ತಿಂಗಳು": "tingalu", "ಹಾಗೆ": "haage",
    # Tamil
    "லைன்": "line", "பிரஸ்": "press", "ப்ரஸ்": "press", "பெரிய": "periya", "ஆமா": "aama", "ஆம்": "aam", "சரி": "sari",
    "இல்லை": "illai", "இல்ல": "illa", "வேண்டாம்": "vendaam", "நின்னுடுச்சு": "ninnuduchu", "நின்றுவிட்டது": "ninnuduchu",
    "பிரஷர்": "pressure", "டிராப்": "drop", "மெஷின்": "machine", "இயந்திரம்": "machine", "காலி": "khaali", "லீக்": "leak",
    "சீல்": "seal", "கம்ப்ரசர்": "compressor", "ஓடுது": "odudhu", "ஸ்டார்ட்": "start", "போன": "pona", "மாசம்": "maasam",
    "மாதிரி": "maadhiri",
    # Telugu
    "లైన్": "line", "ప్రెస్": "press", "పెద్ద": "pedda", "చిన్న": "chinna", "అవును": "avunu", "సరే": "sare", "లేదు": "ledu",
    "కాదు": "kaadu", "వద్దు": "vaddu", "ఆగిపోయింది": "aagipoyindi", "ఆగింది": "aagindi", "ప్రెషర్": "pressure",
    "డ్రాప్": "drop", "మెషిన్": "machine", "మెషీన్": "machine", "యంత్రం": "machine", "ఖాళీ": "khaali", "లీక్": "leak",
    "సీల్": "seal", "కంప్రెసర్": "compressor", "నడుస్తోంది": "nadustondi", "నడుస్తుంది": "nadustundi", "స్టార్ట్": "start",
    "అయింది": "ayyindi", "అయ్యింది": "ayyindi", "ఉంది": "undi", "పోయిన": "poyina", "గత": "gata", "నెల": "nela",
    "లాగా": "laaga", "లాగే": "laage", "ఆయిల్": "oil", "వేడి": "vedi",
}

DIGIT_WORDS = {
    # English
    "zero": "0", "oh": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
    "eight": "8", "nine": "9", "ten": "10",
    # Hindi
    "shunya": "0", "shoonya": "0", "sunya": "0", "ek": "1", "teen": "3", "char": "4", "chaar": "4", "panch": "5",
    "paanch": "5", "chhah": "6", "chhe": "6", "che": "6", "saat": "7", "aath": "8", "nau": "9", "das": "10",
    "शून्य": "0", "एक": "1", "तीन": "3", "चार": "4", "पांच": "5", "पाँच": "5", "छह": "6", "छः": "6", "सात": "7",
    "आठ": "8", "नौ": "9", "दस": "10",
    # Kannada
    "sonne": "0", "ondu": "1", "eradu": "2", "mooru": "3", "naalku": "4", "aidu": "5", "aaru": "6", "elu": "7",
    "entu": "8", "ombattu": "9", "ಸೊನ್ನೆ": "0", "ಒಂದು": "1", "ಎರಡು": "2", "ಮೂರು": "3", "ನಾಲ್ಕು": "4", "ಐದು": "5",
    "ಆರು": "6", "ಏಳು": "7", "ಎಂಟು": "8", "ಒಂಬತ್ತು": "9",
    # Tamil
    "poojyam": "0", "onnu": "1", "rendu": "2", "irandu": "2", "moonu": "3", "naalu": "4", "anju": "5", 
    "ezhu": "7", "ettu": "8", "onbadhu": "9", "பூஜ்யம்": "0", "ஒன்று": "1", "ஒண்ணு": "1", "இரண்டு": "2", "ரெண்டு": "2",
    "மூன்று": "3", "மூணு": "3", "நான்கு": "4", "நாலு": "4", "ஐந்து": "5", "அஞ்சு": "5", "ஆறு": "6", "ஏழு": "7",
    "எட்டு": "8", "ஒன்பது": "9",
    # Telugu
    "sunna": "0", "okati": "1", "moodu": "3", "naalugu": "4", "edu": "7", "enimidi": "8", "tommidi": "9", "padi": "10",
    "సున్నా": "0", "ఒకటి": "1", "రెండు": "2", "మూడు": "3", "నాలుగు": "4", "ఐదు": "5", "ఆరు": "6", "ఏడు": "7",
    "ఎనిమిది": "8", "తొమ్మిది": "9", "పది": "10",
}
# "do" (Hindi two) collides with English "do"; it is only treated as a digit inside part-number spans.
SPAN_DIGIT_WORDS = {"do": "2", "दो": "2"}

LETTER_NAMES = {
    "ay": "a", "bee": "b", "see": "c", "dee": "d", "ee": "e", "ef": "f", "eff": "f", "jee": "g", "aitch": "h",
    "jay": "j", "kay": "k", "el": "l", "ell": "l", "em": "m", "en": "n", "pee": "p", "queue": "q", "ar": "r",
    "es": "s", "ess": "s", "ke": "k", "tee": "t", "vee": "v", "ex": "x", "why": "y", "zed": "z", "zee": "z",
    "एस": "s", "के": "k", "पी": "p", "आर": "r", "बी": "b", "सी": "c", "डी": "d", "एफ": "f", "एच": "h", "एम": "m",
    "ಎಸ್": "s", "ಕೆ": "k", "ಪಿ": "p", "ಆರ್": "r", "எஸ்": "s", "கே": "k", "பி": "p", "ஆர்": "r",
    "ఎస్": "s", "కె": "k", "పి": "p", "ఆర్": "r",
}

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
KANNADA_DIGITS = str.maketrans("೦೧೨೩೪೫೬೭೮೯", "0123456789")
TAMIL_DIGITS = str.maketrans("௦௧௨௩௪௫௬௭௮௯", "0123456789")
TELUGU_DIGITS = str.maketrans("౦౧౨౩౪౫౬౭౮౯", "0123456789")

HINGLISH_MARKERS = {"ka", "ke", "ki", "hai", "ho", "gaya", "gayi", "nahi", "haan", "kya", "band", "jaisa", "bhi", "raha",
                    "rahi", "mein", "hua", "karo", "kar", "wala", "bada", "theek", "chalu", "mahine", "pichhle", "khaali", "ji"}
KANNADA_MARKERS = {"ide", "illa", "aagide", "haudu", "dodda", "beku", "beda", "nintide", "nintu", "sari", "hoda", "tingalu", "haage"}
TAMIL_MARKERS = {"irukku", "illai", "aama", "aam", "periya", "pochu", "aachu", "ninnuduchu", "vendaam", "odudhu", "maasam", "maadhiri", "pona",
                 # romanised Tamil from Gemini Live transcripts (3 Dec 2026, S14: "...alarm vanthiruchu ... check pannanum?")
                 "iruku", "vanthiruchu", "vandhuduchu", "vandhurukku", "pannanum", "panrathu", "pannunga", "pannu", "enna", "entha",
                 "romba", "aagala", "theriyala", "nikkudhu", "nikkuthu", "aayiduchu", "sollunga", "paarunga", "thavira"}
TELUGU_MARKERS = {"undi", "ledu", "avunu", "pedda", "aagipoyindi", "aagindi", "ayyindi", "avutondi", "poyina", "nela", "laaga",
                  "laage", "vaddu", "kaadu", "sare", "nadustondi", "nadustundi", "lo"}

YES_WORDS = {"haan", "ha", "haa", "han", "haanji", "ji", "yes", "yeah", "yep", "ok", "okay", "theek", "sahi", "bilkul", "karo",
             "confirm", "confirmed", "correct", "right", "haudu", "sari", "aama", "aam", "ama", "chalega", "kar",
             "avunu", "avnu", "sare"}
NO_WORDS = {"nahi", "nahin", "na", "no", "nope", "mat", "cancel", "ruko", "wait", "illa", "beda", "illai", "vendaam", "galat", "wrong",
            "ledu", "kaadu", "vaddu"}


def detect_language(text: str) -> str:
    if re.search(r"[ऀ-ॿ]", text):
        return "hi"
    if re.search(r"[ಀ-೿]", text):
        return "kn"
    if re.search(r"[஀-௿]", text):
        return "ta"
    if re.search(r"[ఀ-౿]", text):
        return "te"
    toks = set(re.findall(r"[a-z]+", text.lower()))
    scores = {"hi": len(toks & HINGLISH_MARKERS), "kn": len(toks & KANNADA_MARKERS), "ta": len(toks & TAMIL_MARKERS),
              "te": len(toks & TELUGU_MARKERS)}
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "en"


def tokenize(text: str) -> list[str]:
    """Romanised, lower-cased tokens with native-script domain words mapped."""
    t = unicodedata.normalize("NFC", text).translate(DEVANAGARI_DIGITS).translate(KANNADA_DIGITS).translate(TAMIL_DIGITS).translate(TELUGU_DIGITS)
    t = t.lower().replace("₹", " ₹ ")
    # split letter/digit boundaries so "line3" -> "line 3", but keep part codes intact for later compaction
    raw = re.findall(r"[\wऀ-ॿ஀-௿ఀ-౿ಀ-೿]+", t)
    out: list[str] = []
    for tok in raw:
        tok = NATIVE_MAP.get(tok, tok)
        m = re.fullmatch(r"([a-z]+)(\d+)", tok)
        if m and m.group(1) in ("line", "l"):
            out.extend(["line", m.group(2)])
        else:
            out.append(tok)
    return out


def normalize(text: str) -> str:
    return " ".join(tokenize(text))


def compact_spoken_codes(text: str) -> str:
    """Collapse spelled-out letters and digit words: 'S K two five zero' -> 'sk250'."""
    toks = tokenize(text)
    pieces = []
    for tok in toks:
        if tok in DIGIT_WORDS:
            pieces.append(DIGIT_WORDS[tok])
        elif tok in SPAN_DIGIT_WORDS:
            pieces.append(SPAN_DIGIT_WORDS[tok])
        elif tok in LETTER_NAMES:
            pieces.append(LETTER_NAMES[tok])
        else:
            pieces.append(tok)
    return "".join(pieces)


def compact_code(code: str) -> str:
    return re.sub(r"[^a-z0-9]", "", code.lower())


def extract_line_number(text: str) -> str | None:
    toks = tokenize(text)
    for i, tok in enumerate(toks):
        if tok == "line":
            for nxt in toks[i + 1:i + 3]:
                if nxt in ("number", "no", "nambar", "num"):
                    continue
                n = DIGIT_WORDS.get(nxt, SPAN_DIGIT_WORDS.get(nxt, nxt))
                if n.isdigit():
                    return n
                break
        if tok.isdigit() and i + 1 < len(toks) and toks[i + 1] == "line":
            return tok
    return None


def is_yes(text: str) -> bool:
    toks = tokenize(text)
    return bool(set(toks) & YES_WORDS) and not is_no(text)


def is_no(text: str) -> bool:
    return bool(set(tokenize(text)) & NO_WORDS)


# What a technician says when the machine is back up (or is not). "theek" / "ok" / "fixed" are left out on purpose: they
# are also how people say yes to a read-back, and a yes is not a restart report (matrix M12-en, 3 Dec 2026).
RESTART_WORDS = {"chalu", "start", "started", "starts", "running", "runs", "restart", "restarted", "shuru", "odudhu", "working",
                 "nadustondi", "nadustundi", "back"}
RESTART_FAILED_WORDS = {"fail", "failed", "fails", "not", "didnt", "didn", "doesnt", "wont", "aagilla", "aagala", "avvaledu"}


def restart_report(text: str) -> str | None:
    """'ok' when the words say the machine restarted, 'failed' when they say it did not, None when they say neither."""
    toks = set(tokenize(text))
    if "back" in toks and not toks & {"up", "online"}:
        toks.discard("back")  # "go back", "call me back": only "back up" / "back online" is a restart
    if not toks & (RESTART_WORDS | {"fail", "failed"}):
        return None
    return "failed" if is_no(text) or toks & RESTART_FAILED_WORDS else "ok"


SPOKEN_DIGITS = {
    "en": ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"],
    "hi": ["zero", "ek", "do", "teen", "chaar", "paanch", "chheh", "saat", "aath", "nau"],
    "kn": ["ಸೊನ್ನೆ", "ಒಂದು", "ಎರಡು", "ಮೂರು", "ನಾಲ್ಕು", "ಐದು", "ಆರು", "ಏಳು", "ಎಂಟು", "ಒಂಬತ್ತು"],
    "ta": ["பூஜ்யம்", "ஒன்று", "இரண்டு", "மூன்று", "நான்கு", "ஐந்து", "ஆறு", "ஏழு", "எட்டு", "ஒன்பது"],
    "te": ["సున్నా", "ఒకటి", "రెండు", "మూడు", "నాలుగు", "ఐదు", "ఆరు", "ఏడు", "ఎనిమిది", "తొమ్మిది"],
}


def readback_code(code: str, lang: str = "en") -> str:
    """Digit-by-digit read-back: 'SK-250' -> 'S, K, two, five, zero'."""
    digits = SPOKEN_DIGITS.get(lang, SPOKEN_DIGITS["en"])
    parts = [digits[int(ch)] if ch.isdigit() else ch.upper() for ch in code if ch.isalnum()]
    return ", ".join(parts)
