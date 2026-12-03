/** Client mirror of the backend's app/services/language.detect_language (script first, then romanised marker words).
 *  It only labels what a transcript line looks like on screen; the backend decides the agent's reply language. */

export type LangCode = "hi" | "en" | "kn" | "ta" | "te";

const HINGLISH = new Set(["ka", "ke", "ki", "hai", "ho", "gaya", "gayi", "nahi", "haan", "kya", "band", "jaisa", "bhi", "raha", "rahi", "mein",
  "hua", "karo", "kar", "wala", "bada", "theek", "chalu", "mahine", "pichhle", "khaali", "ji"]);
const KANNADA = new Set(["ide", "illa", "aagide", "haudu", "dodda", "beku", "beda", "nintide", "nintu", "sari", "hoda", "tingalu", "haage"]);
const TAMIL = new Set(["irukku", "illai", "aama", "aam", "periya", "pochu", "aachu", "ninnuduchu", "vendaam", "odudhu", "maasam", "maadhiri", "pona",
  "iruku", "vanthiruchu", "vandhuduchu", "vandhurukku", "pannanum", "panrathu", "pannunga", "pannu", "enna", "entha",
  "romba", "aagala", "theriyala", "nikkudhu", "nikkuthu", "aayiduchu", "sollunga", "paarunga", "thavira"]);
const TELUGU = new Set(["undi", "ledu", "avunu", "pedda", "aagipoyindi", "aagindi", "ayyindi", "avutondi", "poyina", "nela", "laaga", "laage",
  "vaddu", "kaadu", "sare", "nadustondi", "nadustundi", "lo"]);

const DEVANAGARI = /[ऀ-ॿ]/;
const KANNADA_SCRIPT = /[ಀ-೿]/;
const TAMIL_SCRIPT = /[஀-௿]/;
const TELUGU_SCRIPT = /[ఀ-౿]/;
const ANY_INDIC = /[ऀ-ॿ஀-௿ఀ-౿ಀ-೿]/;

export function detectLanguage(text: string): LangCode {
  if (DEVANAGARI.test(text)) return "hi";
  if (KANNADA_SCRIPT.test(text)) return "kn";
  if (TAMIL_SCRIPT.test(text)) return "ta";
  if (TELUGU_SCRIPT.test(text)) return "te";
  const toks = new Set(text.toLowerCase().match(/[a-z]+/g) ?? []);
  const score = (s: Set<string>) => [...toks].filter((t) => s.has(t)).length;
  // same order as the backend's dict, so ties resolve the same way (Python max() keeps the first maximum)
  const scores: [LangCode, number][] = [["hi", score(HINGLISH)], ["kn", score(KANNADA)], ["ta", score(TAMIL)], ["te", score(TELUGU)]];
  let best = scores[0];
  for (const s of scores) if (s[1] > best[1]) best = s;
  return best[1] > 0 ? best[0] : "en";
}

const NAMES: Record<LangCode, string> = { hi: "Hindi", en: "English", kn: "Kannada", ta: "Tamil", te: "Telugu" };

export interface LanguageTag { code: LangCode; label: string; codeSwitched: boolean }

/** "Hinglish", "Kannada + English", "Tamil (romanised)", "English"... for a chip beside a transcript line. */
export function languageTag(text: string): LanguageTag {
  const code = detectLanguage(text);
  const native = ANY_INDIC.test(text);
  const latinWords = /[A-Za-z]{2,}/.test(text);
  if (code === "en") return { code, label: "English", codeSwitched: false };
  if (code === "hi" && !native) return { code, label: "Hinglish", codeSwitched: true };
  if (native && latinWords) return { code, label: `${NAMES[code]} + English`, codeSwitched: true };
  if (!native) return { code, label: `${NAMES[code]} (romanised)`, codeSwitched: true };
  return { code, label: NAMES[code], codeSwitched: false };
}
