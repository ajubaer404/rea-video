"""Synthesised BGM (dark medieval: drone + lute plucks + timpani) and SFX, all numpy."""
import sys, wave
import numpy as np

SR, DUR = 44100, 15.0
N = int(SR * DUR)
rng = np.random.default_rng(3)
t_all = np.arange(N) / SR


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
    j = min(N, i + len(sig))
    buf[i:j] += sig[:j - i] * gain


def env(n, a, d):
    """attack seconds, exponential decay time-constant seconds"""
    tt = np.arange(n) / SR
    return np.minimum(tt / max(a, 1e-4), 1) * np.exp(-tt / d)


def mtof(m):
    return 440 * 2 ** ((m - 69) / 12)


def pluck(freq, dur=1.6, bright=0.5):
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


def reverb(x, secs=2.2, mix=0.25):
    L = int(secs * SR)
    ir = rng.normal(0, 1, L) * np.exp(-np.arange(L) / SR / (secs / 6))
    ir = spec_filter(ir, hi=5000)
    n = len(x) + L
    nf = 1 << (n - 1).bit_length()
    wet = np.fft.irfft(np.fft.rfft(x, nf) * np.fft.rfft(ir, nf), nf)[:len(x)]
    wet /= (np.abs(wet).max() + 1e-9) / (np.abs(x).max() + 1e-9)
    return x * (1 - mix) + wet * mix


# ---------------------------------------------------------------- BGM
def bgm():
    m = np.zeros(N)
    # drone D2 + A2, slow swell, filtered saw
    for midi, g in ((38, 0.5), (45, 0.35), (50, 0.18)):
        f = mtof(midi)
        saw = 2 * ((t_all * f + 0.3 * np.sin(t_all * 0.7)) % 1) - 1
        saw += 2 * ((t_all * f * 1.003) % 1) - 1
        m += spec_filter(saw, hi=500, order=2) * g
    m *= np.minimum(t_all / 2.5, 1) * 0.22
    # lute arpeggio, 100 bpm eighths: Dm | Dm | Bb | A  (repeats)
    beat = 60 / 100
    chords = [[50, 53, 57, 62], [50, 53, 57, 65], [46, 50, 53, 58], [45, 49, 52, 57]]
    patt = [0, 2, 1, 3, 2, 1, 3, 2]
    tt, bar = 0.6, 0
    while tt < 12.4:
        ch = chords[bar % 4]
        for k, p in enumerate(patt):
            at = tt + k * beat / 2
            if at >= 12.4:
                break
            g = 0.32 if k % 2 == 0 else 0.22
            if at > 9.5:  # tension: up an octave, louder
                g *= 1.3
            put(m, pluck(mtof(ch[p] + (12 if at > 9.5 else 0)), 1.4, 0.4), at, g)
        # bass on downbeat
        put(m, pluck(mtof(ch[0] - 12), 2.2, 0.2), tt, 0.45)
        tt += 4 * beat
        bar += 1
    # timpani: downbeats from shot B, roll before the close-up cut
    for at in np.arange(4.5, 9.0, 4 * beat):
        put(m, timpani(55), at, 0.5)
    for k, at in enumerate(np.linspace(8.6, 9.45, 12)):
        put(m, timpani(55, 0.5), at, 0.15 + 0.03 * k)
    for at in np.arange(9.5, 12.4, 2 * beat):
        put(m, timpani(49, 1.2), at, 0.55)
    # title: low hit + sustained Dm brass-ish chord
    put(m, timpani(41, 3.0), 12.5, 1.0)
    L = int(2.5 * SR)
    tt_ = np.arange(L) / SR
    chord = sum(np.sign(np.sin(2 * np.pi * mtof(n) * tt_)) for n in (38, 50, 53, 57))
    chord = spec_filter(chord, hi=1200, order=2) * np.minimum(tt_ / 0.05, 1) * np.exp(-tt_ / 1.3)
    put(m, chord, 12.5, 0.12)
    return reverb(m, 2.5, 0.3)


