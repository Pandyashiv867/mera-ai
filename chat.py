"""
MeraAI - chat.py (seekhne wala version)
Model se baat karo, aur wo tumhari baatcheet se seekhta bhi hai.

Kaise kaam karta hai:
1. Tumhari har baatcheet chat_log.txt me save hoti hai.
2. Jab tum 'exit' likh kar band karte ho, model usi baatcheet par
   khud chhoti si training karke seekh leta hai.
3. Beech me seekhna hai to 'sikhao' likh do.

Note: model insaan ki tarah samajh kar yaad nahi rakhta.
Wo tumhari bhasha, style aur baar baar boli gayi baaton ka pattern seekhta hai.
Jitna zyada baat karoge, utna wo tumhari tarah bolne lagega.
"""

import os
import difflib
import shutil

import torch

from model import Config, MeraAI

MODEL_FILE = "mera_ai.pt"
BACKUP_FILE = "mera_ai_backup.pt"
LOG_FILE = "chat_log.txt"
DATA_FILE = "data.txt"

if not os.path.exists(MODEL_FILE):
    print("Model file nahi mili. Pehle training chalao:")
    print("    python train.py --iters 300")
    raise SystemExit

checkpoint = torch.load(MODEL_FILE, map_location="cpu", weights_only=False)
chars = checkpoint["chars"]
stoi = {ch: i for i, ch in enumerate(chars)}
itos = {i: ch for ch, i in stoi.items()}
encode = lambda s: [stoi[ch] for ch in s if ch in stoi]

config = Config(**checkpoint["config"])
model = MeraAI(config)
model.load_state_dict(checkpoint["model_state"])
model.eval()

torch.set_num_threads(os.cpu_count() or 4)

new_lines = []  # is session ki nayi baatcheet


def save_model():
    torch.save(
        {"model_state": model.state_dict(), "config": config.__dict__, "chars": chars},
        MODEL_FILE,
    )


def learn_from_chat(steps=300):
    """Baatcheet se seekho: purana data + nayi baatcheet (zyada weight ke saath)."""
    if not os.path.exists(LOG_FILE):
        print("Seekhne ke liye abhi koi baatcheet save nahi hai.")
        return

    with open(LOG_FILE, "r", encoding="utf-8") as f:
        chat_text = f.read()
    base_text = ""
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            base_text = f.read()

    facts_text = ""
    if os.path.exists("facts.txt"):
        with open("facts.txt", "r", encoding="utf-8") as f:
            facts_text = f.read()
    # Baatcheet 5 baar, pakki yaadein 20 baar - taaki wo bhoole nahi
    text = base_text + "\n" + (chat_text + "\n") * 5 + (facts_text + "\n") * 20
    data = torch.tensor(encode(text), dtype=torch.long)
    if len(data) <= config.block_size + 1:
        print("Data bahut chhota hai, abhi seekhna mushkil hai.")
        return

    # Pehle purane model ka backup, taaki kuch gadbad ho to wapas ja sako
    shutil.copy(MODEL_FILE, BACKUP_FILE)

    print(f"\nModel tumhari baatcheet se seekh raha hai ({steps} steps)...")
    print("Beech me rokna ho to Ctrl+C dabao, purana model safe rahega.\n")

    model.train()
    optimizer = torch.optim.AdamW(model.parameters(), lr=5e-4)
    batch_size = 16
    try:
        for step in range(steps + 1):
            ix = torch.randint(len(data) - config.block_size, (batch_size,))
            x = torch.stack([data[i : i + config.block_size] for i in ix])
            y = torch.stack([data[i + 1 : i + config.block_size + 1] for i in ix])
            _, loss = model(x, y)
            if step % 50 == 0:
                print(f"  seekhne ka step {step}/{steps}   loss {loss.item():.3f}")
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
    except KeyboardInterrupt:
        print("\nSeekhna roka gaya. Purana model waisa ka waisa hai.")
        model.load_state_dict(
            torch.load(BACKUP_FILE, map_location="cpu", weights_only=False)["model_state"]
        )
        model.eval()
        return

    model.eval()
    save_model()
    print("\nSeekh liya! Model update ho gaya hai.")
    print("Agli baar baat karoge to wo tumhari style ke aur kareeb hoga.")


