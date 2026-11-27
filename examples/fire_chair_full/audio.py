"""Full soundtrack: per-scene BGM sections + SFX cues + voice-over with ducking. All synthesised with numpy.

usage: python3 audio.py <timing.json> <vo.wav> <out.wav>
"""
import json, sys, wave
import numpy as np
import soundfile as sf

TM = json.load(open(sys.argv[1]))
SR = 44100
DUR = TM['total']
N = int(DUR * SR) + SR
rng = np.random.default_rng(3)


def spec_filter(x, lo=None, hi=None, order=4):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    g = np.ones_like(f)
    if hi:
        g /= np.sqrt(1 + (f / hi) ** (2 * order))
    if lo:
        g /= np.sqrt(1 + (lo / f) ** (2 * order))
    return np.fft.irfft(X * g, len(x))


def put(buf, sig, at, gain=1.0):
    i = int(at * SR)
    if i < 0:
        sig, i = sig[-i:], 0
    j = min(len(buf), i + len(sig))
    if j > i:
        buf[i:j] += sig[:j - i] * gain


def env(n, a, d):
    tt = np.arange(n) / SR
    return np.minimum(tt / max(a, 1e-4), 1) * np.exp(-tt / d)


def mtof(m):
    return 440 * 2 ** ((m - 69) / 12)


def pluck(freq, dur=1.4, bright=0.5):
    L = int(dur * SR)
    P = max(2, int(SR / freq))
    y = np.zeros(L + P + 1)
    y[:P] = spec_filter(rng.uniform(-1, 1, P * 4), hi=2000 + 6000 * bright)[:P]
    for s in range(P, len(y), P):
        e = min(s + P, len(y))
        idx = np.arange(s, e)
        y[idx] = 0.497 * (y[idx - P] + y[idx - P - 1])
    y = y[:L]
    return y / (np.abs(y).max() + 1e-9) * env(L, 0.002, dur * 0.5)


def timpani(freq=55, dur=1.8):
    L = int(dur * SR)
    tt = np.arange(L) / SR
    f = freq * (1 + 0.15 * np.exp(-tt * 20))
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = (np.sin(ph) + 0.4 * np.sin(1.5 * ph)) * np.exp(-tt / 0.5)
    hit = spec_filter(rng.uniform(-1, 1, L), hi=1500) * np.exp(-tt / 0.03)
    return body + 0.6 * hit


def tick(dur=0.08, lo=5000):
    L = int(dur * SR)
    return spec_filter(rng.uniform(-1, 1, L), lo=lo) * env(L, 0.001, 0.02)


def pad(midis, dur, att=0.8):
    L = int(dur * SR)
    tt = np.arange(L) / SR
    s = sum(np.sin(2 * np.pi * mtof(m) * tt) + 0.3 * np.sin(4 * np.pi * mtof(m) * tt + 0.5) for m in midis)
    e = np.minimum(tt / att, 1) * np.minimum((dur - tt) / att, 1)
    return s * np.clip(e, 0, 1) / len(midis)


def drone(midis, dur, cutoff=500):
    L = int(dur * SR)
    tt = np.arange(L) / SR
    s = np.zeros(L)
    for m in midis:
        f = mtof(m)
        s += 2 * ((tt * f + 0.3 * np.sin(tt * 0.7)) % 1) - 1
        s += 2 * ((tt * f * 1.003) % 1) - 1
    return spec_filter(s, hi=cutoff, order=2) / len(midis)


def reverb(x, secs=2.2, mix=0.25):
    L = int(secs * SR)
    ir = rng.normal(0, 1, L) * np.exp(-np.arange(L) / SR / (secs / 6))
    ir = spec_filter(ir, hi=5000)
    n = len(x) + L
    nf = 1 << (n - 1).bit_length()
    wet = np.fft.irfft(np.fft.rfft(x, nf) * np.fft.rfft(ir, nf), nf)[:len(x)]
    wet /= (np.abs(wet).max() + 1e-9) / (np.abs(x).max() + 1e-9)
    return x * (1 - mix) + wet * mix


# ---------------------------------------------------------------- music sections
def sec_dark(dur, intense=0.0):
    m = drone([38, 45, 50], dur) * 0.5
    beat = 60 / 100
    chords = [[50, 53, 57, 62], [50, 53, 57, 65], [46, 50, 53, 58], [45, 49, 52, 57]]
    patt = [0, 2, 1, 3, 2, 1, 3, 2]
    t, bar = 0.2, 0
    while t < dur - 0.3:
        ch = chords[bar % 4]
        for k, p in enumerate(patt):
            at = t + k * beat / 2
            if at < dur - 0.3:
                put(m, pluck(mtof(ch[p] + (12 if intense > 0.5 else 0)), 1.3, 0.4), at, 0.3 if k % 2 == 0 else 0.2)
        put(m, pluck(mtof(ch[0] - 12), 2.0, 0.2), t, 0.45)
        put(m, timpani(55 if bar % 2 == 0 else 49), t, 0.45 + 0.3 * intense)
        t += 4 * beat
        bar += 1
    return m


