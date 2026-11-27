"""話者分け（声のグループ 0/1）。usage: python3 scripts/diarize.py <audio16k.wav> <transcript.json> <diar.json>"""
import json, sys, wave, numpy as np, sherpa_onnx
from huggingface_hub import hf_hub_download
from sklearn.cluster import AgglomerativeClustering
wav, tj, out = sys.argv[1:4]
mp = hf_hub_download('csukuangfj/speaker-embedding-models', '3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx')
ext = sherpa_onnx.SpeakerEmbeddingExtractor(sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=mp, num_threads=4))
wf = wave.open(wav); a = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32)/32768
segs = json.load(open(tj))
embs=[]; idx=[]
for i,s in enumerate(segs):
    st,en = s['start'], s['end']
    if en-st < 0.3: continue
    x = a[int(st*16000):int(en*16000)]
    if len(x) < 16000*1.0:  # pad short segments by context-free repetition
        x = np.tile(x, int(np.ceil(16000*1.0/len(x))))
    stv = ext.create_stream(); stv.accept_waveform(16000, x); stv.input_finished()
    e = np.array(ext.compute(stv)); embs.append(e/np.linalg.norm(e)); idx.append(i)
E = np.stack(embs)
lab = AgglomerativeClustering(n_clusters=2, metric='cosine', linkage='average').fit_predict(E)
# refine: centroid reassign with long segments
for _ in range(3):
    lens = np.array([segs[i]['end']-segs[i]['start'] for i in idx])
    C = [ (E[(lab==k)&(lens>1.5)].mean(0)) for k in (0,1)]
    sim = np.stack([E@c/np.linalg.norm(c) for c in C],1)
    lab = sim.argmax(1)
for j,i in enumerate(idx):
    segs[i]['spk']=int(lab[j]); segs[i]['conf']=float(sim[j].max()-sim[j].min())
json.dump(segs, open(out,'w'), ensure_ascii=False, indent=1)
print(np.bincount(lab))