print("=" * 58)
print("  MeraAI ready hai - ye tumhara apna model hai. (version 18)")
print("  Baat karo, wo tumse seekhta bhi hai.")
print("  'sikhao' likho = abhi seekho | 'exit' likho = band karo")
print("=" * 58)

while True:
    try:
        prompt = input("\nTum: ").strip()
    except (EOFError, KeyboardInterrupt):
        prompt = "exit"

    if prompt.lower() in ("exit", "quit", "band"):
        # Training yahan nahi hogi - background wala program khud seekh lega,
        # taaki tumhari chat kabhi ruke nahi.
        if new_lines:
            print("\nBaatcheet save ho gayi hai. Background me model khud seekh lega.")
        print("Alvida! Agli baar aur baat karenge.")
        break
    if prompt.lower().startswith(("yaad karo", "yaad rakho", "remember")):
        # Pakki yaad: ye baat facts.txt me save hogi aur training me
        # baaki data se zyada weight milega, taaki model bhoole nahi.
        fact = prompt.split(":", 1)[-1].strip() if ":" in prompt else prompt.split(" ", 2)[-1].strip()
        if not fact:
            print("\nMeraAI: Kya yaad karna hai, wo bhi batao. Jaise: yaad karo: Mera naam Shiv hai")
            continue
        with open("facts.txt", "a", encoding="utf-8") as f:
            f.write(fact + "\n")
        print(f"\nMeraAI: Yaad kar liya: {fact}")
        print("Ab menu me 'Abhi train karo' dabao, main ise pakka seekh lunga.")
        continue
    if prompt.lower() in ("photos", "photo", "photo yaadein", "meri photos"):
        index = os.path.join("memory", "photo_index.txt")
        if os.path.exists(index):
            with open(index, encoding="utf-8") as f:
                rows = [l.strip() for l in f if l.strip()]
            print(f"\nMeraAI: Meri photo wali yaad me {len(rows)} photos hain:")
            for row in rows[-10:]:
                parts = row.split("|")
                print(" -", parts[-1].strip() if parts else row)
        else:
            print("\nMeraAI: Abhi photo wali yaad khaali hai. Menu me 8 dabakar photo jodo.")
        continue
    if prompt.lower() in ("yaadein", "yaadein dikhao", "facts"):
        print("\nMeraAI: Main is folder se chal raha hu:", os.getcwd())
        if os.path.exists("facts.txt"):
            with open("facts.txt", "r", encoding="utf-8") as f:
                lines = [ln.strip() for ln in f if ln.strip()]
            print(f"Meri pakki yaadein ({len(lines)}):")
            for ln in lines:
                print(" -", ln)
        else:
            print("Meri yaad wali file (facts.txt) is folder me hai hi nahi!")
        continue
    if prompt.lower() in ("khabrein", "khabar", "aaj ki khabar", "aaj ki khabrein", "news"):
        if os.path.exists("internet_data.txt"):
            with open("internet_data.txt", "r", encoding="utf-8") as f:
                headlines = []
                for ln in f:
                    ln = ln.strip()
                    if ln.startswith("Jawab:"):
                        headlines.append(ln.replace("Jawab:", "").strip())
            print("\nMeraAI: Aaj ki kuch khabrein ye hain:")
            step = max(1, len(headlines) // 10)
            for h in headlines[::step][:10]:
                print(" -", h)
        else:
            print("\nMeraAI: Abhi koi khabar nahi aayi hai. Menu me 7 dabakar khabrein lao.")
        continue
    if prompt.lower() in ("sikhao", "learn", "seekho"):
        learn_from_chat()
        continue
    if prompt.lower().startswith(("bhool jao", "bhul jao", "forget")):
        # Sirf tab bhoolega jab tum khud kahoge.
        topic = prompt.split(" ", 2)[-1].strip(" :").lower() if len(prompt.split()) > 2 else ""
        if not topic or not os.path.exists(LOG_FILE):
            print("\nMeraAI: Kya bhoolna hai, topic bhi batao. Jaise: bhool jao cricket")
            continue
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            blocks = f.read().strip().split("\nSawal: ")
        kept, removed = [], 0
        for block in blocks:
            block = block.removeprefix("Sawal: ").strip()
            if not block:
                continue
            if topic in block.lower():
                removed += 1
            else:
                kept.append("Sawal: " + block)
        shutil.copy(LOG_FILE, "chat_log_backup.txt")
        with open(LOG_FILE, "w", encoding="utf-8") as f:
            f.write("\n".join(kept) + ("\n" if kept else ""))
        print(f"\nMeraAI: Theek hai, '{topic}' wali {removed} baatein meri yaad se hata di hain.")
        print("Background training ke baad model us topic ko bolna bhi kam kar dega.")
        continue
    if not prompt:
        continue


    # Sawal-jawab file se exact jawab: qa_data.txt me sawal mile to wahi do.
    # Personal sawal (mera naam...) QA file se nahi, pakki yaad se jayenge.
    personal = any(w.strip("?.,!:").lower() in ("mera", "meri", "mujhe") for w in prompt.split())
    if os.path.exists("qa_data.txt") and not personal:
        synonyms = {"capital": "rajdhani", "india": "bharat", "water": "paani",
                    "year": "saal", "days": "din", "brain": "dimaag", "meaning": "matlab", "multiply": "guna", "add": "jod", "subtract": "ghata", "capital": "rajdhani"}
        stop_qa = {"hai", "kya", "ka", "ki", "ke", "me", "kahan", "kitne", "kise", "mera", "mujhe"}
        def qa_seq(text):
            # Shabdon ka kram bhi rakho: "10 ghata 5" aur "5 ghata 10"
            # ke shabd ek jaise hain, sirf kram alag hai.
            seq = []
            for w in text.split():
                w = w.strip("?.,!:").lower()
                if (len(w) >= 2 or w.isdigit()) and w not in stop_qa:
                    seq.append(synonyms.get(w, w))
            return seq
        def qa_words(text):
            return set(qa_seq(text))
        prompt_qa_seq = qa_seq(prompt)
        prompt_qa_words = set(prompt_qa_seq)
        # Spelling galti sudharo: gujarattt -> gujarat, rajjdhaniii -> rajdhani
        if os.path.exists("qa_data.txt"):
            with open("qa_data.txt", encoding="utf-8") as f:
                vocab = set()
                for line in f:
                    if line.lower().startswith("sawal:"):
                        vocab |= qa_words(line[6:])
            fixed_seq = []
            for w in prompt_qa_seq:
                if w in vocab or w.isdigit():
                    fixed_seq.append(w)
                else:
                    close = difflib.get_close_matches(w, vocab, n=1, cutoff=0.8)
                    fixed_seq.append(close[0] if close else w)
            prompt_qa_seq = fixed_seq
            prompt_qa_words = set(fixed_seq)
        # QA file ek baar padh kar yaad rakho, har sawal par dobara nahi
        qa_mtime = os.path.getmtime("qa_data.txt")
        if globals().get("_qa_cache_mtime") != qa_mtime:
            with open("qa_data.txt", encoding="utf-8") as f:
                globals()["_qa_cache"] = [l.strip() for l in f if l.strip()]
            globals()["_qa_cache_mtime"] = qa_mtime
        qa_lines = globals()["_qa_cache"]
        qa_answer, qa_best = None, (0, 0, 0.0, 0)
        for i in range(len(qa_lines) - 1):
            if qa_lines[i].lower().startswith("sawal:") and qa_lines[i + 1].lower().startswith("jawab:"):
                q_seq = qa_seq(qa_lines[i][6:])
                q_words = set(q_seq)
                score = len(prompt_qa_words & q_words)
                # Ek-shabd wale sawal ("Pratishat kya hai?") bhi chalein:
                # wahan score 1 hi hota hai, isliye use alag se allow karo.
                if score >= 2 or (score == 1 and len(prompt_qa_words) == 1 and len(q_words) == 1):
                    # Bilkul wahi sawal, usi kram me, sabse pehle jeete
                    # ("10 ghata 5" ka jawab "5 ghata 10" wala na aaye).
                    # Uske baad barabar score par chhota/sateek sawal jeete.
                    exact = 1 if q_seq == prompt_qa_seq else 0
                    rank = (exact, score, score / max(1, len(q_words)), -len(q_words))
                    if rank > qa_best:
                        qa_answer, qa_best = qa_lines[i + 1][6:].strip(), rank
        if qa_answer:
            print(f"\nMeraAI: {qa_answer}")
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(f"Sawal: {prompt}\nJawab: {qa_answer}\n")
            new_lines.append(f"Sawal: {prompt}\nJawab: {qa_answer}\n")
            continue

    # Pakki yaad se seedha jawab: agar sawal facts.txt ki kisi yaad se
    # milta hai, to wahi jawab do. Bade AI bhi memory aise hi use karte hain -
    # har baat model ke andar ghusana zaroori nahi, yaad file se bhi jawab milta hai.
    if os.path.exists("facts.txt"):
        with open("facts.txt", "r", encoding="utf-8") as f:
            fact_lines = [ln.strip() for ln in f if ln.strip()]
        stop = {"hai", "kya", "hai?", "ka", "ki", "ke", "me", "mujhe", "tum", "mera", "meri"}
        prompt_words = {w.strip("?.,!").lower() for w in prompt.split() if len(w) > 2} - stop
        best, best_score = None, 0
        for line in fact_lines:
            if "Jawab:" in line:
                sawal, jawab = line.split("Jawab:", 1)
                sawal_words = {w.strip("?.,!:").lower() for w in sawal.split() if len(w) > 2} - stop
                score = len(prompt_words & sawal_words)
                if score > best_score:
                    best, best_score = jawab.strip(), score
            elif best is None and "naam" in prompt.lower() and "naam" in line.lower() and "Sawal" not in line:
                # "Mera naam Shiv hai" yaad hai, lekin jawab me
                # "Tumhara naam Shiv hai" bolna hai.
                jawab_line = line
                for purana, naya in (("Mera ", "Tumhara "), ("mera ", "tumhara "),
                                     ("Meri ", "Tumhari "), ("meri ", "tumhari ")):
                    if jawab_line.startswith(purana):
                        jawab_line = naya + jawab_line[len(purana):]
                        break
                best, best_score = jawab_line, 1
        if best and best_score >= 1:
            print(f"\nMeraAI: {best}")
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(f"Sawal: {prompt}\nJawab: {best}\n")
            new_lines.append(f"Sawal: {prompt}\nJawab: {best}\n")
            continue

    # Anjaan sawal: gibberish ki jagah imaandari se bolo
    if prompt.strip().endswith("?") and len(prompt.split()) >= 4:
        reply = "Ye sawal abhi meri yaad me nahi hai. Tum mujhe 'yaad karo:' likh kar sikha sakte ho, phir main hamesha yaad rakhunga."
        print(f"\nMeraAI: {reply}")
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"Sawal: {prompt}\nJawab: {reply}\n")
        new_lines.append(f"Sawal: {prompt}\nJawab: {reply}\n")
        continue

    # Sawal-jawab format me prompt banao, taaki model jawab dena seekhe
    full_prompt = f"Sawal: {prompt}\nJawab:"
    ids = encode(full_prompt)
    if not ids:
        print("MeraAI: (ye characters maine training me dekhe hi nahi)")
        continue

    idx = torch.tensor([ids], dtype=torch.long)
    out = model.generate(idx, max_new_tokens=160, temperature=0.7, top_k=30)
    reply_full = "".join(itos[i] for i in out[0].tolist())
    reply = reply_full[len(full_prompt):].strip()
    # Jawab ko pehle Sawal par rok do, taaki baatcheet saaf rahe
    reply = reply.split("\nSawal:")[0].strip()
    if not reply:
        reply = "..."
    print(f"\nMeraAI: {reply}")

    # Baatcheet save karo, taaki model isse seekh sake
    line = f"Sawal: {prompt}\nJawab: {reply}\n"
    new_lines.append(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line)
