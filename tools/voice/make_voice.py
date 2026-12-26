#!/usr/bin/env python3
"""Génère res/sfx/forsure.wav (8 bits non signé, mono, 13400 Hz) pour le driver PCM XGM2.

Voix (4.1.1) : homme, en anglais, synthèse Piper (https://github.com/OHF-Voice/piper1-gpl) avec
un modèle dont les enregistrements sont dans le domaine public (rhasspy/piper-voices, en_US).
Aucune personnalité n'est imitée. Pour refaire la source :
  echo "For sure!" | python -m piper -m en_US-<voix>-medium.onnx --length-scale 1.25 -f raw.wav
Usage : python3 tools/voice/make_voice.py [source.wav [sortie.wav]]
Sans argument : tools/voice/raw.wav (versionné) -> res/sfx/forsure.wav.
"""
import os, struct, sys, wave

RATE = 13400                      # = SOUND_PCM_RATE_13400
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RAW = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "raw.wav")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "res", "sfx", "forsure.wav")

def read(path):
    with wave.open(path, "rb") as w:
        n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
        data = w.readframes(n)
    assert sw == 2, "PCM 16 bits attendu"
    v = struct.unpack("<%dh" % (len(data) // 2), data)
    if ch == 2:
        v = [(v[i] + v[i + 1]) // 2 for i in range(0, len(v), 2)]
    return list(v), sr

def resample(v, sr, dr):
    # Moyenne glissante (passe-bas simple) puis interpolation linéaire.
    if sr > dr:
        k = max(1, sr // dr)
        s = [sum(v[max(0, i - k):i + k + 1]) / (2 * k + 1) for i in range(len(v))]
    else:
        s = v
    n = int(len(s) * dr / sr)
    o = []
    for i in range(n):
        x = i * sr / dr
        j = int(x); f = x - j
        a = s[j]; b = s[min(j + 1, len(s) - 1)]
        o.append(a + (b - a) * f)
    return o

def trim(v, thr=0.03):
    t = max(abs(x) for x in v) * thr
    a = next(i for i, x in enumerate(v) if abs(x) > t)
    b = len(v) - next(i for i, x in enumerate(reversed(v)) if abs(x) > t)
    return v[max(0, a - 100):min(len(v), b + 100)]

def main():
    v, sr = read(RAW)
    v = resample(v, sr, RATE)
    v = trim(v)
    # pré-emphase légère : parole plus claire à 13 kHz / 8 bits
    v = [v[0]] + [v[i] + 0.4 * (v[i] - v[i - 1]) for i in range(1, len(v))]
    p = max(abs(x) for x in v)
    v = [x * 0.98 * 127 / p for x in v]
    n = len(v)
    for i in range(min(200, n)):      # fondu de sortie court
        v[n - 1 - i] *= i / 200
    n256 = (len(v) + 255) // 256 * 256  # longueur multiple de 256 exigée par le driver
    v += [0.0] * (n256 - len(v))
    pcm = bytes(max(0, min(255, int(round(x)) + 128)) for x in v)
    os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
    with wave.open(OUT, "wb") as w:
        w.setnchannels(1); w.setsampwidth(1); w.setframerate(RATE)
        w.writeframes(pcm)
    print("%s : %d octets, %.2f s" % (OUT, len(pcm), len(pcm) / RATE))

main()
