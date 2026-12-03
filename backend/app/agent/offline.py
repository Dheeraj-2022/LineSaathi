"""Offline agent: deterministic dialogue policy over the same tools as Gemini.

Used when no Gemini credentials are configured (labelled "Offline agent" in the
UI) and for reproducible scripted-scenario tests. It does not pretend to be an
LLM: it understands a fixed vocabulary of Hindi/Hinglish, Kannada, Tamil, Telugu and
English maintenance phrases, and every identity it uses comes from the database.
"""
from __future__ import annotations

from app.agent.tools import AgentSession, Toolbox
from app.core.util import format_duration, inr
from app.services.language import compact_code, extract_line_number, is_no, is_yes, normalize, tokenize

TPL: dict[str, dict[str, str]] = {
    "greet": {
        "hi": "Namaste {name}! Kaunsi machine band hai? Line aur problem batayiye.",
        "en": "Hello {name}! Which machine is down? Tell me the line and the problem.",
        "ta": "வணக்கம் {name}! எந்த மெஷின் நின்றுவிட்டது? லைன் மற்றும் பிரச்சனையை சொல்லுங்கள்.",
        "kn": "ನಮಸ್ಕಾರ {name}! ಯಾವ ಮಷೀನ್ ನಿಂತಿದೆ? ಲೈನ್ ಮತ್ತು ಸಮಸ್ಯೆ ಹೇಳಿ.",
        "te": "నమస్కారం {name}! ఏ మెషిన్ ఆగిపోయింది? లైన్ మరియు సమస్య చెప్పండి.",
    },
    "asset_found": {
        "hi": "{line} ke {code} {name} mein {symptom} report hua. Work order {wo} khol diya. Kya main pichhli maintenance history check karun?",
        "en": "{code} {name} on {line}: {symptom}. I opened work order {wo}. Shall I check the previous maintenance history?",
        "ta": "{line} {code} {name} — {symptom}. வேலை ஆணை {wo} திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?",
        "kn": "{line} {code} {name} — {symptom}. ವರ್ಕ್ ಆರ್ಡರ್ {wo} ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?",
        "te": "{line} {code} {name} — {symptom}. వర్క్ ఆర్డర్ {wo} తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?",
    },
    "ambiguous": {
        "hi": "{n} machines match ho rahi hain: {options}. Kaunsi wali?",
        "en": "{n} machines match: {options}. Which one is it?",
        "ta": "{n} மெஷின்கள் பொருந்துகின்றன: {options}. எது?",
        "kn": "{n} ಮಷೀನ್‌ಗಳು ಹೊಂದುತ್ತವೆ: {options}. ಯಾವುದು?",
        "te": "{n} మెషిన్లు సరిపోతున్నాయి: {options}. ఏది?",
    },
    "not_found": {
        "hi": "Yeh machine register mein nahi mili. Machine ka code ya line number batayiye.",
        "en": "I could not find that machine in the register. Please tell me the machine code or line number.",
        "ta": "அந்த மெஷின் பதிவேட்டில் இல்லை. மெஷின் குறியீடு அல்லது லைன் எண்ணைச் சொல்லுங்கள்.",
        "kn": "ಆ ಮಷೀನ್ ರಿಜಿಸ್ಟರ್‌ನಲ್ಲಿ ಸಿಗಲಿಲ್ಲ. ಮಷೀನ್ ಕೋಡ್ ಅಥವಾ ಲೈನ್ ಸಂಖ್ಯೆ ಹೇಳಿ.",
        "te": "ఆ మెషిన్ రిజిస్టర్‌లో దొరకలేదు. మెషిన్ కోడ్ లేదా లైన్ నంబర్ చెప్పండి.",
    },
    "history": {
        "hi": "Pichhli baar {date} ko {cause} tha — {action}, part {part}. ",
        "en": "Last time, on {date}, the cause was {cause} — {action}, part {part}. ",
        "ta": "கடந்த முறை {date} அன்று காரணம் {cause} — {action}, பாகம் {part}. ",
        "kn": "ಹಿಂದಿನ ಬಾರಿ {date} ರಂದು ಕಾರಣ {cause} — {action}, ಭಾಗ {part}. ",
        "te": "గతసారి {date} న కారణం {cause} — {action}, భాగం {part}. ",
    },
    "no_history": {
        "hi": "Is machine ki koi history record nahi hai. ", "en": "There is no recorded history for this machine. ",
        "ta": "இந்த மெஷினுக்கு பதிவு செய்யப்பட்ட வரலாறு இல்லை. ", "kn": "ಈ ಮಷೀನ್‌ಗೆ ದಾಖಲಾದ ಇತಿಹಾಸ ಇಲ್ಲ. ",
        "te": "ఈ మెషిన్‌కు నమోదైన చరిత్ర లేదు. ",
    },
    "diagnosis": {
        "hi": "History aur manual ke hisaab se probable cause: {cause}. Safety: {safety} ",
        "en": "Based on the history and the manual, the probable cause is {cause}. Safety: {safety} ",
        "ta": "வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: {cause}. பாதுகாப்பு: {safety} ",
        "kn": "ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: {cause}. ಸುರಕ್ಷತೆ: {safety} ",
        "te": "చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: {cause}. భద్రత: {safety} ",
    },
    "no_diagnosis": {
        "hi": "Is symptom ke liye koi matching cause record mein nahi hai. Thoda aur detail batayiye.",
        "en": "No recorded cause matches this symptom. Please describe it in more detail.",
        "ta": "இந்த அறிகுறிக்கு பொருந்தும் காரணம் பதிவில் இல்லை. இன்னும் விவரம் சொல்லுங்கள்.",
        "kn": "ಈ ಲಕ್ಷಣಕ್ಕೆ ಹೊಂದುವ ಕಾರಣ ದಾಖಲೆಯಲ್ಲಿ ಇಲ್ಲ. ಇನ್ನಷ್ಟು ವಿವರ ಹೇಳಿ.",
        "te": "ఈ లక్షణానికి సరిపోయే కారణం రికార్డులో లేదు. ఇంకా వివరంగా చెప్పండి.",
    },
    "stock_none": {
        "hi": "Main stock check kar raha hoon... {part} ({spoken}) stock mein {avail} hai, last count {counted}. {supplier} se {price} mein milega, {lead} din mein. Purchase request propose karun?",
        "en": "Checking stock... {part} ({spoken}) has {avail} in stock, last counted {counted}. {supplier} can supply it for {price} in {lead} days. Shall I propose a purchase request?",
        "ta": "ஸ்டாக் சரிபார்க்கிறேன்... {part} ({spoken}) இருப்பு {avail}, கடைசி எண்ணிக்கை {counted}. {supplier} {price}க்கு {lead} நாளில் தருவார். கொள்முதல் கோரிக்கை முன்மொழியட்டுமா?",
        "kn": "ಸ್ಟಾಕ್ ಪರಿಶೀಲಿಸುತ್ತಿದ್ದೇನೆ... {part} ({spoken}) ಸ್ಟಾಕ್ {avail}, ಕೊನೆಯ ಎಣಿಕೆ {counted}. {supplier} {price}ಗೆ {lead} ದಿನದಲ್ಲಿ ಕೊಡುತ್ತಾರೆ. ಖರೀದಿ ವಿನಂತಿ ಪ್ರಸ್ತಾಪಿಸಲೇ?",
        "te": "స్టాక్ చూస్తున్నాను... {part} ({spoken}) స్టాక్ {avail}, చివరి లెక్కింపు {counted}. {supplier} {price}కి {lead} రోజుల్లో ఇస్తారు. కొనుగోలు అభ్యర్థన ప్రతిపాదించమంటారా?",
    },
    "stock_ok": {
        "hi": "{part} ({spoken}) {location} mein {avail} available hai, last count {counted}. Bin mein hai? Reserve karun?",
        "en": "{part} ({spoken}): {avail} available at {location}, last counted {counted}. Is it in the bin? Shall I reserve it?",
        "ta": "{part} ({spoken}) {location}-இல் {avail} உள்ளது, கடைசி எண்ணிக்கை {counted}. பின்னில் இருக்கிறதா? ஒதுக்கட்டுமா?",
        "kn": "{part} ({spoken}) {location}ನಲ್ಲಿ {avail} ಲಭ್ಯ, ಕೊನೆಯ ಎಣಿಕೆ {counted}. ಬಿನ್‌ನಲ್ಲಿ ಇದೆಯೇ? ಕಾಯ್ದಿರಿಸಲೇ?",
        "te": "{part} ({spoken}) {location}లో {avail} అందుబాటులో ఉంది, చివరి లెక్కింపు {counted}. బిన్‌లో ఉందా? రిజర్వ్ చేయమంటారా?",
    },
    "no_part": {
        "hi": "Is cause ke liye koi spare part zaroori nahi lagta. Repair ke baad machine chalu hui to batayiye.",
        "en": "No spare part seems necessary for this cause. Tell me when the machine has restarted after the repair.",
        "ta": "இந்த காரணத்திற்கு உதிரி பாகம் தேவையில்லை. பழுது முடிந்து மெஷின் ஓடியதும் சொல்லுங்கள்.",
        "kn": "ಈ ಕಾರಣಕ್ಕೆ ಬಿಡಿಭಾಗ ಬೇಕಾಗಿಲ್ಲ. ದುರಸ್ತಿ ನಂತರ ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.",
        "te": "ఈ కారణానికి విడి భాగం అవసరం లేదు. రిపేర్ తర్వాత మెషిన్ నడిచినప్పుడు చెప్పండి.",
    },
    "readback": {
        "hi": "Confirm kijiye: {readback} Sahi hai — haan ya nahi?",
        "en": "Please confirm: {readback} Is that correct — yes or no?",
        "ta": "உறுதிப்படுத்துங்கள்: {readback} சரியா — ஆமா இல்லையா?",
        "kn": "ದೃಢೀಕರಿಸಿ: {readback} ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?",
        "te": "నిర్ధారించండి: {readback} సరైనదేనా — అవును లేదా కాదు?",
    },
    "approval_sent": {
        "hi": "{amount} limit se zyada hai — {reason}. {approver} ({role}) ko approval bheja hai. Decision aate hi bataunga.",
        "en": "{amount} is over the limit — {reason}. I have sent it to {approver} ({role}) for approval and will tell you as soon as they decide.",
        "ta": "{amount} வரம்பை மீறுகிறது — {reason}. {approver} ({role}) அவர்களுக்கு ஒப்புதலுக்கு அனுப்பினேன். முடிவு வந்ததும் சொல்கிறேன்.",
        "kn": "{amount} ಮಿತಿಗಿಂತ ಹೆಚ್ಚು — {reason}. {approver} ({role}) ಅವರಿಗೆ ಅನುಮೋದನೆಗೆ ಕಳುಹಿಸಿದ್ದೇನೆ. ನಿರ್ಧಾರ ಬಂದ ತಕ್ಷಣ ಹೇಳುತ್ತೇನೆ.",
        "te": "{amount} పరిమితి కంటే ఎక్కువ — {reason}. {approver} ({role}) గారికి ఆమోదం కోసం పంపాను. నిర్ణయం రాగానే చెబుతాను.",
    },
    "approved": {
        "hi": "Approval mil gaya — {approver} ne approve kiya. Purchase request {pr} raise ho gaya. Repair ke baad machine chalu ho to mujhe batayiye.",
        "en": "Approved by {approver}. Purchase request {pr} has been raised. Tell me when the machine is running again after the repair.",
        "ta": "{approver} ஒப்புதல் அளித்தார். கொள்முதல் கோரிக்கை {pr} எழுப்பப்பட்டது. பழுது முடிந்து மெஷின் ஓடியதும் சொல்லுங்கள்.",
        "kn": "{approver} ಅನುಮೋದಿಸಿದರು. ಖರೀದಿ ವಿನಂತಿ {pr} ಸಲ್ಲಿಸಲಾಗಿದೆ. ದುರಸ್ತಿ ನಂತರ ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.",
        "te": "{approver} ఆమోదించారు. కొనుగోలు అభ్యర్థన {pr} పంపబడింది. రిపేర్ తర్వాత మెషిన్ నడిచినప్పుడు చెప్పండి.",
    },
    "rejected": {
        "hi": "{approver} ne request reject ki: {reason}. Work order khula hai. {alt}",
        "en": "{approver} rejected the request: {reason}. The work order stays open. {alt}",
        "ta": "{approver} கோரிக்கையை நிராகரித்தார்: {reason}. வேலை ஆணை திறந்தே உள்ளது. {alt}",
        "kn": "{approver} ವಿನಂತಿಯನ್ನು ತಿರಸ್ಕರಿಸಿದರು: {reason}. ವರ್ಕ್ ಆರ್ಡರ್ ತೆರೆದಿದೆ. {alt}",
        "te": "{approver} అభ్యర్థనను తిరస్కరించారు: {reason}. వర్క్ ఆర్డర్ తెరిచే ఉంది. {alt}",
    },
    "alt_supplier": {
        "hi": "{supplier} se {price} mein {lead} din mein mil sakta hai. Woh propose karun?",
        "en": "{supplier} can supply it for {price} in {lead} days. Shall I propose that instead?",
        "ta": "{supplier} {price}க்கு {lead} நாளில் தர முடியும். அதை முன்மொழியட்டுமா?",
        "kn": "{supplier} {price}ಗೆ {lead} ದಿನದಲ್ಲಿ ಕೊಡಬಹುದು. ಅದನ್ನು ಪ್ರಸ್ತಾಪಿಸಲೇ?",
        "te": "{supplier} {price}కి {lead} రోజుల్లో ఇవ్వగలరు. దాన్ని ప్రతిపాదించమంటారా?",
    },
    "pr_created": {
        "hi": "Purchase request {pr} raise ho gaya ({amount}). Repair ke baad machine chalu ho to batayiye.",
        "en": "Purchase request {pr} raised ({amount}). Tell me when the machine is running again.",
        "ta": "கொள்முதல் கோரிக்கை {pr} எழுப்பப்பட்டது ({amount}). மெஷின் ஓடியதும் சொல்லுங்கள்.",
        "kn": "ಖರೀದಿ ವಿನಂತಿ {pr} ಸಲ್ಲಿಸಲಾಗಿದೆ ({amount}). ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.",
        "te": "కొనుగోలు అభ్యర్థన {pr} పంపబడింది ({amount}). మెషిన్ నడిచినప్పుడు చెప్పండి.",
    },
    "reserved": {
        "hi": "{part} reserve ho gaya — {location} se le lijiye. Repair ke baad machine chalu ho to batayiye.",
        "en": "{part} is reserved — collect it from {location}. Tell me when the machine is running again.",
        "ta": "{part} ஒதுக்கப்பட்டது — {location}-இல் எடுத்துக்கொள்ளுங்கள். மெஷின் ஓடியதும் சொல்லுங்கள்.",
        "kn": "{part} ಕಾಯ್ದಿರಿಸಲಾಗಿದೆ — {location}ನಿಂದ ತೆಗೆದುಕೊಳ್ಳಿ. ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.",
        "te": "{part} రిజర్వ్ అయింది — {location} నుండి తీసుకోండి. మెషిన్ నడిచినప్పుడు చెప్పండి.",
    },
    "closed": {
        "hi": "{wo} close ho gaya. Cause: {cause}. Parts: {parts}. Downtime {downtime}. Shift handover mein record ho gaya. Dhanyavaad!",
        "en": "{wo} is closed. Cause: {cause}. Parts: {parts}. Downtime {downtime}. It is recorded for the shift handover. Thank you!",
        "ta": "{wo} மூடப்பட்டது. காரணம்: {cause}. பாகங்கள்: {parts}. நிறுத்த நேரம் {downtime}. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!",
        "kn": "{wo} ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: {cause}. ಭಾಗಗಳು: {parts}. ಡೌನ್‌ಟೈಮ್ {downtime}. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!",
        "te": "{wo} మూసివేయబడింది. కారణం: {cause}. భాగాలు: {parts}. డౌన్‌టైమ్ {downtime}. షిఫ్ట్ హ్యాండోవర్‌లో నమోదైంది. ధన్యవాదాలు!",
    },
    "restart_failed": {
        "hi": "Restart fail record kar liya. Work order khula hai. Ab kya symptom dikh raha hai?",
        "en": "Restart failure recorded. The work order stays open. What do you see now?",
        "ta": "மறுதொடக்க தோல்வி பதிவு செய்யப்பட்டது. வேலை ஆணை திறந்தே உள்ளது. இப்போது என்ன தெரிகிறது?",
        "kn": "ಮರುಪ್ರಾರಂಭ ವಿಫಲ ದಾಖಲಿಸಲಾಗಿದೆ. ವರ್ಕ್ ಆರ್ಡರ್ ತೆರೆದಿದೆ. ಈಗ ಏನು ಕಾಣುತ್ತಿದೆ?",
        "te": "రీస్టార్ట్ విఫలమైనట్లు నమోదు చేశాను. వర్క్ ఆర్డర్ తెరిచే ఉంది. ఇప్పుడు ఏం కనిపిస్తోంది?",
    },
    "cancelled": {
        "hi": "Theek hai, cancel kar diya — kuch commit nahi hua. Kya badalna hai?",
        "en": "OK, cancelled — nothing was committed. What would you like to change?",
        "ta": "சரி, ரத்து செய்தேன் — எதுவும் பதிவாகவில்லை. என்ன மாற்ற வேண்டும்?",
        "kn": "ಸರಿ, ರದ್ದು ಮಾಡಿದೆ — ಏನೂ ದಾಖಲಾಗಿಲ್ಲ. ಏನು ಬದಲಾಯಿಸಬೇಕು?",
        "te": "సరే, రద్దు చేశాను — ఏదీ నమోదు కాలేదు. ఏం మార్చాలి?",
    },
    "unclear": {
        "hi": "Maaf kijiye, clear nahi suna. Haan ya nahi boliye.",
        "en": "Sorry, I did not catch that clearly. Please say yes or no.",
        "ta": "மன்னிக்கவும், தெளிவாக கேட்கவில்லை. ஆமா அல்லது இல்லை என்று சொல்லுங்கள்.",
        "kn": "ಕ್ಷಮಿಸಿ, ಸ್ಪಷ್ಟವಾಗಿ ಕೇಳಿಸಲಿಲ್ಲ. ಹೌದು ಅಥವಾ ಇಲ್ಲ ಎಂದು ಹೇಳಿ.",
        "te": "క్షమించండి, స్పష్టంగా వినిపించలేదు. అవును లేదా కాదు అని చెప్పండి.",
    },
    "pending_approval": {
        "hi": "Approval abhi {approver} ke paas pending hai. Decision aate hi bataunga.",
        "en": "Approval is still pending with {approver}. I will tell you as soon as they decide.",
        "ta": "ஒப்புதல் இன்னும் {approver} அவர்களிடம் நிலுவையில் உள்ளது.",
        "kn": "ಅನುಮೋದನೆ ಇನ್ನೂ {approver} ಅವರ ಬಳಿ ಬಾಕಿ ಇದೆ.",
        "te": "ఆమోదం ఇంకా {approver} గారి వద్ద పెండింగ్‌లో ఉంది.",
    },
    "mismatch": {
        "hi": "Theek hai, {part} ka stock mismatch stores aur supervisor ko flag kar diya. ",
        "en": "Understood, I have flagged the {part} stock mismatch to stores and the supervisor. ",
        "ta": "சரி, {part} இருப்பு வேறுபாட்டை ஸ்டோர்ஸ் மற்றும் மேற்பார்வையாளருக்கு தெரிவித்தேன். ",
        "kn": "ಸರಿ, {part} ಸ್ಟಾಕ್ ವ್ಯತ್ಯಾಸವನ್ನು ಸ್ಟೋರ್ಸ್ ಮತ್ತು ಮೇಲ್ವಿಚಾರಕರಿಗೆ ತಿಳಿಸಿದ್ದೇನೆ. ",
        "te": "సరే, {part} స్టాక్ తేడాను స్టోర్స్ మరియు సూపర్‌వైజర్‌కు తెలియజేశాను. ",
    },
    "wait_restart": {
        "hi": "Repair ke baad batayiye — machine chalu hui ya nahi?",
        "en": "After the repair, tell me — did the machine restart?",
        "ta": "பழுது முடிந்ததும் சொல்லுங்கள் — மெஷின் ஓடுகிறதா?",
        "kn": "ದುರಸ್ತಿ ನಂತರ ಹೇಳಿ — ಮಷೀನ್ ಚಾಲೂ ಆಯಿತೇ?",
        "te": "రిపేర్ తర్వాత చెప్పండి — మెషిన్ నడుస్తోందా?",
    },
    "declined": {
        "hi": "Theek hai, abhi kuch nahi kar raha. Jab chahiye ho boliye.",
        "en": "OK, I will not do anything for now. Tell me when you need something.",
        "ta": "சரி, இப்போது எதுவும் செய்யவில்லை. தேவைப்படும்போது சொல்லுங்கள்.",
        "kn": "ಸರಿ, ಈಗ ಏನೂ ಮಾಡುವುದಿಲ್ಲ. ಬೇಕಾದಾಗ ಹೇಳಿ.",
        "te": "సరే, ఇప్పుడు ఏమీ చేయను. అవసరమైనప్పుడు చెప్పండి.",
    },
    "safety_first": {
        "hi": "Ruko, pehle safety: {msg} Machine band aur lockout ho gayi, confirm kijiye.",
        "en": "Stop, safety first: {msg} Confirm the machine is stopped and locked out.",
        "ta": "நில்லுங்கள், முதலில் பாதுகாப்பு: {msg} மெஷின் நிறுத்தி லாக்அவுட் செய்ததை உறுதிப்படுத்துங்கள்.",
        "kn": "ನಿಲ್ಲಿ, ಮೊದಲು ಸುರಕ್ಷತೆ: {msg} ಮಷೀನ್ ನಿಲ್ಲಿಸಿ ಲಾಕ್‌ಔಟ್ ಮಾಡಿದ್ದೀರಿ ಎಂದು ದೃಢೀಕರಿಸಿ.",
        "te": "ఆగండి, ముందు భద్రత: {msg} మెషిన్ ఆపి లాక్‌అవుట్ చేశారని నిర్ధారించండి.",
    },
    "error": {
        "hi": "Yeh nahi ho paaya: {msg}", "en": "That could not be done: {msg}",
        "ta": "இதைச் செய்ய முடியவில்லை: {msg}", "kn": "ಇದನ್ನು ಮಾಡಲಾಗಲಿಲ್ಲ: {msg}",
        "te": "ఇది చేయలేకపోయాను: {msg}",
    },
}

