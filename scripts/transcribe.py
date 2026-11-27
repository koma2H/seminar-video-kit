"""音声を文字起こしする（単語タイムスタンプ付き）。
usage: python3 scripts/transcribe.py <音声ファイル> <作業フォルダ>
出力: <作業フォルダ>/audio16k.wav, transcript.json, transcript_raw.txt
"""
import json, os, subprocess, sys, time, wave
import numpy as np
from faster_whisper import WhisperModel

src, work = sys.argv[1], sys.argv[2]
os.makedirs(work, exist_ok=True)
wav = f"{work}/audio16k.wav"
# PyAV のバージョン差で読み込みに失敗することがあるので、ffmpeg で wav にしてから配列で渡す
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ac", "1", "-ar", "16000", wav], check=True)
wf = wave.open(wav)
audio = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768.0

model = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", device="cpu", compute_type="int8",
                     cpu_threads=os.cpu_count() or 4)
segs, _ = model.transcribe(audio, language="ja", word_timestamps=True, vad_filter=True,
                           vad_parameters={"min_silence_duration_ms": 500}, beam_size=5)
t0 = time.time(); res = []
with open(f"{work}/transcript_raw.txt", "w") as raw:
    for s in segs:
        res.append({"start": s.start, "end": s.end, "text": s.text,
                    "words": [{"s": w.start, "e": w.end, "w": w.word} for w in (s.words or [])]})
        raw.write(f"{s.start:8.1f} {s.end:8.1f} {s.text}\n"); raw.flush()
json.dump(res, open(f"{work}/transcript.json", "w"), ensure_ascii=False, indent=1)
print("done", len(res), "segments", round(time.time() - t0), "sec")
