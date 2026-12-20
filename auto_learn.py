"""
MeraAI - auto_learn.py
Background me chalne wala seekhne ka program.

Ye khud check karta rehta hai ki nayi baatcheet (chat_log.txt) aayi hai ya nahi.
Agar naya data mila, to model ko us par train karke update kar deta hai.
Phir chup-chaap wait karta hai. Tum apna kaam karte raho.

Chalane ke liye:
    python auto_learn.py

Band karne ke liye Ctrl+C dabao.
Computer band karne par ye bhi band ho jayega - agli baar phir chalana hoga.
"""

import os
import random
import shutil
import time
from datetime import datetime

import torch

from model import Config, MeraAI

MODEL_FILE = "mera_ai.pt"
BACKUP_FILE = "mera_ai_backup.pt"
LOG_FILE = "chat_log.txt"
DATA_FILE = "data.txt"
STATE_FILE = "auto_learn_state.txt"   # last kitna data seekha tha
CHECK_EVERY_SECONDS = 5 * 60          # har 5 minute me check karo
LEARN_STEPS = 100                     # ek baar me kitne steps seekho
REVISION_EVERY_DAYS = 3               # har 3 din me poora revision
REPLAY_CHARS = 30000                  # roz ke seekhne me purane data ka chhota hissa

torch.set_num_threads(max(1, (os.cpu_count() or 4) - 2))  # 2 cores tumhare kaam ke liye chhodo


LOG_OUT = "auto_learn.log"  # kab kya train hua, is file me likha jata hai


def log(msg):
    line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG_OUT, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def read_state():
    try:
        parts = open(STATE_FILE).read().strip().split("|")
        return int(parts[0]), float(parts[1]) if len(parts) > 1 else 0.0
    except (FileNotFoundError, ValueError):
        return 0, 0.0


def last_seen_size():
    return read_state()[0]


def save_seen_size(size, revision_time=None):
    _, old_revision = read_state()
    with open(STATE_FILE, "w") as f:
        f.write(f"{size}|{revision_time if revision_time is not None else old_revision}")


def learn(revision=False, all_data=False):
    checkpoint = torch.load(MODEL_FILE, map_location="cpu", weights_only=False)
    chars = checkpoint["chars"]
    stoi = {ch: i for i, ch in enumerate(chars)}
    encode = lambda s: [stoi[ch] for ch in s if ch in stoi]
    config = Config(**checkpoint["config"])
    model = MeraAI(config)
    model.load_state_dict(checkpoint["model_state"])

    with open(LOG_FILE, "r", encoding="utf-8") as f:
        chat_text = f.read()
    base_text = ""
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            base_text = f.read()

    facts_text = ""
    qa_text = ""
    if os.path.exists("qa_data.txt"):
        with open("qa_data.txt", encoding="utf-8") as f:
            qa_text = f.read()
    if os.path.exists("facts.txt"):
        with open("facts.txt", "r", encoding="utf-8") as f:
            facts_text = f.read()
    # Roz ka seekhna: sirf nayi baatcheet + purane data ka chhota sa
    # revision sample (replay). Poora data har baar nahi - time bachega.
    # Har 3 din wala revision: poora purana data ek baar dohrata hai.
    if all_data:
        for extra in ("big_data.txt", "internet_data.txt", "kahani_data.txt", "baatcheet_data.txt", "uploaded_data.txt"):
            if os.path.exists(extra):
                with open(extra, "r", encoding="utf-8") as f:
                    base_text = base_text + "\n" + f.read()
    if revision or all_data or len(base_text) <= REPLAY_CHARS:
        base_part = base_text
    else:
        start_at = random.randint(0, len(base_text) - REPLAY_CHARS)
        base_part = base_text[start_at:start_at + REPLAY_CHARS]
    text = base_part + "\n" + (qa_text + "\n") * 5 + (chat_text + "\n") * 5 + (facts_text + "\n") * 20
    data = torch.tensor(encode(text), dtype=torch.long)
    if len(data) <= config.block_size + 1:
        log("Data bahut chhota hai, abhi nahi seekh sakta.")
        return False

    shutil.copy(MODEL_FILE, BACKUP_FILE)
    steps = 40000 if all_data else LEARN_STEPS
    log(f"{'Revision' if revision else 'Training'} shuru: {steps} steps, baatcheet {len(chat_text):,} characters, "
        f"kul data {len(text):,} characters")
    started = time.time()
    first_loss = None
    last_loss = None
    model.train()
    optimizer = torch.optim.AdamW(model.parameters(), lr=5e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=steps, eta_min=1e-4)
    for step in range(steps + 1):
        ix = torch.randint(len(data) - config.block_size, (16,))
        x = torch.stack([data[i : i + config.block_size] for i in ix])
        y = torch.stack([data[i + 1 : i + config.block_size + 1] for i in ix])
        _, loss = model(x, y)
        if first_loss is None:
            first_loss = loss.item()
        last_loss = loss.item()
        if step % 50 == 0:
            log(f"  seekhne ka step {step}/{steps}   loss {loss.item():.3f}")
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()
        scheduler.step()
        if all_data and step > 0 and step % 500 == 0:
            # Raat bhar wali training: har 500 steps par model save karo,
            # taaki beech me band ho jaye to bhi seekha hua bacha rahe.
            torch.save({"model_state": model.state_dict(), "config": config.__dict__, "chars": chars}, MODEL_FILE)
            log(f"  checkpoint save ho gaya (step {step})")

    torch.save(
        {"model_state": model.state_dict(), "config": config.__dict__, "chars": chars},
        MODEL_FILE,
    )
    log(f"Training khatam: loss {first_loss:.3f} se {last_loss:.3f} hua, "
        f"kul {(time.time() - started) / 60:.1f} minute lage. Model save ho gaya.")
    return True


