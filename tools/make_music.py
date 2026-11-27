"""Render the game's chiptune music to assets/music/*.ogg.

Public-domain classical tunes played in a bouncy 8-bit style: a square-wave
lead, a triangle "oom-pah" bass and a noise hi-hat. Run it again after editing
a tune (needs ffmpeg for the .ogg step):

    python tools/make_music.py
"""
import array
import math
import os
import random
import subprocess
import wave

RATE = 22050
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "assets", "music")

NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def freq(note):
    """'C#5' -> Hz. 'r' is a rest."""
    if note == "r":
        return 0.0
    n = NAMES[note[0]]
    i = 1
    while note[i] in "#b":
        n += 1 if note[i] == "#" else -1
        i += 1
    octave = int(note[i:])
    midi = 12 * (octave + 1) + n
    return 440.0 * 2 ** ((midi - 69) / 12)


def seq(s):
    """'G4 4 D4 2 r 2' -> [('G4', 4), ('D4', 2), ('r', 2)] (durations in 16ths)."""
    t = s.split()
    return [(t[i], int(t[i + 1])) for i in range(0, len(t), 2)]


# --- tunes ----------------------------------------------------------------------------
# melody: (note, 16ths). chords: (bass root, 16ths) -> oom-pah bass on root + fifth.

TUNES = {}

# Mozart, Rondo alla Turca (Turkish March)
TUNES["title"] = dict(bpm=126, duty=0.25, swing=False, melody=seq("""
    B4 1 A4 1 G#4 1 A4 1 C5 2 r 2   D5 1 C5 1 B4 1 C5 1 E5 2 r 2
    F5 1 E5 1 D#5 1 E5 1 B5 1 A5 1 G#5 1 A5 1   B5 1 A5 1 G#5 1 A5 1 C6 4
    A5 2 C6 2 B5 2 A5 2   G5 2 A5 2 B5 2 A5 2   G5 2 A5 2 B5 2 A5 2   G5 2 F#5 2 E5 4
    B4 1 A4 1 G#4 1 A4 1 C5 2 r 2   D5 1 C5 1 B4 1 C5 1 E5 2 r 2
    F5 1 E5 1 D#5 1 E5 1 B5 1 A5 1 G#5 1 A5 1   B5 1 A5 1 G#5 1 A5 1 C6 4
    A5 2 C6 2 B5 2 A5 2   G#5 2 A5 2 E5 2 F5 2   D5 2 C5 2 B4 2 G#4 2   A4 4 r 4
"""), chords=seq("""
    A2 8 A2 8 A2 8 A2 8 E2 8 E2 8
    A2 8 A2 8 A2 8 A2 8 E2 8 A2 8
"""))

# Mozart, Eine kleine Nachtmusik
TUNES["deck"] = dict(bpm=132, duty=0.25, melody=seq("""
    G4 4 r 2 D4 2 G4 4 r 2 D4 2   G4 2 D4 2 G4 2 B4 2 D5 4 r 4
    C5 4 r 2 A4 2 C5 4 r 2 A4 2   C5 2 A4 2 F#4 2 A4 2 D4 4 r 4
    G4 4 r 2 D4 2 G4 4 r 2 D4 2   G4 2 D4 2 G4 2 B4 2 D5 4 r 4
    C5 4 r 2 A4 2 C5 4 r 2 A4 2   C5 2 A4 2 F#4 2 A4 2 G4 4 r 4
    G5 4 G5 4 B5 3 A5 1 G5 2 G5 2   G5 2 F#5 2 F#5 4 A5 3 C6 1 F#5 2 A5 2
    G5 4 G5 4 B5 3 A5 1 G5 2 G5 2   G5 2 F#5 2 F#5 4 A5 2 F#5 2 G5 4
"""), chords=seq("""
    G2 16 G2 16 D2 16 D2 16 G2 16 G2 16 D2 16 G2 16
    G2 16 D2 16 G2 16 D2 8 G2 8
"""))

