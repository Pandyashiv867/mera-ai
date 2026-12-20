"""BPE model training - purana mera_ai.pt safe rahega, naya mera_ai_bpe.pt banega."""
import os, math, time, torch
from model import MeraAI, Config
from bpe_tokenizer import BPETokenizer

FILES = ["data.txt", "big_data.txt", "qa_data.txt", "internet_data.txt", "chat_log.txt", "facts.txt", "kahani_data.txt", "baatcheet_data.txt", "uploaded_data.txt"]
text = ""
for name in FILES:
    if os.path.exists(name):
        with open(name, encoding="utf-8") as f:
            chunk = f.read()
        text += "\n" + (chunk * 5 if name == "qa_data.txt" else chunk)
print(f"Kul data: {len(text):,} characters")
print("Tokenizer ban raha hai, kuch minute lagenge...")
tok = BPETokenizer().train(text[:600000], vocab_size=2000)
tok.save()
print(f"Tokenizer tayyar: {len(tok.vocab)} tokens")
ids = tok.encode(text)
print(f"Data ab {len(ids):,} tokens hai (pehle {len(text):,} characters the)")
data = torch.tensor(ids, dtype=torch.long)
config = Config(vocab_size=len(tok.vocab), block_size=256, n_layer=6, n_head=4, n_embd=256)
model = MeraAI(config)
print(f"Model: {model.num_params()/1e6:.1f} million parameters")
opt = torch.optim.AdamW(model.parameters(), lr=5e-4)
STEPS = 5000
def batch():
    ix = torch.randint(len(data) - config.block_size - 1, (16,))
    x = torch.stack([data[i:i+config.block_size] for i in ix])
    y = torch.stack([data[i+1:i+config.block_size+1] for i in ix])
    return x, y
def save(step):
    torch.save({"model_state": model.state_dict(), "config": config.__dict__, "step": step}, "mera_ai_bpe.pt")
start = time.time()
try:
    for step in range(STEPS + 1):
        lr = 1e-4 + 0.5 * (5e-4 - 1e-4) * (1 + math.cos(math.pi * step / STEPS))
        for g in opt.param_groups:
            g["lr"] = lr
        x, y = batch()
        _, loss = model(x, y)
        opt.zero_grad(); loss.backward(); opt.step()
        if step % 50 == 0:
            print(f"step {step}/{STEPS} loss {loss.item():.3f} ({(time.time()-start)/60:.1f} minute)")
        if step > 0 and step % 500 == 0:
            save(step); print(f"checkpoint save ho gaya (step {step})")
except KeyboardInterrupt:
    print("Roka gaya, checkpoint save kar raha hu...")
save(STEPS)
print("BPE model save ho gaya: mera_ai_bpe.pt")
