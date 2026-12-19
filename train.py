"""
MeraAI - train.py
Apne data par apna model train karo. Sab kuch tumhare computer par hoga.
Internet ki zaroorat nahi hai.

Chalane ke liye:
    python train.py                 (normal training)
    python train.py --iters 300     (jaldi test karne ke liye)

Apna data use karna hai to isi folder me data.txt naam ki file banao
aur usme apna text daal do. Agar data.txt nahi hai to sample_data.txt chalega.
"""

import argparse
import os
import time

import torch

from model import Config, MeraAI

# ---------------------------------------------------------------- settings
# Ye settings tumhare desktop (i5-9400F, 8 GB RAM) ke hisaab se set hain.
# GT 710 GPU training me kaam nahi aayega, isliye CPU use ho raha hai.
parser = argparse.ArgumentParser()
parser.add_argument("--iters", type=int, default=1500, help="training steps")
parser.add_argument("--batch", type=int, default=16, help="ek step me kitne examples")
parser.add_argument("--lr", type=float, default=1e-3, help="learning rate")
parser.add_argument("--data", type=str, default="", help="data file ka naam")
parser.add_argument("--out", type=str, default="mera_ai.pt", help="model file ka naam")
args = parser.parse_args()

torch.manual_seed(42)
torch.set_num_threads(os.cpu_count() or 4)  # saare CPU cores use karo

# ---------------------------------------------------------------- data padho
data_file = args.data or ("data.txt" if os.path.exists("data.txt") else "sample_data.txt")
with open(data_file, "r", encoding="utf-8") as f:
    text = f.read()

print(f"Data file: {data_file}  ({len(text):,} characters)")

# Character-level tokenizer: har character ek token hai.
# Ye bhi pura tumhara hai - koi bahar ka tokenizer nahi.
chars = sorted(set(text))
vocab_size = len(chars)
stoi = {ch: i for i, ch in enumerate(chars)}
itos = {i: ch for ch, i in stoi.items()}
encode = lambda s: [stoi[ch] for ch in s if ch in stoi]
print(f"Vocab size: {vocab_size} alag characters")

data = torch.tensor(encode(text), dtype=torch.long)
split = int(0.9 * len(data))
train_data, val_data = data[:split], data[split:]

config = Config(vocab_size=vocab_size)
model = MeraAI(config)
print(f"Model size: {model.num_params() / 1e6:.1f} million parameters")

optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)


def get_batch(source):
    ix = torch.randint(len(source) - config.block_size, (args.batch,))
    x = torch.stack([source[i : i + config.block_size] for i in ix])
    y = torch.stack([source[i + 1 : i + config.block_size + 1] for i in ix])
    return x, y


@torch.no_grad()
def estimate_loss():
    model.eval()
    losses = {}
    for name, source in [("train", train_data), ("val", val_data)]:
        total = 0.0
        for _ in range(20):
            x, y = get_batch(source)
            _, loss = model(x, y)
            total += loss.item()
        losses[name] = total / 20
    model.train()
    return losses


def save_model():
    torch.save(
        {
            "model_state": model.state_dict(),
            "config": config.__dict__,
            "chars": chars,
        },
        args.out,
    )


# ---------------------------------------------------------------- training
print("\nTraining shuru ho rahi hai. Loss kam hota jayega matlab model seekh raha hai.")
print("Har 100 steps par model apne aap save ho jayega.\n")
start = time.time()

try:
    for step in range(args.iters + 1):
        if step % 100 == 0:
            losses = estimate_loss()
            elapsed = time.time() - start
            print(
                f"step {step:5d}/{args.iters}   "
                f"train loss {losses['train']:.3f}   val loss {losses['val']:.3f}   "
                f"({elapsed / 60:.1f} min ho gaye)"
            )
            if step > 0:
                save_model()  # beech me band ho jaye to bhi kaam bacha rahe

        x, y = get_batch(train_data)
        _, loss = model(x, y)
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()
except KeyboardInterrupt:
    print("\nTraining beech me roki gayi. Ab tak ka model save kar raha hu...")
    save_model()
    print(f"Model '{args.out}' me save ho gaya. Chat ke liye:  python chat.py")
    raise SystemExit

# ---------------------------------------------------------------- save karo
save_model()

print(f"\nHo gaya! Tumhara model '{args.out}' file me save ho gaya.")
print(f"Kul time: {(time.time() - start) / 60:.1f} minute")
print("\nAb chat karne ke liye chalao:  python chat.py")
