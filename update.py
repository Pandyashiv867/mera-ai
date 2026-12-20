"""
MeraAI - update.py
Naya code khud download karke laga deta hai. Tumhe kuch nahi karna.

Kaise kaam karta hai:
1. Online rakhi zip file download karta hai
2. Sirf code files badalta hai (chat.py, auto_learn.py, START.bat, model.py, train.py)
3. Tumhara model, data, baatcheet aur yaadein bilkul nahi chhuta
4. Purane code ka backup bhi bana deta hai

Ek baar UPDATE_URL me apni online zip ka link daalna hoga
(jaise GitHub repo ki zip file ka link). Uske baad hamesha auto update hoga.
"""

import io
import os
import shutil
import urllib.request
import zipfile
from datetime import datetime

# Yahan apni online zip ka link daalo (GitHub repo ki zip sabse achhi rahegi)
UPDATE_URL = "https://github.com/Pandyashiv867/mera-ai/archive/refs/heads/master.zip"

CODE_FILES = ["chat.py", "auto_learn.py", "START.bat", "model.py", "train.py", "update.py", "daily_learn.py", "qa_data.txt", "photo_memory.py", "bpe_tokenizer.py", "train_bpe.py", "chat_bpe.py", "web_chat.py", "kahani_data.txt", "baatcheet_data.txt"]
# Ye files kabhi nahi badli jayengi - inme tumhara model aur yaadein hain
SAFE_FILES = ["mera_ai.pt", "mera_ai_backup.pt", "data.txt", "chat_log.txt",
              "facts.txt", "auto_learn.log", "auto_learn_state.txt"]


def main():
    if not UPDATE_URL:
        print("Update ka link abhi set nahi hai.")
        print("Pehle code ko GitHub par rakhna hoga, phir yahan uska link daalna hoga.")
        print("Uske baad update hamesha apne aap hoga.")
        return

    print("Naya version check kar raha hu...")
    try:
        with urllib.request.urlopen(UPDATE_URL, timeout=30) as response:
            zip_data = response.read()
    except Exception as e:
        print(f"Download nahi ho paya: {e}")
        print("Internet check karke dobara try karo. Purana code waisa ka waisa hai.")
        return

    backup_dir = "code_backup_" + datetime.now().strftime("%Y%m%d_%H%M%S")
    os.makedirs(backup_dir, exist_ok=True)
    for name in CODE_FILES:
        if os.path.exists(name):
            shutil.copy(name, os.path.join(backup_dir, name))

    updated = []
    with zipfile.ZipFile(io.BytesIO(zip_data)) as z:
        for entry in z.namelist():
            base = os.path.basename(entry)
            if base in CODE_FILES and base not in SAFE_FILES:
                with z.open(entry) as src, open(base, "wb") as dst:
                    dst.write(src.read())
                updated.append(base)

    if updated:
        print("Update ho gaya! Nayi files:", ", ".join(updated))
        print(f"Purana code '{backup_dir}' folder me safe hai.")
        print("Chat band karke dobara kholo, naya code chalega.")
    else:
        print("Zip me koi code file nahi mili. Kuch nahi badla.")


if __name__ == "__main__":
    main()
