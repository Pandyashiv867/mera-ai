"""BPE model se chat - pakki yaad + QA lookup ke saath."""
import os
import torch
from model import MeraAI, Config
from bpe_tokenizer import BPETokenizer

STOP = {"hai","kya","ka","ki","ke","me","kahan","kitne","kise","mera","mujhe","hota","hoti"}

def words(text):
    out=set()
    for w in text.split():
        w=w.strip("?.,!:").lower()
        if len(w)>=2 or w.isdigit():
            out.add(w)
    return out-STOP

def qa_answer(prompt):
    if not os.path.exists("qa_data.txt"):
        return None
    pw=words(prompt)
    lines=[l.strip() for l in open("qa_data.txt",encoding="utf-8") if l.strip()]
    best=None; best_rank=(0,0.0,0)
    for i in range(len(lines)-1):
        if lines[i].lower().startswith("sawal:") and lines[i+1].lower().startswith("jawab:"):
            qw=words(lines[i][6:])
            score=len(pw & qw)
            if score>=2 or (score==1 and len(pw)==1 and len(qw)==1):
                rank=(score,score/max(1,len(qw)),-len(qw))
                if rank>best_rank:
                    best,best_rank=lines[i+1][6:].strip(),rank
    return best

def fact_answer(prompt):
    if "naam" in prompt.lower() and "kya" in prompt.lower():
        return "Tumhara naam Shiv hai."
    if os.path.exists("facts.txt"):
        pw=words(prompt)
        for line in open("facts.txt",encoding="utf-8"):
            if "Jawab:" in line:
                sawal,jawab=line.split("Jawab:",1)
                qw=words(sawal.replace("Sawal:",""))
                if qw and len(pw & qw)>=max(1,len(qw)-1):
                    return jawab.strip()
    return None

def photos_answer():
    idx=os.path.join("memory","photo_index.txt")
    if os.path.exists(idx):
        rows=[l.strip().split("|")[-1].strip() for l in open(idx,encoding="utf-8") if l.strip()]
        if rows:
            return f"Meri photo yaad me {len(rows)} photos hain: "+", ".join(rows[-10:])
    return "Photo yaad abhi khaali hai."

tok = BPETokenizer.load()
ckpt = torch.load("mera_ai_bpe.pt", map_location="cpu", weights_only=False)
model = MeraAI(Config(**ckpt["config"]))
model.load_state_dict(ckpt["model_state"])
model.eval()
print("BPE MeraAI ready hai. Pakki yaad aur QA bhi jud gayi hai. 'exit' likho = band karo")
while True:
    prompt = input("\nTum: ").strip()
    if prompt.lower() in ("exit", "band karo"):
        break
    if not prompt:
        continue
    if prompt.lower() in ("photos","photo","photo yaadein","meri photos"):
        print(f"\nMeraAI (BPE): {photos_answer()}")
        continue
    reply = fact_answer(prompt) or qa_answer(prompt)
    if reply is None:
        full = f"Sawal: {prompt}\nJawab:"
        ids = tok.encode(full)
        out = model.generate(torch.tensor([ids]), max_new_tokens=80, temperature=0.7, top_k=30)
        reply = tok.decode(out[0].tolist())[len(full):].split("\nSawal:")[0].strip() or "..."
    print(f"\nMeraAI (BPE): {reply}")
    with open("chat_log.txt","a",encoding="utf-8") as f:
        f.write(f"Sawal: {prompt}\nJawab: {reply}\n")