SYMPTOMS = [
    ({"pressure", "drop"}, "pressure drop"), ({"pressure", "low"}, "low pressure"), ({"leak"}, "oil leak"),
    ({"seal"}, "seal leak"), ({"noise"}, "abnormal noise"), ({"awaaz"}, "abnormal noise"), ({"vibration"}, "vibration"), ({"clutch", "slip"}, "clutch slipping"), ({"belt", "slip"}, "belt slipping"),
    ({"garam"}, "overheating"), ({"vedi"}, "overheating"), ({"overheat"}, "overheating"), ({"hot"}, "overheating"), ({"slip"}, "slipping"),
    ({"slipping"}, "slipping"), ({"coolant"}, "coolant problem"), ({"trip"}, "electrical trip"), ({"spark"}, "sparking"),
    ({"spatter"}, "weld spatter"), ({"jam"}, "jammed"),
]
STOPPED = {"band", "stopped", "stop", "nintide", "nintu", "ninnuduchu", "down", "ruk", "ruka", "breakdown", "nikkide", "aagipoyindi", "aagindi"}
RECURRING = {"jaisa", "same", "again", "phir", "maadhiri", "haage", "laaga", "laage"}
RESTART_OK = {"chalu", "start", "started", "running", "restart", "restarted", "shuru", "odudhu", "working", "fixed", "theek",
              "nadustondi", "nadustundi"}


