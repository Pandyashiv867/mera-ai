# MeraAI — Tumhara Apna AI, Scratch Se

Ye tumhara khud ka language model hai:
- **Data tumhara, code tumhara, weights tumhare**
- **100% local** — na Ollama, na ChatGPT, na Gemini
- **Baat karte karte seekhta hai** — background me, bina tumhe roke
- **Kuch nahi bhoolta**, jab tak tum khud "bhool jao" na kaho

Sirf PyTorch ek tool ki tarah use hota hai (jaise compiler).
Model lagbhag **4.8 million parameters** ka hai, desktop CPU ke hisaab se set.

---

## Roz ka istemal (START.bat double-click karo)

| Button | Kaam |
|---|---|
| **1. Chat karo** | Normal baatcheet. Har baat save hoti hai |
| **2. Abhi train karo** | Jo abhi bataya, use turant sikha do (~1 minute) |
| **3. Background seekhna** | Har 5 minute me khud seekhega, alag chhoti window me |
| **4. Training log** | Kab kya train hua, time ke saath sab dikhega |
| **5. Update check karo** | Naya code khud download ho jayega (GitHub setup ke baad) |
| **6. Band karo** | Menu band |

## Chat ke khaas commands

- `yaad karo: Mera naam Shiv hai` — pakki yaad me save hoga, kabhi nahi bhoolega
- `yaad karo: Sawal: Mera naam kya hai? Jawab: Tumhara naam Shiv hai.` — sawal-jawab ki jodi, sabse pakka tareeka
- `bhool jao cricket` — us topic ki saari baatein yaad se hat jayengi
- `sikhao` — chat ke beech me hi seekhna shuru karega
- `exit` — chat band (baatcheet save ho jati hai, background seekh lega)

## Seekhne ka system (bade AI jaisa)

1. **Har 5 minute:** sirf nayi baatcheet + purane data ka chhota sample (replay)
2. **Har 3 din:** poora revision — purana data ek baar dohrata hai
3. **Pakki yaadein** (`facts.txt`) hamesha zyada weight ke saath seekhta hai
4. Poora data har baar train nahi hota — time bachta hai, bhoolta bhi nahi

## Files

| File | Kaam |
|---|---|
| `START.bat` | Menu — yahi double-click karna hai |
| `chat.py` | Baatcheet + yaad karo / bhool jao commands |
| `auto_learn.py` | Background seekhna + revision + train right now |
| `update.py` | Auto update (GitHub se naya code lata hai) |
| `model.py` | Transformer model, scratch se |
| `train.py` | Pehli badi training ke liye |
| `data.txt` | Training data |
| `mera_ai.pt` | Tumhara trained model |
| `chat_log.txt` | Saari baatcheet (yaad) |
| `facts.txt` | Pakki yaadein |
| `auto_learn.log` | Kab kya train hua, iska record |

**Model, data, baatcheet aur yaadein kabhi GitHub par upload mat karna.**
`.gitignore` file inhe apne aap rok deti hai.

## Pehli baar setup (agar naye computer par ho)

1. Python install karo — "Add Python to PATH" par tick zaroor karna
2. Folder me terminal khol kar:
   `pip install torch --index-url https://download.pytorch.org/whl/cpu`
3. `python train.py --iters 1500` — pehli badi training
4. Phir hamesha START.bat se chalao