# Petzold, Minuet in G (from the Anna Magdalena notebook)
TUNES["hangar"] = dict(bpm=120, duty=0.5, melody=seq("""
    D5 4 G4 2 A4 2 B4 2 C5 2   D5 4 G4 4 G4 4
    E5 4 C5 2 D5 2 E5 2 F#5 2  G5 4 G4 4 G4 4
    C5 4 D5 2 C5 2 B4 2 A4 2   B4 4 C5 2 B4 2 A4 2 G4 2
    F#4 4 G4 2 A4 2 B4 2 G4 2  A4 12
    D5 4 G4 2 A4 2 B4 2 C5 2   D5 4 G4 4 G4 4
    E5 4 C5 2 D5 2 E5 2 F#5 2  G5 4 G4 4 G4 4
    C5 4 D5 2 C5 2 B4 2 A4 2   B4 4 C5 2 B4 2 A4 2 G4 2
    A4 4 B4 2 A4 2 G4 2 F#4 2  G4 12
"""), chords=seq("""
    G2 12 G2 12 C3 12 G2 12 C3 12 G2 12 D2 12 D2 12
    G2 12 G2 12 C3 12 G2 12 C3 12 G2 12 D2 12 G2 12
"""), waltz=True)

# Offenbach, Galop infernal (the Can-can)
TUNES["below"] = dict(bpm=150, duty=0.25, melody=seq("""
    G4 4 G4 2 A4 2 C5 2 B4 2 A4 2 D5 2   D5 4 D5 2 E5 2 B4 2 C5 2 A4 2 A4 2
    A4 4 A4 2 C5 2 B4 2 A4 2 G4 2 G5 2   F#5 2 E5 2 D5 2 C5 2 B4 2 A4 2 G4 2 r 2
    G4 4 G4 2 A4 2 C5 2 B4 2 A4 2 D5 2   D5 4 D5 2 E5 2 B4 2 C5 2 A4 2 A4 2
    A4 4 A4 2 C5 2 B4 2 A4 2 G4 2 D5 2   B4 2 A4 2 G4 4 G5 4 r 4
"""), chords=seq("""
    G2 16 D2 16 D2 16 G2 16 G2 16 D2 16 D2 8 G2 8 G2 16
"""))

# Beethoven, Ode to Joy
TUNES["island"] = dict(bpm=116, duty=0.25, melody=seq("""
    E5 4 E5 4 F5 4 G5 4  G5 4 F5 4 E5 4 D5 4  C5 4 C5 4 D5 4 E5 4  E5 6 D5 2 D5 8
    E5 4 E5 4 F5 4 G5 4  G5 4 F5 4 E5 4 D5 4  C5 4 C5 4 D5 4 E5 4  D5 6 C5 2 C5 8
    D5 4 D5 4 E5 4 C5 4  D5 4 E5 2 F5 2 E5 4 C5 4  D5 4 E5 2 F5 2 E5 4 D5 4  C5 4 D5 4 G4 8
    E5 4 E5 4 F5 4 G5 4  G5 4 F5 4 E5 4 D5 4  C5 4 C5 4 D5 4 E5 4  D5 6 C5 2 C5 8
"""), chords=seq("""
    C3 16 G2 16 C3 16 G2 16 C3 16 G2 16 C3 16 G2 8 C3 8
    G2 16 G2 16 G2 16 G2 16 C3 16 G2 16 C3 16 G2 8 C3 8
"""))

# Grieg, In the Hall of the Mountain King (speeds up every time round)
_mk = seq("""
    B3 2 C#4 2 D4 2 E4 2 F#4 2 D4 2 F#4 4   F4 2 C#4 2 F4 4 E4 2 C4 2 E4 4
    B3 2 C#4 2 D4 2 E4 2 F#4 2 D4 2 F#4 2 B4 2   A4 2 F#4 2 D4 2 F#4 2 A4 8
    B3 2 C#4 2 D4 2 E4 2 F#4 2 D4 2 F#4 4   F4 2 C#4 2 F4 4 E4 2 C4 2 E4 4
    B3 2 C#4 2 D4 2 E4 2 F#4 2 D4 2 F#4 2 B4 2   A4 2 F#4 2 D4 2 F#4 2 B3 8
""")
_mkc = seq("B1 16 B1 16 B1 16 F#1 16 B1 16 B1 16 B1 16 B1 16")
TUNES["kraken"] = dict(bpm=[120, 150, 185], duty=0.5, melody=_mk, chords=_mkc, octave_up=True)

