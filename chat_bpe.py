"""BPE model se chat - test ke liye. Purana chat menu 1 par hai."""
import torch
from model import MeraAI, Config
from bpe_tokenizer import BPETokenizer

tok = BPETokenizer.load()
ckpt = torch.load("mera_ai_bpe.pt", map_location="cpu", weights_only=False)
model = MeraAI(Config(**ckpt["config"]))
model.load_state_dict(ckpt["model_state"])
model.eval()
print("BPE MeraAI ready hai. 'exit' likho = band karo")
while True:
    prompt = input("\nTum: ").strip()
    if prompt.lower() in ("exit", "band karo"):
        break
    if not prompt:
        continue
    full = f"Sawal: {prompt}\nJawab:"
    ids = tok.encode(full)
    out = model.generate(torch.tensor([ids]), max_new_tokens=80, temperature=0.7, top_k=30)
    reply = tok.decode(out[0].tolist())[len(full):].split("\nSawal:")[0].strip()
    print(f"\nMeraAI (BPE): {reply or '...'}")
