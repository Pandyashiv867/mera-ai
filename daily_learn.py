"""
MeraAI - daily_learn.py
Roz internet se nayi baatein (news ki headlines aur chhota summary)
laakar tumhare model ke data me jod deta hai.

Dhyaan rahe:
- Code aur model 100% tumhara hai, original hai.
- Internet se sirf text aata hai, jaise tum akhbaar padh kar seekhte ho.
- Koi ready-made model ya dusro ka code nahi aata.
- Jo text aata hai wo internet_data.txt me save hota hai,
  phir training me wahi ek model use seekh leta hai.
"""

import hashlib
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

# Public news feeds (sirf headline + chhota summary liya jata hai)
FEEDS = [
    "https://feeds.bbci.co.uk/hindi/rss.xml",
    "https://feeds.bbci.co.uk/news/world/rss.xml",
    "https://feeds.bbci.co.uk/news/technology/rss.xml",
    "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
]

DATA_OUT = "internet_data.txt"
SEEN_FILE = "internet_seen.txt"


def clean(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", text).strip()


def load_seen():
    if os.path.exists(SEEN_FILE):
        return set(open(SEEN_FILE, encoding="utf-8").read().split())
    return set()


def main():
    seen = load_seen()
    new_lines = []
    today = datetime.now().strftime("%Y-%m-%d")

    for url in FEEDS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "MeraAI/1.0"})
            with urllib.request.urlopen(req, timeout=20) as response:
                root = ET.fromstring(response.read())
        except Exception as e:
            print(f"Feed nahi mili ({url}): {e}")
            continue

        for item in root.iter("item"):
            title = clean(item.findtext("title"))
            desc = clean(item.findtext("description"))
            if not title:
                continue
            key = hashlib.md5(title.encode()).hexdigest()
            if key in seen:
                continue
            seen.add(key)
            new_lines.append(f"Sawal: Aaj ki khabar kya hai?\nJawab: {title}. {desc}")
            new_lines.append(f"{today} ki khabar: {title}. {desc}")

    if new_lines:
        with open(DATA_OUT, "a", encoding="utf-8") as f:
            f.write("\n".join(new_lines) + "\n")
        with open(SEEN_FILE, "w", encoding="utf-8") as f:
            f.write("\n".join(seen))
        print(f"Aaj {len(new_lines) // 2} nayi khabrein mili aur data me jud gayi.")
        print("Kuch khabrein ye hain:")
        shown = 0
        for ln in new_lines:
            if ln.startswith("Jawab:") and shown < 10:
                print(" -", ln.replace("Jawab:", "").strip())
                shown += 1
        print("Ab menu me 6 dabao, model sab data ek saath seekh lega.")
    else:
        print("Aaj koi nayi khabar nahi mili. Kal phir try karna.")


if __name__ == "__main__":
    main()