def main():
    if not os.path.exists(MODEL_FILE):
        log("Model file nahi mili. Pehle training chalao: python train.py --iters 300")
        return

    # "Sab data ek saath" mode: ek hi model, saara data ek jagah se seekho.
    # Naya model nahi banta, wahi purana model aur seekh jata hai.
    import sys
    if "--all" in sys.argv:
        log("Sab data ek saath seekhna shuru kar raha hu, ek hi model me...")
        if learn(all_data=True):
            log("Ho gaya. Wahi ek model ab sab data seekh chuka hai.")
        return

    # "Train right now" mode: ek baar seekho aur band ho jao
    if "--once" in sys.argv:
        if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 0:
            log("Abhi ke abhi seekhna shuru kar raha hu...")
            if learn():
                save_seen_size(os.path.getsize(LOG_FILE))
                log("Seekh liya. Chat band karke dobara kholo, naya seekha hua dikhega.")
        else:
            log("Abhi koi baatcheet save nahi hai. Pehle chat karo, phir train karo.")
        return

    log("Auto-learn shuru ho gaya. Main background me seekhta rahunga.")
    log("Tum apna kaam karo. Band karne ke liye Ctrl+C dabao.")

    try:
        while True:
            _, last_revision = read_state()
            revision_due = (time.time() - last_revision) > REVISION_EVERY_DAYS * 86400
            if revision_due and os.path.exists(LOG_FILE):
                log("3 din ho gaye, poora revision kar raha hu...")
                if learn(revision=True):
                    save_seen_size(os.path.getsize(LOG_FILE), revision_time=time.time())
                    log("Revision khatam. Model sab yaad rakhega.")
            elif os.path.exists(LOG_FILE):
                size = os.path.getsize(LOG_FILE)
                if size > last_seen_size():
                    log("Nayi baatcheet mili. Seekhna shuru kar raha hu...")
                    if learn():
                        save_seen_size(size)
                        log("Seekh liya. Model update ho gaya hai.")
                else:
                    log("Koi nayi baatcheet nahi hai. Wait kar raha hu...")
            else:
                log("Abhi koi baatcheet save nahi hai. Wait kar raha hu...")
            time.sleep(CHECK_EVERY_SECONDS)
    except KeyboardInterrupt:
        log("Auto-learn band ho gaya. Alvida!")


if __name__ == "__main__":
    main()
