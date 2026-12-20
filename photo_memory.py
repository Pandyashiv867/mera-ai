"""
MeraAI - photo_memory.py
Photo wali yaad: photo ko memory/images me rakho, saath me uski
pehchan (description) likho. Model photo dekh nahi sakta abhi,
lekin pehchan padh kar yaad rakhega ki photo me kya hai.
"""
import os
import shutil
from datetime import datetime

MEMORY_DIR = os.path.join("memory", "images")
INDEX_FILE = os.path.join("memory", "photo_index.txt")
CAP_GB = 100


def folder_size_mb(path):
    total = 0
    for root, _, files in os.walk(path):
        for name in files:
            total += os.path.getsize(os.path.join(root, name))
    return total / (1024 * 1024)


def main():
    os.makedirs(MEMORY_DIR, exist_ok=True)
    print("=" * 50)
    print("  MeraAI - Photo wali yaad")
    print("=" * 50)
    print("Photo ko is window me kheench kar chhodo, ya uska path likho.")
    print("Band karne ke liye khaali Enter dabao.\n")
    while True:
        path = input("Photo ka path: ").strip().strip('"')
        if not path:
            break
        if not os.path.exists(path):
            print("Ye photo mili nahi. Path phir se dekho.\n")
            continue
        desc = input("Is photo me kya hai? (pehchan likho): ").strip()
        if not desc:
            desc = "bina pehchan wali photo"
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        ext = os.path.splitext(path)[1].lower() or ".jpg"
        name = f"photo_{stamp}{ext}"
        shutil.copy(path, os.path.join(MEMORY_DIR, name))
        with open(INDEX_FILE, "a", encoding="utf-8") as f:
            f.write(f"{stamp} | {name} | {desc}\n")
        size_mb = folder_size_mb("memory")
        print(f"Yaad me jud gayi: {name}")
        print(f"Pehchan: {desc}")
        print(f"Yaad ka kul size: {size_mb:.1f} MB / {CAP_GB} GB\n")
        if size_mb > CAP_GB * 1024:
            print("Yaad 100 GB se zyada ho gayi hai. Purani photo hatani hogi.\n")
    print("Photo wali yaad band. Chat me 'photos' likh kar pehchan dekh sakte ho.")


if __name__ == "__main__":
    main()