def sec_pompous(dur):
    """bouncy court music, G major, 126 bpm, oom-pah + lute melody + tambourine"""
    m = np.zeros(int(dur * SR) + SR)
    beat = 60 / 126
    prog = [(43, [59, 62, 67]), (50, [57, 62, 66]), (48, [60, 64, 67]), (50, [57, 62, 66])]
    scale = [67, 69, 71, 72, 74, 76, 78, 79]
    mel_i = 4
    r = np.random.default_rng(21)
    t, bar = 0.0, 0
    while t < dur:
        root, ch = prog[bar % 4]
        for b in range(4):
            at = t + b * beat
            if at >= dur:
                break
            if b % 2 == 0:
                put(m, pluck(mtof(root - (0 if b == 0 else -7)), 0.9, 0.3), at, 0.5)
            else:
                for n in ch:
                    put(m, pluck(mtof(n), 0.6, 0.5), at, 0.13)
            put(m, tick(), at + beat / 2, 0.12)
            put(m, tick(), at, 0.08)
            # melody: eighth notes random walk on the scale, land on chord tones
            for h in range(2):
                if r.random() < 0.8:
                    mel_i = int(np.clip(mel_i + r.choice([-2, -1, 1, 1, 2]), 0, len(scale) - 1))
                    put(m, pluck(mtof(scale[mel_i]), 0.5, 0.7), at + h * beat / 2, 0.22)
        t += 4 * beat
        bar += 1
    return m[:int(dur * SR)]


