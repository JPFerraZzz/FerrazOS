#!/usr/bin/env python3
"""Gera os sons do FerrazOS (sintetizados, sem amostras externas): sinos suaves em escala maior."""
import math
import os
import struct
import sys
import wave

SR = 44100
saida = sys.argv[1]
os.makedirs(saida, exist_ok=True)


def sino(f, dur, vol=1.0, brilho=1.0):
    """Nota de sino: fundamental + parciais inarmónicos que decaem mais depressa."""
    n = int(SR * dur)
    parciais = [(1, 1.0, 1.0), (2.01, .45 * brilho, 1.6), (3.97, .22 * brilho, 2.6), (5.4, .10 * brilho, 3.8)]
    out = []
    for i in range(n):
        t = i / SR
        ataque = min(1.0, t / .004)
        s = sum(a * math.exp(-t * (3.2 * d)) * math.sin(2 * math.pi * f * m * t) for m, a, d in parciais)
        out.append(s * ataque * vol)
    return out


def mistura(*notas):
    n = max(o + len(s) for o, s in notas)
    r = [0.0] * n
    for o, s in notas:
        for i, v in enumerate(s):
            r[o + i] += v
    return r


def eco(x, atraso=.23, ganho=.32, vezes=3):
    r = list(x) + [0.0] * int(SR * atraso * vezes)
    for k in range(1, vezes + 1):
        d = int(SR * atraso * k)
        for i, v in enumerate(x):
            r[i + d] += v * ganho ** k
    return r


def grava(nome, x, vol=.55):
    pico = max(1e-9, max(abs(v) for v in x))
    fade = int(SR * .05)
    for i in range(fade):
        x[-1 - i] *= i / fade
    with wave.open(os.path.join(saida, nome + ".wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b"".join(struct.pack("<hh", int(v / pico * vol * 32767), int(v / pico * vol * 32767)) for v in x))


nota = lambda m: 440 * 2 ** ((m - 69) / 12)
at = lambda s: int(SR * s)
# arranque: dó-mi-sol-dó agudo, a subir, com eco
grava("service-login", eco(mistura((0, sino(nota(72), 1.6)), (at(.16), sino(nota(76), 1.6)), (at(.32), sino(nota(79), 1.8)), (at(.52), sino(nota(84), 2.4, 1.1, 1.3))), .28, .35, 3))
# bloquear: duas notas a descer
grava("screen-lock", eco(mistura((0, sino(nota(79), 1.0)), (at(.14), sino(nota(72), 1.4))), .2, .3, 2), .45)
# desbloquear: duas notas a subir
grava("screen-unlock", eco(mistura((0, sino(nota(72), 1.0)), (at(.12), sino(nota(79), 1.4))), .2, .3, 2), .45)
# notificação: ding curto
grava("message-new-instant", mistura((0, sino(nota(88), .7, 1.0, .8)), (at(.09), sino(nota(91), .9, .8, .8))), .45)
grava("message", sino(nota(84), .6, 1, .8), .4)
grava("complete", mistura((0, sino(nota(76), .8)), (at(.1), sino(nota(83), 1.1))), .45)
grava("dialog-information", sino(nota(81), .7), .4)
grava("dialog-warning", mistura((0, sino(nota(70), .5)), (at(.17), sino(nota(70), .8))), .5)
grava("dialog-error", mistura((0, sino(nota(67), .5)), (at(.15), sino(nota(63), 1.0))), .55)
grava("bell", sino(nota(86), .8, 1, .7), .4)
grava("power-plug", mistura((0, sino(nota(72), .5)), (at(.08), sino(nota(79), .8))), .4)
grava("power-unplug", mistura((0, sino(nota(79), .5)), (at(.08), sino(nota(72), .8))), .4)
grava("device-added", mistura((0, sino(nota(76), .5)), (at(.08), sino(nota(83), .8))), .4)
grava("device-removed", mistura((0, sino(nota(83), .5)), (at(.08), sino(nota(76), .8))), .4)
grava("desktop-login", sino(nota(84), 1.2), .4)
with open(os.path.join(saida, "..", "index.theme"), "w") as f:
    f.write("[Sound Theme]\nName=FerrazOS\nComment=Sons do FerrazOS\nInherits=freedesktop\nDirectories=stereo\n\n[stereo]\nOutputProfile=stereo\n")
print("sons gerados")