# ---------------------------------------------------------------- SFX
def fire_bed():
    noise = rng.uniform(-1, 1, N)
    roar = spec_filter(noise, lo=80, hi=900, order=2)
    roar *= 0.6 + 0.4 * np.sin(t_all * 3.1) * np.sin(t_all * 1.7)
    crack = np.zeros(N)
    for at in np.sort(rng.uniform(0, DUR, 260)):
        L = int(rng.uniform(0.004, 0.02) * SR)
        c = rng.uniform(-1, 1, L) * env(L, 0.0005, 0.004)
        put(crack, c, at, rng.uniform(0.2, 1.0))
    crack = spec_filter(crack, lo=1200)
    bed = roar / np.abs(roar).max() * 0.5 + crack / np.abs(crack).max() * 0.35
    # level by shot: distant in A, close in B, intense in C, fade in title
    lvl = np.interp(t_all, [0, 4.5, 4.51, 9.5, 9.51, 12.5, 14.5, 15], [0.35, 0.45, 0.7, 0.75, 1.0, 1.0, 0.3, 0])
    return bed * lvl


def whoosh(dur=0.5, rev=False):
    L = int(dur * SR)
    tt = np.arange(L) / SR
    n = rng.uniform(-1, 1, L)
    lo = spec_filter(n, lo=300, hi=1200)
    hi = spec_filter(n, lo=1500, hi=6000)
    k = tt / dur
    s = lo * (1 - k) + hi * k
    e = np.sin(np.pi * k) ** 2
    s = s * e
    return s[::-1] if rev else s


def bell(f=220, dur=4.0):
    L = int(dur * SR)
    tt = np.arange(L) / SR
    out = np.zeros(L)
    for ratio, a, d in ((0.5, 0.6, 3.5), (1, 1, 2.5), (1.19, 0.5, 2), (1.5, 0.4, 1.6), (2, 0.35, 1.2), (2.74, 0.2, .8)):
        out += a * np.sin(2 * np.pi * f * ratio * tt) * np.exp(-tt / d)
    return out * np.minimum(tt / 0.003, 1)


def clank():
    L = int(0.6 * SR)
    tt = np.arange(L) / SR
    s = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt / d) for f, d in ((1870, .25), (2730, .18), (3410, .12), (5120, .08)))
    s += rng.uniform(-1, 1, L) * np.exp(-tt / 0.01)
    return s


def gulp():
    L = int(0.25 * SR)
    tt = np.arange(L) / SR
    f = 180 + 500 * (tt / 0.25) ** 2
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / 0.25)
    return spec_filter(s, hi=900)


def boing():
    L = int(0.7 * SR)
    tt = np.arange(L) / SR
    f = 300 + 250 * tt / 0.7 + 60 * np.sin(2 * np.pi * 14 * tt)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.3)


def impact():
    L = int(1.5 * SR)
    tt = np.arange(L) / SR
    sub = np.sin(2 * np.pi * np.cumsum(60 * np.exp(-tt * 3) + 30) / SR) * np.exp(-tt / 0.6)
    n = spec_filter(rng.uniform(-1, 1, L), hi=3000) * np.exp(-tt / 0.08)
    return sub + 0.7 * n


def riser(dur=0.7):
    L = int(dur * SR)
    tt = np.arange(L) / SR
    n = spec_filter(rng.uniform(-1, 1, L), lo=800, hi=8000)
    return n * (tt / dur) ** 3


def sfx():
    s = fire_bed() * 0.55
    put(s, bell(196), 0.3, 0.22)
    put(s, bell(196), 2.6, 0.16)
    put(s, whoosh(0.45), 4.28, 0.9)
    put(s, clank(), 7.47, 0.35)
    put(s, gulp(), 8.25, 0.7)
    put(s, riser(0.35), 9.15, 0.6)
    put(s, impact(), 9.5, 0.6)
    put(s, boing(), 10.25, 0.45)
    put(s, riser(0.8), 11.7, 0.5)
    put(s, impact(), 12.5, 1.0)
    put(s, whoosh(0.6, rev=True), 12.0, 0.5)
    return reverb(s, 1.2, 0.15)


def norm(x, peak):
    return x / (np.abs(x).max() + 1e-9) * peak


if __name__ == '__main__':
    music = norm(bgm(), 0.8)
    effects = norm(sfx(), 0.75)
    mix = music + effects
    mix = np.tanh(mix * 1.2) * 0.9
    fade = np.interp(t_all, [0, 0.3, DUR - 0.8, DUR], [0, 1, 1, 0])
    mix *= fade
    # slight stereo: delay music on right channel by 12ms
    d = int(0.012 * SR)
    right = mix.copy()
    right[d:] = mix[:-d] * 0.5 + mix[d:] * 0.5
    st = np.stack([mix, right], 1)
    pcm = (np.clip(st, -1, 1) * 32767).astype('<i2')
    with wave.open(sys.argv[1], 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
