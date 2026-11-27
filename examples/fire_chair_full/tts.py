"""Generate the voice-over with Kokoro (offline ONNX TTS) and a timing file.

usage: python3 tts.py <kokoro.onnx> <voices.bin> <outdir>
writes <outdir>/vo.wav (24 kHz mono, full timeline), <outdir>/timing.json
"""
import json, re, sys
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
from script import SCENES, PRE

FPS = 24
model, voices, out = sys.argv[1:4]
k = Kokoro(model, voices)
SR = 24000

clips, timing, t = [], [], 0.0
for sc in SCENES:
    chunks = []
    if sc['vo']:
        # synthesise sentence by sentence so captions get real sentence timings
        sents = [s.strip() for s in re.split(r'(?<=[.?!])\s+', sc['vo']) if s.strip()]
        st = PRE
        for s in sents:
            a, sr = k.create(s, voice='bm_george', speed=0.95, lang='en-gb')
            a = a.astype(np.float32)
            chunks.append(dict(text=s, start=round(t + st, 3), end=round(t + st + len(a) / SR, 3), audio=a))
            st += len(a) / SR + 0.18
        vo_len = st - 0.18 - PRE
    else:
        vo_len = 0.0
    dur = PRE + vo_len + sc['extra']
    dur = round(dur * FPS) / FPS
    timing.append(dict(id=sc['id'], start=round(t, 4), dur=dur,
                       lines=[{kk: v for kk, v in c.items() if kk != 'audio'} for c in chunks]))
    clips.append((t, chunks))
    t += dur

total = t
vo = np.zeros(int(total * SR) + SR)
for _, chunks in clips:
    for c in chunks:
        i = int(c['start'] * SR)
        vo[i:i + len(c['audio'])] += c['audio']
vo = vo[:int(total * SR)]
vo = vo / (np.abs(vo).max() + 1e-9) * 0.9
sf.write(f'{out}/vo.wav', vo, SR)

# per-frame mouth envelope for lip-sync
hop = SR // FPS
env = [float(np.sqrt(np.mean(vo[i * hop:(i + 1) * hop] ** 2))) for i in range(int(total * FPS))]
m = max(env) or 1
env = [round(min(1.0, e / m * 2.2), 3) for e in env]
json.dump(dict(total=total, scenes=timing, mouth=env), open(f'{out}/timing.json', 'w'), indent=1)
print('total', round(total, 2), 's')
for s in timing:
    print(f"{s['id']:10s} {s['start']:7.2f} {s['dur']:6.2f}")
