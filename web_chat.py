"""
MeraAI - web_chat.py (browser wala ghar)
=========================================
Localhost par ChatGPT jaisa chat page + Sikhao page. Sirf Python ki
apni library (stdlib) use hoti hai, koi bahari library nahi.

Chalao:
    python web_chat.py
Phir browser me kholo:
    http://localhost:8765           -> Home chat page
    http://localhost:8765/sikhao    -> Sikhao page (QA daalo, data upload, training)

Jawab kaise banta hai (teeno mila kar, refined):
  1. Pakki yaad (facts.txt)        - personal baatein, sabse pehle
  2. QA yaad (qa_data.txt)         - 5,350+ sawal-jawab, spelling sudhaar ke saath
  3. Tumhara upload kiya data      - memory/uploads + index, turant search hota hai
  4. Online (Wikipedia)            - jawab na mile ya verify karna ho to,
                                     source link ke saath
Har jawab ke saath source dikhta hai, taaki pata chale jawab kahan se aaya.

Seekhna do raftaar par hai:
  - Turant yaad: QA/upload judte hi lookup se jawab milne lagta hai.
  - Background training: Sikhao page ka button auto_learn.py --once
    peeche chalata hai, chat rukti nahi.

Files (purane format bilkul waisi hi):
  qa_data.txt, facts.txt, chat_log.txt, internet_data.txt,
  memory/photo_index.txt (stamp | naam | pehchan)
  memory/uploads/ + memory/upload_index.jsonl (naya, upload ke liye)
  uploaded_data.txt (upload ka saaf text, training ke liye)

Dhyaan: ye page sirf tumhare computer (127.0.0.1) par khulta hai,
bahar se koi nahi aa sakta. Online sirf Wikipedia se text aata hai,
code aur model 100% tumhara original rehta hai.
"""

import base64
import csv
import difflib
import io
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765

QA_FILE = "qa_data.txt"
FACTS_FILE = "facts.txt"
CHAT_LOG = "chat_log.txt"
INTERNET_FILE = "internet_data.txt"
UPLOADED_TEXT = "uploaded_data.txt"
UPLOAD_DIR = os.path.join("memory", "uploads")
UPLOAD_INDEX = os.path.join("memory", "upload_index.jsonl")
PHOTO_DIR = os.path.join("memory", "images")
PHOTO_INDEX = os.path.join("memory", "photo_index.txt")
TRAIN_LOG = "web_train.log"

MAX_BODY = 25 * 1024 * 1024          # 25 MB se bada upload nahi
MAX_TEXT_CHARS = 2_000_000           # ek file se itna hi text index hoga
CHUNK_CHARS = 800

GREETINGS = {
    "hi": "Hello dost, kaise ho?",
    "hello": "Hello, main MeraAI hu. Kya haal hai?",
    "namaste": "Namaste Shiv, main MeraAI hu. Tum kaise ho?",
    "kese ho": "Main theek hu, dhanyavaad. Tum kese ho?",
    "kaise ho": "Main bilkul theek hu. Tum batao, tum kaise ho?",
    "tum kidhar rehte ho": "Main tumhare computer ke andar rehta hu.",
    "tum kahan rehte ho": "Main tumhare computer me rehta hu, internet par nahi.",
    "bye": "Bye dost, phir milenge.",
    "shukriya": "Koi baat nahi dost, khushi hui madad karke.",
    "dhanyavaad": "Dhanyavaad tumhara, tumne mujhe banaya hai.",
}
SYNONYMS = {
    "capital": "rajdhani", "india": "bharat", "water": "paani",
    "year": "saal", "days": "din", "brain": "dimaag",
    "meaning": "matlab", "multiply": "guna", "add": "jod",
    "subtract": "ghata",
}
STOP_QA = {"hai", "kya", "ka", "ki", "ke", "me", "kahan", "kitne",
           "kise", "mera", "mujhe", "hota", "hoti", "hote", "par",
           "aur", "kyun", "kyu", "batao", "gaya", "gayi", "tha",
           "thi", "hua", "hui", "se", "ko", "ne", "bhi", "to", "hain"}
STOP_FACT = {"hai", "kya", "ka", "ki", "ke", "me", "mujhe", "tum",
             "mera", "meri"}
# Online search ke liye sawal ke faltu shabd hata do
STOP_SEARCH = STOP_QA | {
    "batao", "bata", "samjhao", "kyun", "kyu", "kaise", "kese",
    "kab", "kaun", "kis", "kiski", "kiska", "hain", "tha", "thi",
    "the", "aur", "ya", "par", "se", "ko", "ne", "bhi", "to",
    "banaya", "banayi", "gaya", "gayi", "hua", "hui", "hoga",
    "chahiye", "karke", "karne", "wala", "wali", "wale", "matlab",
    "what", "is", "the", "of", "in", "a", "an", "who", "when",
    "where", "why", "how", "tell", "me", "about", "please",
}

