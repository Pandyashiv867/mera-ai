"""MeraAI BPE tokenizer - scratch se likha, koi ready-made library nahi.
Character ki jagah shabd ke hisse (subword) token bante hain."""
import json, re
from collections import Counter

class BPETokenizer:
    def __init__(self):
        self.merges = []          # [(a,b), ...] seekhe hue jod
        self.vocab = {}           # token string -> id
        self.id_to_token = {}

    def train(self, text, vocab_size=3000):
        words = Counter(re.findall(r"\S+|\s+", text))
        # har shabd ko characters me todo, aakhir me </w>
        splits = {w: list(w) + ["</w>"] for w in words}
        base = sorted({c for s in splits.values() for c in s})
        vocab = {t: i for i, t in enumerate(base)}
        while len(vocab) < vocab_size:
            pairs = Counter()
            for w, freq in words.items():
                s = splits[w]
                for a, b in zip(s, s[1:]):
                    pairs[(a, b)] += freq
            if not pairs:
                break
            best = max(pairs, key=pairs.get)
            if pairs[best] < 2:
                break
            self.merges.append(best)
            new_token = best[0] + best[1]
            vocab[new_token] = len(vocab)
            for w in splits:
                s, out, i = splits[w], [], 0
                while i < len(s):
                    if i < len(s) - 1 and (s[i], s[i+1]) == best:
                        out.append(new_token); i += 2
                    else:
                        out.append(s[i]); i += 1
                splits[w] = out
        self.vocab = vocab
        self.id_to_token = {i: t for t, i in vocab.items()}
        return self

    def encode_word(self, word):
        s = list(word) + ["</w>"]
        for a, b in self.merges:
            out, i = [], 0
            while i < len(s):
                if i < len(s) - 1 and (s[i], s[i+1]) == (a, b):
                    out.append(a + b); i += 2
                else:
                    out.append(s[i]); i += 1
            s = out
        return [self.vocab[t] for t in s if t in self.vocab]

    def encode(self, text):
        # Ek shabd ek baar encode karo, phir yaad rakho - bahut tez hoga
        cache = getattr(self, "_encode_cache", None)
        if cache is None:
            cache = self._encode_cache = {}
        ids = []
        for w in re.findall(r"\S+|\s+", text):
            if w not in cache:
                cache[w] = self.encode_word(w)
            ids.extend(cache[w])
        return ids

    def decode(self, ids):
        text = "".join(self.id_to_token.get(i, "") for i in ids)
        return text.replace("</w>", "")

    def save(self, path="bpe_tokenizer.json"):
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"merges": self.merges, "vocab": self.vocab}, f)

    @classmethod
    def load(cls, path="bpe_tokenizer.json"):
        tok = cls()
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        tok.merges = [tuple(m) for m in data["merges"]]
        tok.vocab = data["vocab"]
        tok.id_to_token = {i: t for t, i in tok.vocab.items()}
        return tok