def t(key: str, lang: str, **kw) -> str:
    tpl = TPL[key].get(lang) or TPL[key]["en"]
    return tpl.format(**kw)


def extract_symptoms(text: str) -> str:
    toks = set(tokenize(text))
    found = [label for need, label in SYMPTOMS if need <= toks]
    if any(l.endswith(" slipping") for l in found):
        found = [l for l in found if l != "slipping"]
    if toks & STOPPED:
        found.append("machine stopped")
    out = ", ".join(dict.fromkeys(found)) or text.strip()[:120]
    if toks & RECURRING:
        out += " (technician: same as last time)"
    return out


class OfflineAgent:
    mode = "offline"

    def __init__(self, session: AgentSession, toolbox: Toolbox):
        self.s = session
        self.tools = toolbox
        self.stage = "need_asset" if not session.work_order_id else "await_restart"
        self.ctx: dict = {}
        self.safety_said: set[str] = set()

    def greet(self) -> str:
        return t("greet", self.s.language, name=self.s.actor.name.split()[0])

    @property
    def lang(self) -> str:
        return self.s.language if self.s.language in TPL["greet"] else "en"

    def handle(self, text: str) -> str:
        if self.stage == "done" and text.strip():
            self.stage, self.ctx, self.s.work_order_id = "need_asset", {}, None
        handler = getattr(self, f"_on_{self.stage}")
        reply = handler(text)
        hold = self.s.safety_hold
        new = [h for h in (hold or {}).get("hazards", []) if h not in self.safety_said]
        if new:  # safety before anything else, the first time each hazard is heard (services/safety.py)
            from app.services.safety import HAZARDS

            self.safety_said.update(new)
            reply = t("safety_first", self.lang, msg=" ".join(HAZARDS[h].instruction for h in new)) + " " + reply
        return reply

    # ---- stages
    def _on_need_asset(self, text: str) -> str:
        r = self.tools.call("identify_asset", {"spoken_reference": text})
        if r["status"] == "ok":
            return self._open(r["asset"]["code"], text)
        if r["status"] == "needs_clarification":
            self.ctx["symptom_text"] = text
            self.ctx["candidates"] = r["candidates"]
            self.stage = "choose_asset"
            opts = "; ".join(f"{c['code']} {c['name']} ({c['line']})" for c in r["candidates"])
            return t("ambiguous", self.lang, n=len(r["candidates"]), options=opts)
        return t("not_found", self.lang)

    def _on_choose_asset(self, text: str) -> str:
        cands = self.ctx.get("candidates", [])
        comp = compact_code(text)
        line = extract_line_number(text) or next((tok for tok in tokenize(text) if tok.isdigit()), None)
        norm = normalize(text)
        pick = next((c for c in cands if compact_code(c["code"]) in comp), None)
        pick = pick or next((c for c in cands if line and (c["line"] or "").endswith(f" {line}")), None)
        pick = pick or next((c for c in cands if any(w in norm for w in normalize(c["name"]).split() if len(w) > 4)), None)
        if not pick:
            r = self.tools.call("identify_asset", {"spoken_reference": f"{text} {self.ctx.get('symptom_text', '')}"})
            if r["status"] == "ok":
                pick = r["asset"]
        if not pick:
            opts = "; ".join(f"{c['code']} ({c['line']})" for c in cands)
            return t("ambiguous", self.lang, n=len(cands), options=opts)
        return self._open(pick["code"], self.ctx.get("symptom_text", text) + " " + text)

    def _open(self, code: str, text: str) -> str:
        symptoms = extract_symptoms(text)
        r = self.tools.call("report_breakdown", {"asset_code": code, "symptoms": symptoms, "severity": "high"})
        if r["status"] != "ok":
            return t("error", self.lang, msg=r["message"])
        snap = self.s.snapshot()
        wo = snap["work_order"]
        self.ctx["symptoms"] = symptoms
        self.ctx["raw"] = text
        if wo["state"] in ("APPROVAL_PENDING",):
            self.stage = "await_approval"
            return t("pending_approval", self.lang, approver=(snap.get("approval") or {}).get("assigned_to_name", "approver"))
        if wo["state"] in ("RESTART_PENDING", "EXECUTED"):
            self.stage = "await_restart"
            return t("wait_restart", self.lang)
        self.stage = "offer_history"
        return t("asset_found", self.lang, line=wo["line_name"], code=wo["asset_code"], name=wo["asset_name"], symptom=symptoms.split(" (")[0],
                 wo=wo["number"])

    def _on_offer_history(self, text: str) -> str:
        if not (is_yes(text) or is_no(text)):
            return t("unclear", self.lang)
        speak = ""
        if is_yes(text):
            h = self.tools.call("get_maintenance_history", {})
            recs = h.get("records") or []
            if recs:
                r0 = recs[0]
                part = ", ".join(f"{p['part_number']}" for p in r0["parts"]) or "-"
                speak += t("history", self.lang, date=_date(r0["date"]), cause=r0["cause"], action=r0["action"], part=part)
            else:
                speak += t("no_history", self.lang)
        d = self.tools.call("suggest_diagnosis", {"symptoms": f"{self.ctx.get('symptoms', '')} {self.ctx.get('raw', '')}"})
        cands = d.get("candidates") or []
        if not cands:
            self.stage = "await_restart"
            return speak + t("no_diagnosis", self.lang)
        top = cands[0]
        parts = [p["part_number"] for p in top["parts"]][:1]
        rec = self.tools.call("record_diagnosis", {"cause_code": top["cause_code"], "recommended_action": top["recommended_action"],
                                                   "part_numbers": parts})
        if rec["status"] != "ok":
            return speak + t("error", self.lang, msg=rec["message"])
        speak += t("diagnosis", self.lang, cause=top["cause"], safety=top.get("safety") or "-")
        if not parts:
            self.stage = "await_restart"
            return speak + t("no_part", self.lang)
        return speak + self._stock_step(parts[0], top["parts"][0].get("quantity", 1))

    def _stock_step(self, part: str, qty: int) -> str:
        inv = self.tools.call("check_inventory", {"part_number": part, "quantity": qty})
        if inv["status"] != "ok":
            return t("error", self.lang, msg=inv["message"])
        self.ctx.update(part=inv["part_number"], qty=qty, suppliers=inv["suppliers"])
        loc = inv["locations"][0] if inv["locations"] else {"location": "-", "last_counted": "-"}
        if inv["sufficient"]:
            self.stage = "offer_reserve"
            return t("stock_ok", self.lang, part=inv["part_number"], spoken=inv["spoken_part_number"], avail=f"{inv['available']:g}",
                     location=loc["location"], counted=_date(loc.get("last_counted") or ""))
        sup = inv["suppliers"][0] if inv["suppliers"] else None
        self.stage = "offer_purchase"
        self.ctx["supplier"] = None
        return t("stock_none", self.lang, part=inv["part_number"], spoken=inv["spoken_part_number"], avail=f"{inv['available']:g}",
                 counted=_date(loc.get("last_counted") or ""), supplier=sup["supplier"] if sup else "-",
                 price=sup["price_text"] if sup else "-", lead=sup["lead_time_days"] if sup else "-")

    def _on_offer_reserve(self, text: str) -> str:
        toks = set(tokenize(text))
        if toks & {"khaali", "khali", "empty"}:  # "Nahi, khaali hai" -> physical bin is empty
            m = self.tools.call("report_stock_mismatch", {"part_number": self.ctx["part"], "physical_count": 0})
            pre = t("mismatch", self.lang, part=self.ctx["part"]) if m["status"] == "ok" else ""
            return pre + self._stock_step(self.ctx["part"], self.ctx["qty"])
        if is_yes(text):
            return self._propose("propose_reservation", {"part_number": self.ctx["part"], "quantity": self.ctx["qty"]})
        if is_no(text):
            self.stage = "await_restart"
            return t("declined", self.lang)
        return t("unclear", self.lang)

    def _on_offer_purchase(self, text: str) -> str:
        if is_yes(text):
            args = {"part_number": self.ctx["part"], "quantity": self.ctx["qty"], "heard": text}
            toks = set(tokenize(text))
            if self.ctx.get("supplier"):
                args["supplier"] = self.ctx["supplier"]
            elif "oem" in toks or "company" in toks:
                args["supplier"] = "oem"
            return self._propose("propose_purchase_request", args)
        if is_no(text):
            self.stage = "await_restart"
            return t("declined", self.lang)
        return t("unclear", self.lang)

    def _propose(self, tool: str, args: dict) -> str:
        r = self.tools.call(tool, args)
        if r["status"] != "ok":
            return t("error", self.lang, msg=r["message"])
        self.stage = "confirm"
        return t("readback", self.lang, readback=r["readback"])

    def _on_confirm(self, text: str) -> str:
        if is_no(text):
            self.tools.call("cancel_pending_action", {"reason": text})
            self.stage = "await_restart" if self.ctx.get("restart_proposed") else "offer_history_done"
            return t("cancelled", self.lang)
        if not is_yes(text):
            return t("unclear", self.lang)
        r = self.tools.call("confirm_pending_action", {"technician_words": text})
        if r["status"] != "ok":
            return t("error", self.lang, msg=r["message"])
        return self._after_commit(r)

    def _after_commit(self, r: dict) -> str:
        res = r.get("result")
        snap = self.s.snapshot()
        wo = snap["work_order"]
        if res == "reserved":
            self.stage = "await_restart"
            return t("reserved", self.lang, part=self.ctx.get("part"), location=r.get("location"))
        if res == "approval_requested":
            self.stage = "await_approval"
            a = snap["approval"]
            return t("approval_sent", self.lang, amount=inr(a["amount"]), reason=a["escalation_reason"], approver=a["assigned_to_name"],
                     role=_role(a["required_role"]))
        if res == "purchase_request_created":
            self.stage = "await_restart"
            return t("pr_created", self.lang, pr=r["purchase_request_number"], amount=inr(snap["purchase_requests"][-1]["amount"]))
        if res == "closed":
            self.stage = "done"
            s = wo.get("summary") or {}
            return t("closed", self.lang, wo=wo["number"], cause=s.get("cause"), parts=s.get("parts"),
                     downtime=format_duration(wo.get("downtime_minutes") or 0))
        if res == "restart_failed":
            self.stage = "need_rediagnosis"
            return t("restart_failed", self.lang)
        return r["message"]

    def _on_offer_history_done(self, text: str) -> str:
        # after a cancel: allow re-planning or restart
        if set(tokenize(text)) & RESTART_OK:
            return self._on_await_restart(text)
        if self.ctx.get("part"):
            return self._stock_step(self.ctx["part"], self.ctx.get("qty", 1))
        return t("wait_restart", self.lang)

    def _on_need_rediagnosis(self, text: str) -> str:
        self.ctx["symptoms"] = extract_symptoms(text)
        self.stage = "offer_history"
        return self._on_offer_history("haan")

    def _on_await_approval(self, text: str) -> str:
        st = self.tools.call("get_work_order_status", {})
        a = st.get("approval") or {}
        if a.get("status") == "approved":
            self.stage = "await_restart"
            return self._on_await_restart(text) if set(tokenize(text)) & RESTART_OK else t("wait_restart", self.lang)
        return t("pending_approval", self.lang, approver=a.get("approver", "approver"))

    def _on_await_restart(self, text: str) -> str:
        toks = set(tokenize(text))
        if not toks & RESTART_OK and not is_no(text):
            return t("wait_restart", self.lang)
        failed = is_no(text) or bool(toks & {"fail", "failed"})
        args: dict = {"restart_ok": not failed}
        if failed:
            args["notes"] = text
        r = self.tools.call("propose_restart_record", args)
        if r["status"] != "ok":
            return t("error", self.lang, msg=r["message"])
        self.ctx["restart_proposed"] = True
        self.stage = "confirm"
        return t("readback", self.lang, readback=r["readback"])

    def _on_done(self, text: str) -> str:  # pragma: no cover - handled in handle()
        return self.greet()

    # ---- asynchronous events (approval decided while waiting)
    def on_event(self, ev: dict) -> str | None:
        if ev.get("type") != "approval.decided" or ev.get("work_order_id") != self.s.work_order_id:
            return None
        if ev["decision"] == "approved":
            self.stage = "await_restart"
            return t("approved", self.lang, approver=ev.get("decided_by"), pr=ev.get("purchase_request_number") or "-")
        alt = ""
        sups = [s for s in self.ctx.get("suppliers", [])]
        snap = self.s.snapshot()
        used = (snap.get("approval") or {}).get("context", {}).get("supplier")
        other = next((s for s in sups if s["supplier"] != used), None)
        if other:
            self.ctx["supplier"] = other["supplier"]
            alt = t("alt_supplier", self.lang, supplier=other["supplier"], price=other["price_text"], lead=other["lead_time_days"])
            self.stage = "offer_purchase"
        else:
            self.stage = "offer_history_done"
        return t("rejected", self.lang, approver=ev.get("decided_by"), reason=ev.get("reason") or "-", alt=alt)


def _date(iso: str) -> str:
    if not iso or len(iso) < 10:
        return "-"
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    return f"{int(iso[8:10])} {months[int(iso[5:7]) - 1]}"


def _role(role: str) -> str:
    return {"supervisor": "Supervisor", "maintenance_head": "Maintenance Head", "plant_admin": "Plant Admin"}.get(role, role)