# Hinglish shabd Wikipedia (English) par nahi milte, isliye aam shabdon
# ka English roop search me use hota hai. Jawab ke saath source dikhta hai.
HINGLISH_EN = {
    "bharat": "india", "rajdhani": "capital", "paani": "water",
    "mangal": "mars", "grah": "planet", "suraj": "sun", "chaand": "moon",
    "chand": "moon", "dharti": "earth", "prithvi": "earth",
    "vigyaan": "science", "vigyan": "science", "itihaas": "history",
    "itihas": "history", "bhugol": "geography", "ganit": "mathematics",
    "jeev": "life", "janwar": "animal", "ped": "tree", "phool": "flower",
    "nadi": "river", "pahaad": "mountain", "pahad": "mountain",
    "samundar": "ocean", "sagar": "ocean", "hawa": "air", "aag": "fire",
    "bijli": "electricity", "roshni": "light", "awaaz": "sound",
    "shareer": "body", "dil": "heart", "dimaag": "brain",
    "khoon": "blood", "haddi": "bone", "bimari": "disease",
    "dawai": "medicine", "sehat": "health", "khaana": "food",
    "khana": "food", "shahar": "city", "gaon": "village",
    "desh": "country", "raja": "king", "rani": "queen",
    "yuddh": "war", "ladai": "war", "aazaadi": "independence",
    "azadi": "independence", "sarkar": "government", "khel": "sport",
    "cricket": "cricket", "padhai": "education", "school": "school",
    "computer": "computer", "mobile": "mobile phone",
    "antariksh": "space", "taara": "star", "tara": "star",
    "mausam": "weather", "baarish": "rain", "barish": "rain",
    "garmi": "heat", "sardi": "cold", "urja": "energy",
    "bhasha": "language", "hindi": "hindi", "angrezi": "english",
    "sangeet": "music", "film": "film", "kitaab": "book",
    "kitab": "book", "lekhak": "writer", "kavi": "poet",
    "pradhanmantri": "prime minister", "rashtrapati": "president",
    "jhanda": "flag", "rashtriya": "national", "sabse": "largest",
    "bada": "big", "badi": "big", "chhota": "small", "pehla": "first",
    "avishkar": "invention", "khoj": "discovery", "machine": "machine",
    "gaadi": "car", "train": "train", "hawai": "aircraft",
    "jahaz": "ship", "pul": "bridge", "mandir": "temple",
    "masjid": "mosque", "girja": "church", "tyohar": "festival",
    "diwali": "diwali", "holi": "holi", "eid": "eid",
}

_lock = threading.Lock()
_qa_cache = {"mtime": None, "pairs": [], "vocab": set()}
_train_proc = {"proc": None, "started": None, "mode": None}


# ---------------------------------------------------------------- shabd
def clean_word(w):
    return w.strip("?.,!:;\"'()[]{}").lower()


def qa_seq(text):
    """Shabd kram ke saath: '10 ghata 5' aur '5 ghata 10' alag rahein."""
    seq = []
    for w in text.split():
        w = clean_word(w)
        if (len(w) >= 2 or w.isdigit()) and w not in STOP_QA:
            seq.append(SYNONYMS.get(w, w))
    return seq


def word_set(text, stop=STOP_QA, min_len=2):
    out = set()
    for w in text.split():
        w = clean_word(w)
        if (len(w) >= min_len or w.isdigit()) and w not in stop:
            out.add(SYNONYMS.get(w, w))
    return out


def numbers_in(text):
    return set(re.findall(r"-?\d+(?:\.\d+)?", text or ""))


def similarity(a, b):
    wa, wb = word_set(a), word_set(b)
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / max(1, len(wa | wb))


# ---------------------------------------------------------------- QA yaad
def load_qa():
    """qa_data.txt ek baar padho, file badle to dobara padho."""
    if not os.path.exists(QA_FILE):
        return [], set()
    mtime = os.path.getmtime(QA_FILE)
    with _lock:
        if _qa_cache["mtime"] == mtime:
            return _qa_cache["pairs"], _qa_cache["vocab"]
        pairs, vocab = [], set()
        with open(QA_FILE, encoding="utf-8", errors="ignore") as f:
            lines = [ln.strip() for ln in f if ln.strip()]
        for i in range(len(lines) - 1):
            if lines[i].lower().startswith("sawal:") and \
                    lines[i + 1].lower().startswith("jawab:"):
                q = lines[i][6:].strip()
                a = lines[i + 1][6:].strip()
                pairs.append((q, a, qa_seq(q)))
                vocab |= set(qa_seq(q))
        _qa_cache.update(mtime=mtime, pairs=pairs, vocab=vocab)
        return pairs, vocab


def qa_answer(prompt):
    """(jawab, exact_hai) ya (None, False). Spelling galti bhi sudharti hai."""
    pairs, vocab = load_qa()
    if not pairs:
        return None, False
    seq = qa_seq(prompt)
    fixed = []
    for w in seq:
        if w in vocab or w.isdigit():
            fixed.append(w)
        else:
            close = difflib.get_close_matches(w, vocab, n=1, cutoff=0.8)
            fixed.append(close[0] if close else w)
    seq, words = fixed, set(fixed)
    best, best_rank = None, (0, 0, 0.0, 0)
    for _q, a, q_seq in pairs:
        q_words = set(q_seq)
        score = len(words & q_words)
        # Kamzor match (sirf aam shabd mile) jawab nahi banega -
        # sawal ke aadhe se zyada khaas shabd milne chahiye.
        if (score >= 2 and score / max(1, len(q_words)) >= 0.5) or \
                (score == 1 and len(words) == 1 and len(q_words) == 1):
            exact = 1 if q_seq == seq else 0
            rank = (exact, score, score / max(1, len(q_words)), -len(q_words))
            if rank > best_rank:
                best, best_rank = a, rank
    return best, bool(best_rank[0])