# Ending: Ode to Joy again, brighter and faster
TUNES["end"] = dict(TUNES["island"], bpm=138, duty=0.125)


# --- synth ----------------------------------------------------------------------------

def render_pass(t, bpm, buf_len_hint=0):
    step = 60.0 / bpm / 4  # seconds per 16th
    mel, chords = t["melody"], t["chords"]
    total = sum(d for _, d in mel)
    n = int(total * step * RATE)
    out = [0.0] * n
    duty = t.get("duty", 0.25)
    up = 2.0 if t.get("octave_up") else 1.0

    # lead: square wave with a short decay, slight vibrato on long notes
    pos = 0
    for note, d in mel:
        f = freq(note) * up
        length = int(d * step * RATE)
        if f:
            per = RATE / f
            for i in range(int(length * 0.92)):
                env = 0.9 * max(0.55, 1.0 - i / RATE * 1.6)
                vib = 1.0 + (0.004 * math.sin(i / RATE * 34) if i > RATE * 0.18 else 0)
                ph = (i * vib / per) % 1.0
                out[pos + i] += (0.16 if ph < duty else -0.16) * env
        pos += length

    # bass: triangle oom-pah on root and fifth, cycling through the chord list
    pos, ci, beat = 0, 0, 0
    waltz = t.get("waltz")
    while pos < n:
        root, clen = chords[ci % len(chords)]
        ci += 1
        fr = freq(root)
        sub = 0
        while sub < clen and pos < n:
            if waltz:
                k = sub // 4
                f = fr if k == 0 else fr * 1.5 * (2 if k == 2 else 1)
                dlen = 4
            else:
                f = fr if (sub // 4) % 2 == 0 else fr * 1.5
                dlen = 4
            length = int(dlen * step * RATE)
            per = RATE / f
            for i in range(min(int(length * 0.8), n - pos)):
                ph = (i / per) % 1.0
                tri = 4 * ph - 1 if ph < 0.5 else 3 - 4 * ph
                out[pos + i] += 0.20 * tri
            pos += length
            sub += dlen
            beat += 1

    # drums: noise hi-hat on off-beats, a soft kick on beats
    rnd = random.Random(3)
    eighth = int(step * 2 * RATE)
    for k in range(0, n, eighth):
        idx = k // eighth
        if idx % 2 == 1:
            for i in range(min(int(RATE * 0.03), n - k)):
                out[k + i] += (rnd.random() * 2 - 1) * 0.05 * (1 - i / (RATE * 0.03))
        else:
            for i in range(min(int(RATE * 0.06), n - k)):
                f = 120 - i / RATE * 900
                out[k + i] += math.sin(i / RATE * f * math.tau) * 0.12 * (1 - i / (RATE * 0.06))
    return out


def render(name, t):
    bpms = t["bpm"] if isinstance(t["bpm"], list) else [t["bpm"], t["bpm"]]
    samples = []
    for bpm in bpms:
        samples += render_pass(t, bpm)
    pcm = array.array("h", (int(max(-1.0, min(1.0, s)) * 30000) for s in samples))
    os.makedirs(OUT, exist_ok=True)
    wav = os.path.join(OUT, name + ".wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
    ogg = os.path.join(OUT, name + ".ogg")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "3", ogg], check=True)
    os.remove(wav)
    print(f"{name}: {len(samples) / RATE:.1f}s -> {os.path.relpath(ogg)}")


if __name__ == "__main__":
    for name, t in TUNES.items():
        render(name, t)
