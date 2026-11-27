"""project.json（編集指示）から、カット済み音声・字幕・チャプター・カード・納品テキストを作る。
usage: python3 scripts/build_edit.py <作業フォルダ>
読むもの: <作業フォルダ>/project.json, diar.json（無ければ transcript.json）, 元音声（project.json の audio）
出すもの: <作業フォルダ>/out/ に audio.m4a, timeline.json, captions_ja.vtt, chapters.vtt,
          文字起こし.txt, 概要.md
時刻は project.json ではすべて「元の音声の秒数」で書く。ここでカット後の時刻に変換する。
"""
import json, os, re, subprocess, sys

work = sys.argv[1]
P = json.load(open(f"{work}/project.json"))
out = f"{work}/out"; os.makedirs(out, exist_ok=True)
segs = json.load(open(f"{work}/diar.json" if os.path.exists(f"{work}/diar.json") else f"{work}/transcript.json"))
SPK = {int(k): v for k, v in P.get("speaker_map", {"0": "A", "1": "B"}).items()}

dur_src = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                P["audio"] if os.path.isabs(P["audio"]) else f"{work}/{P['audio']}"],
                               capture_output=True, text=True).stdout)
KEEP = P.get("keep") or [[0, dur_src]]
GAP_MAX, GAP_TO = P.get("gap_max", 0.9), P.get("gap_to", 0.45)

# ---- 文字の置き換え（誤認識の修正 → 名前を伏せる の順）----
REPL = P.get("replace", []) + P.get("hide_names", [])
FILL = re.compile("^(" + "|".join(P.get("fillers", [
    "うん", "うーん", "うんうん", "うんうんうん", "はい", "あー", "あ", "えっと", "で", "ね", "そう", "そうそう",
    "ねえ", "まあ", "あれ", "おー", "お", "へー", "はぁ", "なるほど"])) + ")$")
for s in segs:
    t = s["text"].strip()
    for a, b in REPL:
        t = t.replace(a, b)
    s["text"] = t
    s.setdefault("spk", 0)
# 話者の手直し（元の秒数: 話者番号）
for k, v in P.get("speaker_fix", {}).items():
    for s in segs:
        if abs(s["start"] - float(k)) < 0.06:
            s["spk"] = v
# 自信の低い短い相づちは前後に合わせる
for i in range(1, len(segs) - 1):
    s = segs[i]
    if s.get("conf", 1) < 0.12 and segs[i - 1]["spk"] == segs[i + 1]["spk"] and s["end"] - s["start"] < 1.2:
        s["spk"] = segs[i - 1]["spk"]

# ---- 残す区間（単語の位置から、長い無音を GAP_TO 秒に詰める）----
words = [w for s in segs for w in s["words"]]
iv = []
for a0, b0 in KEEP:
    cur = None
    for w in (w for w in words if w["s"] >= a0 - 0.05 and w["e"] <= b0 + 0.05):
        a, b = max(a0, w["s"] - 0.1), min(b0, w["e"] + 0.15)
        if cur and a - cur[1] <= GAP_MAX:
            cur[1] = max(cur[1], b)
        else:
            if cur:
                cur[1] = min(b0, cur[1] + GAP_TO / 2); a = max(a0, a - GAP_TO / 2); iv.append(cur)
            cur = [a, b]
    if cur:
        iv.append(cur)
offs, acc = [], 0.0
for a, b in iv:
    offs.append(acc); acc += b - a

def remap(t):
    for (a, b), o in zip(iv, offs):
        if t < a: return round(o, 3)
        if t <= b: return round(o + t - a, 3)
    return round(acc, 3)

# ---- 字幕 ----
def soften(t, n=P.get("caption_chunk", 16)):
    """長い塊に改行候補の空白を入れる（助詞の後ろで切る）"""
    toks = []
    for tok in t.split(" "):
        while len(tok) > n:
            cut = None
            for m in re.finditer(r"(って|ので|から|けど|して|ても|には|では|のは|とか|ような|ように|ですね|ますね|です|ます|を|が|は|に|で|と|の|も)", tok[:n + 1]):
                if m.end() >= 5: cut = m.end()
            cut = cut or n; toks.append(tok[:cut]); tok = tok[cut:]
        toks.append(tok)
    return " ".join(x for x in toks if x)

cues, kept = [], []
for s in segs:
    if not any(a <= s["start"] < b for a, b in KEEP):
        continue
    t = s["text"].strip()
    if not t:
        continue
    kept.append(s)
    if FILL.match(t):
        continue
    st, en = remap(s["start"]), remap(s["end"])
    cues.append({"s": st, "e": max(en, st + 0.4), "spk": s["spk"], "text": soften(t)})

# ---- チャプター・カード ----
chapters = [{"t": remap(t), "title": ttl} for t, ttl in P.get("chapters", [])]
cards = []
for c in P.get("cards", []):
    c = dict(c); c["s"] = remap(c.pop("t")); cards.append(c)
for i, c in enumerate(cards):
    c["e"] = cards[i + 1]["s"] if i + 1 < len(cards) else acc

# ---- 音声（カット → 音量をそろえる）----
src = P["audio"] if os.path.isabs(P["audio"]) else f"{work}/{P['audio']}"
sel = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in iv)
open(f"{out}/aselect.txt", "w").write(f"aselect='{sel}',asetpts=N/SR/TB,loudnorm=I={P.get('lufs', -16)}:TP=-1.5:LRA=11")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_script:a", f"{out}/aselect.txt",
                "-ar", "48000", "-c:a", "aac", "-b:a", "192k", f"{out}/audio.m4a"], check=True)

json.dump({"duration": acc, "series": P.get("series", ""), "show_speaker": P.get("show_speaker", False),
           "speakers": {str(k): v for k, v in SPK.items()}, "cues": cues, "chapters": chapters, "cards": cards},
          open(f"{out}/timeline.json", "w"), ensure_ascii=False)

# ---- 納品テキスト ----
def ts(t):
    return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{t % 60:06.3f}"
def mmss(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"
with open(f"{out}/captions_ja.vtt", "w") as f:
    f.write("WEBVTT\n\n")
    for i, c in enumerate(cues):
        en = min(c["e"] + 0.3, cues[i + 1]["s"]) if i + 1 < len(cues) else c["e"] + 0.5
        f.write(f"{ts(c['s'])} --> {ts(max(en, c['s'] + 0.5))}\n<v {SPK.get(c['spk'], '')}>{c['text'].replace(' ', '')}\n\n")
with open(f"{out}/chapters.vtt", "w") as f:
    f.write("WEBVTT\n\n")
    for i, c in enumerate(chapters):
        en = chapters[i + 1]["t"] if i + 1 < len(chapters) else acc
        f.write(f"{ts(c['t'])} --> {ts(en)}\n{c['title']}\n\n")
with open(f"{out}/文字起こし.txt", "w") as f:
    f.write(f"# {P.get('title', '')}\n（時間は編集後の動画の時間）\n\n")
    prev = None
    for s in kept:
        name = SPK.get(s["spk"], "")
        if name != prev:
            f.write(f"\n[{mmss(remap(s['start']))}] {name}\n"); prev = name
        f.write(s["text"].replace(" ", "") + "\n")
with open(f"{out}/概要.md", "w") as f:
    f.write(f"## タイトル\n{P.get('title', '')}\n\n## 概要\n{P.get('description', '')}\n\n## チャプター\n")
    for c in chapters:
        f.write(f"{mmss(c['t'])} {c['title']}\n")
print(f"duration {mmss(acc)} ({acc:.1f}s), cues {len(cues)}, cards {len(cards)}, chapters {len(chapters)}")