def append_qa(question, answer):
    with _lock:
        with open(QA_FILE, "a", encoding="utf-8") as f:
            f.write(f"Sawal: {question.strip()}\nJawab: {answer.strip()}\n")
    _qa_cache["mtime"] = None


# ---------------------------------------------------------------- pakki yaad
def fact_answer(prompt):
    if not os.path.exists(FACTS_FILE):
        return None
    with open(FACTS_FILE, encoding="utf-8", errors="ignore") as f:
        lines = [ln.strip() for ln in f if ln.strip()]
    prompt_words = {clean_word(w) for w in prompt.split()
                    if len(clean_word(w)) > 2} - STOP_FACT
    best, best_score = None, 0
    for line in lines:
        if "Jawab:" in line:
            sawal, jawab = line.split("Jawab:", 1)
            sawal_words = {clean_word(w) for w in sawal.split()
                           if len(clean_word(w)) > 2} - STOP_FACT
            score = len(prompt_words & sawal_words)
            if score > best_score:
                best, best_score = jawab.strip(), score
        elif best is None and "naam" in prompt.lower() \
                and "naam" in line.lower() and "Sawal" not in line:
            jawab_line = line
            for purana, naya in (("Mera ", "Tumhara "), ("mera ", "tumhara "),
                                 ("Meri ", "Tumhari "), ("meri ", "tumhari ")):
                if jawab_line.startswith(purana):
                    jawab_line = naya + jawab_line[len(purana):]
                    break
            best, best_score = jawab_line, 1
    return best if best and best_score >= 1 else None


def append_fact(question, answer):
    with _lock:
        with open(FACTS_FILE, "a", encoding="utf-8") as f:
            f.write(f"Sawal: {question.strip()} Jawab: {answer.strip()}\n")


# ---------------------------------------------------------------- upload data
def load_upload_index():
    chunks = []
    if os.path.exists(UPLOAD_INDEX):
        with open(UPLOAD_INDEX, encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        chunks.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
    return chunks


def upload_search(prompt, limit=2):
    """Upload kiye data me se sabse milte-julte hisse lao."""
    words = word_set(prompt)
    if not words:
        return []
    scored = []
    for ch in load_upload_index():
        cw = word_set(ch.get("text", ""))
        score = len(words & cw)
        if score >= 2 or (score == 1 and len(words) == 1):
            scored.append((score / max(1, len(words)), score, ch))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [{"text": c["text"].strip(), "file": c.get("file", "?")}
            for _r, _s, c in scored[:limit]]


def extract_text(name, raw_bytes):
    """txt/md seedha, csv ko padhne layak lines me badlo."""
    text = raw_bytes.decode("utf-8", errors="ignore")
    if name.lower().endswith(".csv"):
        rows = []
        try:
            for row in csv.reader(io.StringIO(text)):
                cells = [c.strip() for c in row if c.strip()]
                if cells:
                    rows.append(", ".join(cells))
            text = "\n".join(rows)
        except csv.Error:
            pass
    return text[:MAX_TEXT_CHARS]


def chunk_text(text):
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks, buf = [], ""
    for p in paras or [text]:
        if len(buf) + len(p) + 1 <= CHUNK_CHARS:
            buf = (buf + "\n" + p).strip()
        else:
            if buf:
                chunks.append(buf)
            while len(p) > CHUNK_CHARS:
                chunks.append(p[:CHUNK_CHARS])
                p = p[CHUNK_CHARS:]
            buf = p
    if buf:
        chunks.append(buf)
    return [c for c in chunks if len(c) >= 20]


def save_upload(name, raw_bytes):
    """File rakho, index banao, QA mile to QA yaad me bhi jodo."""
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename(name)) or "data.txt"
    if not safe.lower().endswith((".txt", ".md", ".csv")):
        return None, "Sirf .txt, .md ya .csv file chalegi."
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    saved_name = f"{stamp}_{safe}"
    with open(os.path.join(UPLOAD_DIR, saved_name), "wb") as f:
        f.write(raw_bytes)
    text = extract_text(safe, raw_bytes)
    index_text = "\n".join(
        ln for ln in text.splitlines()
        if not ln.strip().lower().startswith(("sawal:", "jawab:")))
    chunks = chunk_text(index_text)
    with _lock:
        with open(UPLOAD_INDEX, "a", encoding="utf-8") as f:
            for ch in chunks:
                f.write(json.dumps({"file": safe, "saved": saved_name,
                                    "text": ch}, ensure_ascii=False) + "\n")
        with open(UPLOADED_TEXT, "a", encoding="utf-8") as f:
            f.write(f"\n[{safe} - {stamp}]\n{text}\n")
    # File me Sawal/Jawab jode hon to turant QA yaad me bhi aa jayein
    qa_found = 0
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    for i in range(len(lines) - 1):
        if lines[i].lower().startswith("sawal:") and \
                lines[i + 1].lower().startswith("jawab:"):
            append_qa(lines[i][6:], lines[i + 1][6:])
            qa_found += 1
    return {"file": safe, "chars": len(text), "chunks": len(chunks),
            "qa_found": qa_found}, None


# ---------------------------------------------------------------- online
def search_query(prompt):
    words = [clean_word(w) for w in prompt.split()]
    keep = [HINGLISH_EN.get(w, w) for w in words
            if len(w) >= 2 and w not in STOP_SEARCH]
    return " ".join(keep) or prompt.strip()


