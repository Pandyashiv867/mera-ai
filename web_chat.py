"""MeraAI browser chat page - ek jagah chat + photo yaad.
Chalao: python web_chat.py  phir browser me http://localhost:8765 kholo."""
import os, json, base64, shutil
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

PAGE = """<!DOCTYPE html><html lang="hi"><head><meta charset="utf-8">
<title>MeraAI</title><meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{font-family:sans-serif;max-width:720px;margin:20px auto;padding:0 12px;background:#111;color:#eee}
#chat{height:55vh;overflow:auto;border:1px solid #444;border-radius:12px;padding:12px}
.me{text-align:right;color:#8fd3ff}.ai{color:#b7ffb7}input,button{padding:10px;border-radius:8px}
#msg{width:75%}button{background:#2a7;color:#fff;border:0;cursor:pointer}</style></head>
<body><h2>MeraAI - Tumhara Apna AI</h2><div id="chat"></div>
<p><input id="msg" placeholder="Sawal likho..." onkeydown="if(event.key=='Enter')send()">
<button onclick="send()">Bhejo</button></p>
<p>Photo yaad me jodo: <input type="file" id="photo" accept="image/*">
<input id="desc" placeholder="Photo me kya hai?">
<button onclick="upload()">Photo jodo</button></p>
<script>
function add(t,c){let d=document.createElement('div');d.className=c;d.textContent=t;
document.getElementById('chat').appendChild(d);d.scrollIntoView()}
async function send(){let m=document.getElementById('msg');let q=m.value.trim();if(!q)return;
add('Tum: '+q,'me');m.value='';
let r=await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({q})});let j=await r.json();add('MeraAI: '+j.a,'ai')}
async function upload(){let f=document.getElementById('photo').files[0];
let desc=document.getElementById('desc').value.trim();
if(!f){alert('Pehle photo chuno');return}
let reader=new FileReader();reader.onload=async()=>{
let r=await fetch('/photo',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({name:f.name,data:reader.result,desc})});
let j=await r.json();add('MeraAI: '+j.a,'ai')};reader.readAsDataURL(f)}
</script></body></html>"""

def qa_answer(prompt):
    if not os.path.exists("qa_data.txt"):
        return None
    stop = {"hai","kya","ka","ki","ke","me","kahan","kitne","kise","mera","mujhe"}
    pw = {w.strip("?.,!:").lower() for w in prompt.split() if len(w.strip("?.,!:"))>=2 or w.strip("?.,!:").isdigit()} - stop
    with open("qa_data.txt", encoding="utf-8") as f:
        lines = [l.strip() for l in f if l.strip()]
    best, best_rank = None, (0,0.0,0)
    for i in range(len(lines)-1):
        if lines[i].lower().startswith("sawal:") and lines[i+1].lower().startswith("jawab:"):
            qw = {w.strip("?.,!:").lower() for w in lines[i][6:].split() if len(w.strip("?.,!:"))>=2 or w.strip("?.,!:").isdigit()} - stop
            score = len(pw & qw)
            if score >= 2 or (score==1 and len(pw)==1 and len(qw)==1):
                rank = (score, score/max(1,len(qw)), -len(qw))
                if rank > best_rank:
                    best, best_rank = lines[i+1][6:].strip(), rank
    return best

def fact_answer(prompt):
    if not os.path.exists("facts.txt"):
        return None
    with open("facts.txt", encoding="utf-8") as f:
        for line in f:
            if "Jawab:" in line:
                sawal, jawab = line.split("Jawab:",1)
                words = {w.strip("?.,!:").lower() for w in sawal.split() if len(w)>3}
                if words and words <= {w.strip("?.,!:").lower() for w in prompt.split()} | {"mera","mujhe","kya","hai"}:
                    return jawab.strip()
    if "naam" in prompt.lower():
        return "Tumhara naam Shiv hai."
    return None

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def send_json(self, obj):
        body = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        body = PAGE.encode()
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/chat":
            q = data.get("q","").strip()
            if q.lower() in ("photos","photo yaadein"):
                idx = os.path.join("memory","photo_index.txt")
                if os.path.exists(idx):
                    rows=[l.strip().split("|")[-1].strip() for l in open(idx,encoding="utf-8") if l.strip()]
                    self.send_json({"a":f"Meri photo yaad me {len(rows)} photos hain: "+", ".join(rows[-10:])})
                else:
                    self.send_json({"a":"Photo yaad abhi khaali hai."})
                return
            a = fact_answer(q) or qa_answer(q) or "Ye sawal abhi meri yaad me nahi hai."
            with open("chat_log.txt","a",encoding="utf-8") as f:
                f.write(f"Sawal: {q}\nJawab: {a}\n")
            self.send_json({"a":a})
        elif self.path == "/photo":
            os.makedirs(os.path.join("memory","images"), exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            ext = os.path.splitext(data.get("name","photo.jpg"))[1].lower() or ".jpg"
            name = f"photo_{stamp}{ext}"
            raw = data["data"].split(",",1)[-1]
            with open(os.path.join("memory","images",name),"wb") as f:
                f.write(base64.b64decode(raw))
            desc = data.get("desc") or "bina pehchan wali photo"
            with open(os.path.join("memory","photo_index.txt"),"a",encoding="utf-8") as f:
                f.write(f"{stamp} | {name} | {desc}\n")
            self.send_json({"a":f"Photo yaad me jud gayi: {desc}"})

if __name__ == "__main__":
    print("MeraAI browser page: http://localhost:8765")
    print("Band karne ke liye Ctrl+C dabao.")
    HTTPServer(("127.0.0.1",8765), Handler).serve_forever()