def sec_tension(dur, pulse_bpm=70):
    m = drone([38, 44], dur, 350) * 0.55
    beat = 60 / pulse_bpm
    t = 0.3
    k = 0
    while t < dur:
        put(m, timpani(41, 1.0), t, 0.35)
        put(m, timpani(41, 0.8), t + 0.28, 0.2)
        if k % 2 == 1:
            put(m, pluck(mtof([74, 77, 73, 70][(k // 2) % 4]), 2.0, 0.3), t + 0.5, 0.18)
        t += beat
        k += 1
    return m


def sec_march(dur):
    m = drone([38, 45], dur, 450) * 0.45
    beat = 60 / 112
    t, k = 0.0, 0
    while t < dur:
        put(m, timpani(55 if k % 4 == 0 else 49, 0.9), t, 0.45)
        put(m, tick(0.05, 2500), t + beat / 2, 0.25)
        if k % 4 == 3:
            for j in range(3):
                put(m, timpani(62, 0.3), t + beat * (0.25 + j * 0.25), 0.18)
        if k % 2 == 0:
            put(m, pluck(mtof([62, 65, 64, 61][(k // 2) % 4]), 1.0, 0.5), t, 0.25)
        t += beat
        k += 1
    return m


def sec_dawn(dur):
    m = pad([53, 57, 60, 65], dur, 1.2) * 0.35
    beat = 60 / 84
    seq = [65, 69, 72, 77, 76, 72, 69, 72]
    chords = [[53, 57, 60], [50, 53, 57], [46, 50, 53], [48, 52, 55]]
    t, k = 0.3, 0
    while t < dur - 0.5:
        put(m, pluck(mtof(seq[k % 8]), 1.8, 0.4), t, 0.26)
        if k % 4 == 0:
            ch = chords[(k // 4) % 4]
            put(m, pad(ch, min(4 * beat + 0.5, dur - t), 0.4), t, 0.25)
            put(m, pluck(mtof(ch[0] - 12), 2.5, 0.2), t, 0.4)
        t += beat / 2
        k += 1
    return m


def sec_title(dur):
    m = np.zeros(int(dur * SR))
    put(m, timpani(41, 3.0), 0.2, 1.0)
    L = int((dur - 0.3) * SR)
    tt = np.arange(L) / SR
    chord = sum(np.sign(np.sin(2 * np.pi * mtof(n) * tt)) for n in (38, 50, 53, 57))
    chord = spec_filter(chord, hi=1200, order=2) * np.minimum(tt / 0.05, 1) * np.exp(-tt / 1.6)
    put(m, chord, 0.2, 0.14)
    return m


MOOD = {'coldopen': lambda d: sec_dark(d), 'castle': sec_pompous, 'field': sec_pompous, 'feast': sec_pompous,
        'forge': lambda d: sec_tension(d, 66), 'march': sec_march, 'gate': sec_march,
        'barrel': lambda d: sec_tension(d, 80), 'trial': lambda d: sec_tension(d, 90),
        'firechair': lambda d: sec_dark(d, 1.0), 'dawn': sec_dawn, 'title': sec_title}


def music():
    buf = np.zeros(N)
    # consecutive scenes with the same music function share one continuous section
    groups = []
    for s in TM['scenes']:
        key = {'castle': 'p', 'field': 'p', 'feast': 'p', 'march': 'm', 'gate': 'm'}.get(s['id'], s['id'])
        if groups and groups[-1][0] == key:
            groups[-1][2] += s['dur']
        else:
            groups.append([key, s['id'], s['dur'], s['start']])
    for key, sid, dur, start in groups:
        sec = MOOD[sid](dur + 0.4)
        L = len(sec)
        fade = np.ones(L)
        fi, fo = int(0.05 * SR), int(0.45 * SR)
        fade[:fi] = np.linspace(0, 1, fi)
        fade[-fo:] = np.linspace(1, 0, fo)
        put(buf, sec * fade, start)
    return reverb(buf, 2.4, 0.28)


# ---------------------------------------------------------------- SFX
def noise_bed(dur, lo, hi, mod=1.0):
    L = int(dur * SR)
    tt = np.arange(L) / SR
    s = spec_filter(rng.uniform(-1, 1, L), lo=lo, hi=hi, order=2)
    s *= 0.65 + 0.35 * np.sin(tt * 2.1 * mod) * np.sin(tt * 1.3 * mod + 1)
    e = np.minimum(np.minimum(tt / 0.3, 1), np.minimum((dur - tt) / 0.3, 1))
    return s / (np.abs(s).max() + 1e-9) * e


def fire(dur):
    s = noise_bed(dur, 80, 900) * 0.6
    cr = np.zeros(len(s))
    for at in rng.uniform(0, dur, int(dur * 16)):
        L = int(rng.uniform(0.004, 0.02) * SR)
        put(cr, rng.uniform(-1, 1, L) * env(L, 0.0005, 0.004), at, rng.uniform(0.2, 1))
    cr = spec_filter(cr, lo=1200)
    return s + cr / (np.abs(cr).max() + 1e-9) * 0.4


def murmur(dur):
    L = int(dur * SR)
    out = np.zeros(L)
    for at in np.arange(0, dur, 0.18):
        l = int(rng.uniform(0.15, 0.4) * SR)
        f = rng.uniform(140, 260)
        tt = np.arange(l) / SR
        v = np.sign(np.sin(2 * np.pi * f * tt * (1 + 0.1 * np.sin(tt * 20)))) * np.sin(np.pi * tt / tt[-1])
        put(out, v, at + rng.uniform(0, 0.1), rng.uniform(0.2, 0.6))
    return spec_filter(out, lo=200, hi=900) / (np.abs(out).max() + 1e-9)


def whoosh(dur=0.45, rev=False):
    L = int(dur * SR)
    k = np.arange(L) / L
    n = rng.uniform(-1, 1, L)
    s = spec_filter(n, lo=300, hi=1200) * (1 - k) + spec_filter(n, lo=1500, hi=6000) * k
    s *= np.sin(np.pi * k) ** 2
    return s[::-1] if rev else s


def bell(f=196, dur=4.0):
    L = int(dur * SR)
    tt = np.arange(L) / SR
    out = sum(a * np.sin(2 * np.pi * f * r * tt) * np.exp(-tt / d)
              for r, a, d in ((0.5, .6, 3.5), (1, 1, 2.5), (1.19, .5, 2), (1.5, .4, 1.6), (2, .35, 1.2), (2.74, .2, .8)))
    return out * np.minimum(tt / 0.003, 1)


def clank(base=1870, decay=1.0):
    L = int(0.9 * SR)
    tt = np.arange(L) / SR
    s = sum(np.sin(2 * np.pi * base * r * tt) * np.exp(-tt / (d * decay))
            for r, d in ((1, .25), (1.46, .18), (1.82, .12), (2.74, .08)))
    return s + rng.uniform(-1, 1, L) * np.exp(-tt / 0.01)


def sweep(f0, f1, dur, vib=0.0, shape=np.sin):
    L = int(dur * SR)
    tt = np.arange(L) / SR
    f = f0 + (f1 - f0) * tt / dur + vib * np.sin(2 * np.pi * 14 * tt)
    return shape(2 * np.pi * np.cumsum(f) / SR)


def gulp():
    s = sweep(180, 680, 0.25)
    return spec_filter(s * np.sin(np.pi * np.arange(len(s)) / len(s)), hi=900)


def boing():
    s = sweep(300, 550, 0.7, 60)
    return s * np.exp(-np.arange(len(s)) / SR / 0.3)


def impact():
    L = int(1.5 * SR)
    tt = np.arange(L) / SR
    sub = np.sin(2 * np.pi * np.cumsum(60 * np.exp(-tt * 3) + 30) / SR) * np.exp(-tt / 0.6)
    return sub + 0.7 * spec_filter(rng.uniform(-1, 1, L), hi=3000) * np.exp(-tt / 0.08)


def thud():
    L = int(0.35 * SR)
    tt = np.arange(L) / SR
    return np.sin(2 * np.pi * np.cumsum(110 * np.exp(-tt * 8) + 50) / SR) * np.exp(-tt / 0.08) + \
        0.4 * spec_filter(rng.uniform(-1, 1, L), hi=800) * np.exp(-tt / 0.03)


def riser(dur=0.7):
    L = int(dur * SR)
    tt = np.arange(L) / SR
    return spec_filter(rng.uniform(-1, 1, L), lo=800, hi=8000) * (tt / dur) ** 3


def chirp():
    s = np.zeros(int(0.5 * SR))
    for k in range(3):
        c = sweep(2600, 4200, 0.07) * np.sin(np.pi * np.arange(int(0.07 * SR)) / int(0.07 * SR))
        put(s, c, k * 0.11, 1)
    return s


def burp():
    L = int(0.7 * SR)
    tt = np.arange(L) / SR
    f = 75 + 25 * np.sin(tt * 9) + 10 * rng.standard_normal(L).cumsum() / np.sqrt(L)
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (0.6 + 0.4 * np.sin(tt * 47))
    s = spec_filter(s, lo=60, hi=700) * np.sin(np.pi * tt / tt[-1]) ** 0.5
    return s


def chew(dur):
    out = np.zeros(int(dur * SR))
    for at in np.arange(0, dur, 0.3):
        l = int(0.1 * SR)
        put(out, spec_filter(rng.uniform(-1, 1, l), lo=200, hi=1500) * env(l, 0.01, 0.03), at, 0.8)
    return out


def creak(dur=0.8):
    L = int(dur * SR)
    tt = np.arange(L) / SR
    f = 70 + 40 * np.abs(np.sin(tt * 9)) + 20 * tt
    s = (2 * ((np.cumsum(f) / SR) % 1) - 1)
    return spec_filter(s, lo=300, hi=2500) * np.sin(np.pi * tt / dur)


def ding():
    return bell(1320, 1.2) * 0.6


def footsteps(dur, rate=9):
    out = np.zeros(int(dur * SR))
    for at in np.sort(rng.uniform(0, dur, int(dur * rate))):
        put(out, thud() * 0.5, at, rng.uniform(0.3, 1))
    return out


def scratch(dur):
    L = int(dur * SR)
    tt = np.arange(L) / SR
    return spec_filter(rng.uniform(-1, 1, L), lo=3000, hi=9000) * (0.5 + 0.5 * np.sign(np.sin(tt * 30))) * 0.5


def clatter():
    s = np.zeros(int(0.8 * SR))
    for k in range(5):
        put(s, clank(900 + 300 * k, 0.4), k * 0.07, 0.5)
    return s


def scene(sid):
    for s in TM['scenes']:
        if s['id'] == sid:
            L = [dict(start=l['start'] - s['start'], end=l['end'] - s['start']) for l in s['lines']]
            return s['start'], s['dur'], L


def sfx():
    b = np.zeros(N)
    # whoosh on hard cuts
    for i, s in enumerate(TM['scenes'][1:], 1):
        if s['id'] not in ('dawn', 'title'):
            put(b, whoosh(0.4), s['start'] - 0.25, 0.35)
    st, d, L = scene('coldopen')
    put(b, fire(d), st, 0.35)
    put(b, murmur(d), st, 0.12)
    put(b, bell(), st + 0.3, 0.25)
    put(b, bell(), st + 2.6, 0.18)
    put(b, clank(), st + 8.1, 0.3)
    put(b, gulp(), st + 9.35, 0.6)
    st, d, L = scene('castle')
    put(b, impact() * 0.6, st + 0.02, 0.55)
    for at in (1.5, 3.8, 6.9):
        put(b, chirp(), st + at, 0.12)
    st, d, L = scene('field')
    for k in range(4):
        put(b, thud(), st + 1.9 * (k + 0.5), 0.45)
    put(b, scratch(d), st, 0.04)
    for at in (0.8, 4.4):
        put(b, chirp(), st + at, 0.1)
    st, d, L = scene('feast')
    put(b, murmur(d), st, 0.08)
    put(b, fire(d), st, 0.06)
    t_eat = L[1]['start'] + 1.55
    put(b, chew(t_eat - 0.3), st + 0.3, 0.25)
    put(b, whoosh(0.3), st + t_eat - 0.15, 0.6)
    put(b, chew(d - t_eat - 0.6), st + t_eat + 0.5, 0.25)
    put(b, burp(), st + L[1]['end'] + 0.15, 0.7)
    st, d, L = scene('forge')
    put(b, fire(d), st, 0.25)
    l3 = L[2]['start']
    t = 0.8 * 0.7
    while t < l3 - 0.3:
        put(b, clank(1500, 1.6), st + t, 0.32)
        t += 0.8
    for at in np.arange(0.5, d, 0.9):
        put(b, sweep(4300, 4500, 0.05) * 0.3, st + at, 0.05)  # crickets
    st, d, L = scene('march')
    put(b, footsteps(d), st, 0.2)
    put(b, murmur(d), st, 0.2)
    put(b, fire(d), st, 0.15)
    st, d, L = scene('gate')
    put(b, fire(d), st, 0.12)
    put(b, murmur(d), st, 0.15)
    see = L[0]['start'] + 0.8
    put(b, boing() * 0.5, st + see, 0.35)
    run_t = L[0]['end'] - 0.55
    put(b, clatter(), st + run_t, 0.5)
    put(b, whoosh(0.5), st + run_t + 0.1, 0.6)
    put(b, footsteps(1.2, 14), st + run_t, 0.4)
    st, d, L = scene('barrel')
    put(b, creak(0.8), st + 1.15, 0.5)
    put(b, ding(), st + L[1]['start'] + 0.7, 0.4)
    put(b, fire(d), st, 0.12)
    st, d, L = scene('trial')
    put(b, murmur(d), st, 0.18)
    put(b, whoosh(0.35, True), st + L[1]['start'] - 0.35, 0.4)
    put(b, impact() * 0.5, st + L[1]['start'], 0.35)
    put(b, gulp(), st + L[1]['end'] - 0.3, 0.5)
    st, d, L = scene('firechair')
    tc = d - 3.4
    put(b, fire(d), st, 0.45)
    put(b, clank(), st + 2.0, 0.3)
    put(b, riser(0.4), st + tc - 0.4, 0.5)
    put(b, impact(), st + tc, 0.6)
    put(b, boing(), st + tc + 0.6, 0.45)
    st, d, L = scene('dawn')
    for at in (0.6, 2.2, 3.9, 6.1, 8.4, 10.2):
        put(b, chirp(), st + at, 0.14)
    put(b, noise_bed(d, 200, 1200, 0.4), st, 0.05)
    st, d, L = scene('title')
    put(b, riser(0.6), st - 0.4, 0.3)
    put(b, impact(), st + 0.2, 0.9)
    put(b, fire(d), st, 0.2)
    return reverb(b, 1.2, 0.12)


def norm(x, peak):
    return x / (np.abs(x).max() + 1e-9) * peak


if __name__ == '__main__':
    vo24, sr = sf.read(sys.argv[2])
    tv = np.arange(int(len(vo24) * SR / sr)) / SR
    vo = np.interp(tv, np.arange(len(vo24)) / sr, vo24)
    vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]
    # ducking envelope from VO
    hop = 1024
    e = np.array([np.sqrt(np.mean(vo[i:i + hop] ** 2)) for i in range(0, N, hop)])
    act = (e > 0.02).astype(float)
    k = np.ones(18) / 18
    act = np.clip(np.convolve(act, k, 'same') * 1.6, 0, 1)
    duck = 1 - 0.6 * np.repeat(act, hop)[:N]
    mus = norm(music(), 0.5) * duck
    fx = norm(sfx(), 0.6) * (1 - 0.3 * (1 - duck))
    mix = mus + fx + norm(vo, 0.85)
    mix = np.tanh(mix * 1.1) * 0.92
    T = np.arange(N) / SR
    mix *= np.interp(T, [0, 0.2, DUR - 0.9, DUR], [0, 1, 1, 0])
    mix = mix[:int(DUR * SR)]
    d = int(0.011 * SR)
    right = mix.copy()
    right[d:] = 0.6 * mix[d:] + 0.4 * mix[:-d]
    pcm = (np.clip(np.stack([mix, right], 1), -1, 1) * 32767).astype('<i2')
    with wave.open(sys.argv[3], 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print('ok', DUR)