def wikipedia_search(prompt, timeout=8):
    """Wikipedia (pehle Hindi, phir English) se jawab + source lao.
    Internet na ho to None - chat bina online ke bhi chalti hai."""
    query = search_query(prompt)
    # Devanagari sawal Hindi Wikipedia par, Hinglish/English sawal
    # English Wikipedia par pehle - wahan sahi page milne ke chance zyada.
    langs = ("hi", "en") if re.search(r"[\u0900-\u097F]", prompt) \
        else ("en", "hi")
    for lang in langs:
        params = urllib.parse.urlencode({
            "action": "query", "format": "json", "generator": "search",
            "gsrsearch": query, "gsrlimit": "3", "prop": "extracts|info",
            "exintro": "1", "explaintext": "1", "inprop": "url",
        })
        url = f"https://{lang}.wikipedia.org/w/api.php?{params}"
        req = urllib.request.Request(
            url, headers={"User-Agent": "MeraAI-local/1.0 (personal project)"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
        except Exception:
            continue
        pages = (data.get("query") or {}).get("pages") or {}
        # Wikipedia khud rank deta hai (index 1 = sabse upar).
        ranked = sorted(pages.values(), key=lambda pg: pg.get("index", 99))
        for page in ranked:
            extract = (page.get("extract") or "").strip()
            if len(extract) < 40:
                continue
            return {"title": page.get("title", ""),
                    "text": re.sub(r"\s+", " ", extract)[:900],
                    "url": page.get("fullurl", ""), "lang": lang}
    return None


def remember_online(prompt, online):
    """Online jawab internet_data.txt me rakho (daily_learn wala format),
    taaki all-data training me ye bhi seekha jaye. Dobara na jude."""
    marker = f"Sawal: {prompt.strip()}"
    try:
        if os.path.exists(INTERNET_FILE):
            with open(INTERNET_FILE, encoding="utf-8", errors="ignore") as f:
                if marker in f.read():
                    return
        with _lock:
            with open(INTERNET_FILE, "a", encoding="utf-8") as f:
                f.write(f"{marker}\nJawab: {online['text']} "
                        f"(Source: {online['url']})\n")
    except OSError:
        pass


def verify_answer(question, user_answer, online=None, local=None):
    """User ke jawab ko online + local yaad se milao.
    Verdict: sahi / aadha / alag / verify_nahi_hua."""
    refs = []
    if online:
        refs.append(("online", online["text"]))
    if local:
        refs.append(("yaad", local))
    if not refs:
        return {"verdict": "verify_nahi_hua",
                "detail": "Online ya yaad me is sawal ka jawab nahi mila, "
                          "isliye verify nahi ho paya."}
    user_nums = numbers_in(user_answer)
    q_words = word_set(question)
    best_sim, best_src = 0.0, refs[0][0]
    num_conflict = False
    for src, ref in refs:
        uw = word_set(user_answer) - q_words
        rw = word_set(ref) - q_words
        sim = len(uw & rw) / max(1, min(len(uw), len(rw))) \
            if uw and rw else 0.0
        if sim > best_sim:
            best_sim, best_src = sim, src
        ref_nums = numbers_in(ref)
        if user_nums and ref_nums and not (user_nums & ref_nums):
            num_conflict = True
    if num_conflict and best_sim < 0.6:
        verdict = "alag"
        detail = "Tumhare jawab ke number online/yaad wale jawab se nahi milte."
    elif best_sim >= 0.45:
        verdict = "sahi"
        detail = f"Tumhara jawab {best_src} wale jawab se milta hai."
    elif best_sim >= 0.2:
        verdict = "aadha"
        detail = f"Tumhara jawab {best_src} wale jawab se kuch-kuch milta hai."
    else:
        verdict = "alag"
        detail = f"Tumhara jawab {best_src} wale jawab se alag lag raha hai."
    return {"verdict": verdict, "detail": detail,
            "similarity": round(best_sim, 2)}


# ---------------------------------------------------------------- jawab banana
def photos_answer():
    if os.path.exists(PHOTO_INDEX):
        rows = [ln.strip().split("|")[-1].strip()
                for ln in open(PHOTO_INDEX, encoding="utf-8", errors="ignore")
                if ln.strip()]
        if rows:
            return (f"Meri photo yaad me {len(rows)} photos hain: "
                    + ", ".join(rows[-10:]))
    return "Photo yaad abhi khaali hai."


def khabrein_answer():
    if os.path.exists(INTERNET_FILE):
        headlines = []
        with open(INTERNET_FILE, encoding="utf-8", errors="ignore") as f:
            for ln in f:
                ln = ln.strip()
                if ln.lower().startswith("jawab:"):
                    headlines.append(ln[6:].strip())
        if headlines:
            step = max(1, len(headlines) // 10)
            picked = headlines[::step][:10]
            return "Aaj ki kuch khabrein:\n- " + "\n- ".join(picked)
    return "Abhi koi khabar nahi aayi hai. Menu me 7 dabakar khabrein lao."


def build_answer(prompt, use_online=True):
    """Teeno source mila kar refined jawab + sources ki list."""
    low = prompt.strip().lower()
    greet = GREETINGS.get(low.strip("?.,! "))
    if greet:
        return greet, ["baatcheet"]
    if low in ("photos", "photo", "photo yaadein", "meri photos"):
        return photos_answer(), ["photo yaad"]
    if low in ("khabrein", "khabar", "aaj ki khabar", "aaj ki khabrein", "news"):
        return khabrein_answer(), ["internet_data.txt"]
    if low.startswith(("yaad karo", "yaad rakho", "remember")):
        baat = re.sub(r"^(yaad karo|yaad rakho|remember)\s*:?\s*", "",
                      prompt.strip(), flags=re.I)
        if not baat:
            return ("Kya yaad karna hai wo bhi batao. Jaise: "
                    "yaad karo: Mera naam Shiv hai"), []
        with _lock:
            with open(FACTS_FILE, "a", encoding="utf-8") as f:
                f.write(baat + "\n")
        return f"Pakki yaad me rakh liya: {baat}", ["pakki yaad (facts.txt)"]

    personal = any(clean_word(w) in ("mera", "meri", "mujhe")
                   for w in prompt.split())
    fact = fact_answer(prompt)
    qa, qa_exact = (None, False) if personal else qa_answer(prompt)
    uploaded = [] if personal else upload_search(prompt)

    # Online kab jayein: personal sawal par kabhi nahi. Exact QA jawab
    # (jaise ganit) par bhi nahi - wahan online sirf shor karega.
    online = None
    if use_online and not personal and not qa_exact and len(prompt.split()) >= 3:
        if fact is None and qa is None and not uploaded:
            online = wikipedia_search(prompt)          # jawab hi nahi hai
        elif len(prompt.split()) >= 4:
            online = wikipedia_search(prompt)          # refine/verify ke liye
    if online:
        remember_online(prompt, online)

    parts, sources = [], []
    main = fact or qa
    if main:
        parts.append(main)
        sources.append("pakki yaad" if fact else "QA yaad")
    for up in uploaded:
        if main and similarity(main, up["text"]) > 0.7:
            continue
        parts.append(f"Tumhare data se ({up['file']}): {up['text'][:500]}")
        sources.append(f"upload: {up['file']}")
    if online:
        if not main or similarity(main, online["text"]) <= 0.7:
            label = "Online se" if main else "Online se mila jawab"
            parts.append(f"{label} ({online['title']}): {online['text']}\n"
                         f"Source: {online['url']}")
            sources.append(f"Wikipedia ({online['lang']})")
    if not parts:
        if use_online and not personal:
            parts.append("Ye sawal abhi meri yaad me nahi hai aur online "
                         "bhi nahi mila. Sikhao page par jawab daal do, "
                         "main hamesha yaad rakhunga.")
        else:
            parts.append("Ye sawal abhi meri yaad me nahi hai. "
                         "'yaad karo:' likh kar sikha sakte ho, ya Sikhao "
                         "page par jawab daal do.")
    answer = "\n\n".join(parts)
    with _lock:
        with open(CHAT_LOG, "a", encoding="utf-8") as f:
            f.write(f"Sawal: {prompt.strip()}\nJawab: {answer}\n")
    return answer, sources


# ---------------------------------------------------------------- training
def training_status():
    proc = _train_proc["proc"]
    running = bool(proc and proc.poll() is None)
    tail = ""
    if os.path.exists(TRAIN_LOG):
        try:
            with open(TRAIN_LOG, encoding="utf-8", errors="ignore") as f:
                tail = "".join(f.readlines()[-12:])
        except OSError:
            pass
    return {"running": running, "mode": _train_proc["mode"],
            "started": _train_proc["started"], "log_tail": tail}


def start_training(mode="once"):
    """Background training: chat chalti rahegi, training peeche hogi."""
    if training_status()["running"]:
        return None, "Training pehle se chal rahi hai."
    if mode == "bpe":
        cmd, label = [sys.executable, "train_bpe.py"], "Shabd (BPE) model training"
        if not os.path.exists("train_bpe.py"):
            return None, "train_bpe.py nahi mili."
    elif mode == "all":
        cmd = [sys.executable, "auto_learn.py", "--all"]
        label = "Sab data ek saath (lambi training)"
        if not os.path.exists("mera_ai.pt"):
            return None, "mera_ai.pt nahi mili - pehle menu se training karo."
    else:
        cmd = [sys.executable, "auto_learn.py", "--once"]
        label = "Abhi train karo (100 steps)"
        if not os.path.exists("mera_ai.pt"):
            return None, "mera_ai.pt nahi mili - pehle menu se training karo."
    log_f = open(TRAIN_LOG, "a", encoding="utf-8")
    log_f.write(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}] {label} shuru\n")
    log_f.flush()
    proc = subprocess.Popen(cmd, stdout=log_f, stderr=subprocess.STDOUT)
    _train_proc.update(proc=proc, mode=label,
                       started=datetime.now().strftime("%H:%M:%S"))
    return label, None


def stats():
    pairs, _vocab = load_qa()
    uploads = load_upload_index()
    facts = 0
    if os.path.exists(FACTS_FILE):
        facts = sum(1 for ln in open(FACTS_FILE, encoding="utf-8",
                                     errors="ignore") if ln.strip())
    photos = 0
    if os.path.exists(PHOTO_INDEX):
        photos = sum(1 for ln in open(PHOTO_INDEX, encoding="utf-8",
                                      errors="ignore") if ln.strip())
    return {"qa": len(pairs), "facts": facts, "upload_chunks": len(uploads),
            "photos": photos, "training": training_status()}


# ---------------------------------------------------------------- pages
STYLE = """
*{box-sizing:border-box}body{font-family:system-ui,sans-serif;margin:0;
background:#0f1115;color:#e8e8e8}
header{display:flex;gap:16px;align-items:center;padding:14px 20px;
border-bottom:1px solid #2a2f3a;position:sticky;top:0;background:#0f1115}
header h1{font-size:19px;margin:0}header a{color:#8fd3ff;text-decoration:none}
main{max-width:820px;margin:0 auto;padding:16px}
#chat{display:flex;flex-direction:column;gap:10px;min-height:52vh}
.msg{max-width:85%;padding:11px 14px;border-radius:16px;white-space:pre-wrap;
line-height:1.5;word-wrap:break-word}
.me{align-self:flex-end;background:#1d4ed8;color:#fff;border-bottom-right-radius:4px}
.ai{align-self:flex-start;background:#1c212b;border:1px solid #2a2f3a;
border-bottom-left-radius:4px}
.src{font-size:12px;color:#9aa4b2;margin-top:6px}
.row{display:flex;gap:8px;margin-top:14px;flex-wrap:wrap;align-items:center}
input[type=text],textarea{flex:1;min-width:180px;padding:12px;border-radius:12px;
border:1px solid #2a2f3a;background:#171b23;color:#e8e8e8;font-size:15px}
button{padding:12px 18px;border-radius:12px;border:0;background:#16a34a;
color:#fff;cursor:pointer;font-size:15px}
button.sec{background:#2a2f3a}button:disabled{opacity:.5;cursor:wait}
.card{background:#171b23;border:1px solid #2a2f3a;border-radius:16px;
padding:16px;margin-bottom:16px}.card h2{margin:0 0 8px;font-size:17px}
.card p{color:#b8c0cc;line-height:1.5}.small{font-size:13px;color:#9aa4b2}
label{display:flex;gap:8px;align-items:center;color:#b8c0cc}
pre{background:#0b0d11;border:1px solid #2a2f3a;border-radius:12px;padding:12px;
overflow:auto;max-height:240px;white-space:pre-wrap}
"""

HOME_PAGE = """<!DOCTYPE html><html lang="hi"><head><meta charset="utf-8">
<title>MeraAI - Tumhara Apna AI</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>__STYLE__</style></head><body>
<header><h1>MeraAI</h1><a href="/">Chat</a><a href="/sikhao">Sikhao / Train</a>
<span class="small" id="stats"></span></header>
<main>
<div id="chat"><div class="msg ai">Namaste Shiv, main MeraAI hu - tumhara apna AI, tumhare computer ke andar. Sawal puchho, main apni yaad, tumhare data aur online teeno mila kar jawab dunga.</div></div>
<div class="row">
<input type="text" id="msg" placeholder="Sawal likho... (jaise: Bharat ki rajdhani kahan hai?)">
<button id="send" onclick="send()">Bhejo</button></div>
<div class="row">
<label><input type="checkbox" id="online" checked> Online mila kar jawab do</label>
<span class="small">photos / khabrein / yaad karo: ... bhi likh sakte ho</span></div>
<div class="row">
<input type="file" id="photo" accept="image/*">
<input type="text" id="desc" placeholder="Photo me kya hai? (pehchan)">
<button class="sec" onclick="uploadPhoto()">Photo yaad me jodo</button></div>
</main>
<script>
function add(text, cls, src){
  var d=document.createElement('div'); d.className='msg '+cls;
  d.textContent=text;
  if(src){var s=document.createElement('div');s.className='src';
    s.textContent='Source: '+src; d.appendChild(s);}
  document.getElementById('chat').appendChild(d);
  d.scrollIntoView({behavior:'smooth'});
}
async function send(){
  var m=document.getElementById('msg'); var q=m.value.trim(); if(!q)return;
  add(q,'me'); m.value='';
  var btn=document.getElementById('send'); btn.disabled=true; btn.textContent='Soch raha hu...';
  try{
    var r=await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({q:q,online:document.getElementById('online').checked})});
    var j=await r.json();
    add(j.a,'ai',(j.sources||[]).join(', '));
  }catch(e){ add('Kuch gadbad ho gayi: '+e,'ai'); }
  btn.disabled=false; btn.textContent='Bhejo'; m.focus();
}
document.getElementById('msg').addEventListener('keydown',function(e){
  if(e.key==='Enter')send();});
async function uploadPhoto(){
  var f=document.getElementById('photo').files[0];
  if(!f){alert('Pehle photo chuno');return;}
  var reader=new FileReader();
  reader.onload=async function(){
    var r=await fetch('/photo',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({name:f.name,data:reader.result,
        desc:document.getElementById('desc').value.trim()})});
    var j=await r.json(); add(j.a,'ai','photo yaad');
  };
  reader.readAsDataURL(f);
}
fetch('/status').then(function(r){return r.json();}).then(function(j){
  document.getElementById('stats').textContent=
    j.qa+' QA | '+j.facts+' pakki yaad | '+j.upload_chunks+' data hisse | '+j.photos+' photos';
});
</script></body></html>"""

SIKHAO_PAGE = """<!DOCTYPE html><html lang="hi"><head><meta charset="utf-8">
<title>MeraAI - Sikhao</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>__STYLE__</style></head><body>
<header><h1>MeraAI</h1><a href="/">Chat</a><a href="/sikhao">Sikhao / Train</a>
<span class="small" id="stats"></span></header>
<main>
<div class="card"><h2>1. Sawal-Jawab sikhao</h2>
<p>Jawab turant yaad me jud jayega - bina training ke hi chat me wahi jawab
milega. "Online verify" chuna ho to pehle online se mila kar batayega.</p>
<div class="row"><input type="text" id="q" placeholder="Sawal (jaise: Mangal grah par paani hai kya?)"></div>
<div class="row"><textarea id="a" rows="3" placeholder="Jawab (jaise: Mangal par barf ke roop me paani mila hai.)"></textarea></div>
<div class="row">
<label><input type="checkbox" id="verify" checked> Online se verify karo</label>
<label><input type="checkbox" id="pakki"> Pakki yaad (personal baat hai)</label>
<button onclick="sikhao(false)">Yaad me jodo</button></div>
<div id="qaResult"></div></div>

<div class="card"><h2>2. Apna data upload karo</h2>
<p>.txt, .md ya .csv file do - notes, kahani, padhai, kuch bhi. Data turant
index ho jayega aur chat me usi se jawab milega. File me Sawal:/Jawab: jode
hon to wo QA yaad me bhi jud jayenge.</p>
<div class="row"><input type="file" id="datafile" accept=".txt,.md,.csv">
<button onclick="uploadData()">Data jodo</button></div>
<div id="upResult"></div></div>

<div class="card"><h2>3. Background training</h2>
<p>Training peeche chalegi, chat rukegi nahi. Turant yaad lookup se kaam
chal jata hai; training se model ke andar bhi baat baith jati hai.</p>
<div class="row">
<button onclick="train('once')">Abhi train karo (100 steps)</button>
<button class="sec" onclick="train('all')">Sab data ek saath (lambi)</button>
<button class="sec" onclick="train('bpe')">Shabd (BPE) model training</button></div>
<div class="row"><span id="trainState" class="small"></span>
<button class="sec" onclick="refreshTrain()">Log dekho</button></div>
<pre id="trainLog"></pre></div>
</main>
<script>
function show(id, text){document.getElementById(id).innerHTML=
  '<p>'+text.replace(/</g,'&lt;').replace(/\\n/g,'<br>')+'</p>';}
async function sikhao(force){
  var q=document.getElementById('q').value.trim();
  var a=document.getElementById('a').value.trim();
  if(!q||!a){alert('Sawal aur jawab dono likho');return;}
  show('qaResult','Verify kar raha hu...');
  var r=await fetch('/sikhao/qa',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({q:q,a:a,force:force,
      verify:document.getElementById('verify').checked,
      pakki:document.getElementById('pakki').checked})});
  var j=await r.json();
  var text=j.message;
  if(j.online){text+='\\nOnline jawab ('+j.online.title+'): '+j.online.text+
    '\\nSource: '+j.online.url;}
  if(j.needs_confirm){
    text+='\\n\\nPhir bhi tumhara wala jawab hi rakhu?';
    document.getElementById('qaResult').innerHTML='<p>'+
      text.replace(/</g,'&lt;').replace(/\\n/g,'<br>')+'</p>'+
      '<button onclick="sikhao(true)">Haan, mera wala rakho</button>';
  }else{show('qaResult',text);}
  loadStats();
}
async function uploadData(){
  var f=document.getElementById('datafile').files[0];
  if(!f){alert('Pehle file chuno');return;}
  show('upResult','Data jud raha hai...');
  var reader=new FileReader();
  reader.onload=async function(){
    var r=await fetch('/sikhao/upload',{method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({name:f.name,data:reader.result})});
    var j=await r.json(); show('upResult',j.message); loadStats();
  };
  reader.readAsDataURL(f);
}
async function train(mode){
  var r=await fetch('/sikhao/train',{method:'POST',
    headers:{'Content-Type':'application/json'},body:JSON.stringify({mode:mode})});
  var j=await r.json(); show('trainState',j.message); refreshTrain();
}
async function refreshTrain(){
  var r=await fetch('/status'); var j=await r.json();
  document.getElementById('trainState').textContent=j.training.running?
    ('Training chal rahi hai: '+j.training.mode+' ('+j.training.started+' se)'):
    'Training abhi nahi chal rahi.';
  document.getElementById('trainLog').textContent=j.training.log_tail||'';
}
function loadStats(){
  fetch('/status').then(function(r){return r.json();}).then(function(j){
    document.getElementById('stats').textContent=
      j.qa+' QA | '+j.facts+' pakki yaad | '+j.upload_chunks+' data hisse | '+j.photos+' photos';
  });
}
loadStats(); refreshTrain();
setInterval(refreshTrain, 8000);
</script></body></html>"""


# ---------------------------------------------------------------- server
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_body(self, body, content_type, status=200):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, obj, status=200):
        self.send_body(json.dumps(obj, ensure_ascii=False),
                       "application/json; charset=utf-8", status)

    def read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            raise ValueError("File bahut badi hai (25 MB se zyada).")
        raw = self.rfile.read(length) if length else b"{}"
        return json.loads(raw.decode("utf-8", errors="ignore") or "{}")

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path in ("/", "/index.html"):
            self.send_body(HOME_PAGE.replace("__STYLE__", STYLE),
                           "text/html; charset=utf-8")
        elif path in ("/sikhao", "/sikhao/"):
            self.send_body(SIKHAO_PAGE.replace("__STYLE__", STYLE),
                           "text/html; charset=utf-8")
        elif path == "/status":
            self.send_json(stats())
        else:
            self.send_json({"error": "Ye page nahi hai."}, 404)

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        try:
            data = self.read_json()
        except (ValueError, json.JSONDecodeError) as e:
            self.send_json({"a": str(e), "message": str(e)}, 400)
            return
        try:
            if path == "/chat":
                q = (data.get("q") or "").strip()
                if not q:
                    self.send_json({"a": "Sawal likho pehle.", "sources": []})
                    return
                answer, sources = build_answer(q, bool(data.get("online", True)))
                self.send_json({"a": answer, "sources": sources})

            elif path == "/sikhao/qa":
                q = (data.get("q") or "").strip()
                a = (data.get("a") or "").strip()
                if not q or not a:
                    self.send_json({"message": "Sawal aur jawab dono likho."}, 400)
                    return
                online = wikipedia_search(q) if data.get("verify") else None
                local_qa, _exact = qa_answer(q)
                verdict = verify_answer(q, a, online=online,
                                        local=fact_answer(q) or local_qa)
                if data.get("verify") and verdict["verdict"] == "alag" \
                        and not data.get("force"):
                    self.send_json({
                        "message": "Ruko - verify me alag mila. " +
                                   verdict["detail"],
                        "verdict": verdict, "online": online,
                        "needs_confirm": True, "saved": False})
                    return
                if data.get("pakki"):
                    append_fact(q, a)
                    where = "pakki yaad (facts.txt)"
                else:
                    append_qa(q, a)
                    where = "QA yaad (qa_data.txt)"
                msg = f"Jud gaya {where} me. Ab chat me ye sawal puchho, " \
                      f"turant yahi jawab milega."
                if data.get("verify"):
                    msg += f" Verify: {verdict['verdict']} - {verdict['detail']}"
                self.send_json({"message": msg, "verdict": verdict,
                                "online": online, "saved": True,
                                "needs_confirm": False})

            elif path == "/sikhao/upload":
                name = data.get("name") or "data.txt"
                raw = base64.b64decode(
                    (data.get("data") or "").split(",", 1)[-1])
                info, err = save_upload(name, raw)
                if err:
                    self.send_json({"message": err}, 400)
                    return
                msg = (f"{info['file']} jud gayi: {info['chars']:,} characters, "
                       f"{info['chunks']} hisse index hue")
                if info["qa_found"]:
                    msg += f", {info['qa_found']} Sawal-Jawab QA yaad me bhi jude"
                msg += (". Ab chat me is data se sawal puchh sakte ho. "
                        "Model ke andar bithane ke liye background training "
                        "button dabao.")
                self.send_json({"message": msg, "info": info})

            elif path == "/sikhao/train":
                label, err = start_training(data.get("mode") or "once")
                if err:
                    self.send_json({"message": err}, 400)
                    return
                self.send_json({"message": f"{label} peeche shuru ho gayi. "
                                           f"Chat chalti rahegi, log neeche "
                                           f"dikhta rahega."})

            elif path == "/photo":
                name = data.get("name") or "photo.jpg"
                ext = os.path.splitext(name)[1].lower() or ".jpg"
                if ext not in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
                    self.send_json({"a": "Ye photo wali file nahi lagti."}, 400)
                    return
                os.makedirs(PHOTO_DIR, exist_ok=True)
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                saved = f"photo_{stamp}{ext}"
                raw = base64.b64decode(
                    (data.get("data") or "").split(",", 1)[-1])
                with open(os.path.join(PHOTO_DIR, saved), "wb") as f:
                    f.write(raw)
                desc = (data.get("desc") or "").strip() or \
                    "bina pehchan wali photo"
                with _lock:
                    with open(PHOTO_INDEX, "a", encoding="utf-8") as f:
                        f.write(f"{stamp} | {saved} | {desc}\n")
                self.send_json({"a": f"Photo yaad me jud gayi: {desc}"})
            else:
                self.send_json({"error": "Ye page nahi hai."}, 404)
        except Exception as e:  # page kabhi blank na ho, wajah dikhe
            self.send_json({"a": f"Kuch gadbad ho gayi: {e}",
                            "message": f"Kuch gadbad ho gayi: {e}"}, 500)


def main():
    threading.Thread(target=auto_restart_watch, daemon=True).start()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print("=" * 52)
    print("  MeraAI browser page tayyar hai")
    print(f"  Chat:   http://localhost:{PORT}")
    print(f"  Sikhao: http://localhost:{PORT}/sikhao")
    print("  Band karne ke liye is window me Ctrl+C dabao.")
    print("=" * 52)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nMeraAI page band ho gaya.")



def auto_restart_watch():
    """File badle to page khud restart ho jaye - Ctrl+C ki zaroorat nahi."""
    try:
        start_mtime = os.path.getmtime(__file__)
    except OSError:
        return
    while True:
        time.sleep(2)
        try:
            if os.path.getmtime(__file__) != start_mtime:
                print("Naya code mila, page khud restart ho raha hai...")
                os.execv(sys.executable, [sys.executable] + sys.argv)
        except OSError:
            pass

if __name__ == "__main__":
    main()
