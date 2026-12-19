#!/usr/bin/env python3
"""Máquina virtual de teste (corre dentro do contentor construtor).
  vm.py arrancar <disco.img|iso> [disco-destino.img]   fica a correr em primeiro plano
  vm.py foto <ficheiro.png> | tecla <qcode...> | escrever <texto> | clicar <x> <y> | desligar
"""
import json
import os
import shutil
import socket
import sys
import time

SOCK = "/tmp/qmp.sock"
LARGURA, ALTURA = 1280, 800


def arrancar(disco, destino=None):
    shutil.copy("/usr/share/OVMF/OVMF_VARS_4M.ms.fd", "/tmp/vars.fd")
    a = ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-smp", "4", "-m", "4096",
         "-machine", "q35,smm=on", "-global", "driver=cfi.pflash01,property=secure,value=on",
         "-drive", "if=pflash,format=raw,unit=0,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.secboot.fd",
         "-drive", "if=pflash,format=raw,unit=1,file=/tmp/vars.fd",
         "-device", "qemu-xhci", "-device", "usb-tablet",
         "-drive", f"if=none,id=pen,format=raw,file={disco}" + (",readonly=on" if disco.endswith(".iso") else ""),
         "-device", "usb-storage,drive=pen,bootindex=1",
         "-device", f"virtio-vga,xres={LARGURA},yres={ALTURA}",
         "-nic", "user", "-display", "none", "-qmp", f"unix:{SOCK},server,nowait"]
    if destino:
        a += ["-drive", f"if=none,id=hd,format=raw,cache=unsafe,file={destino}", "-device", "virtio-blk-pci,drive=hd,bootindex=2"]
    os.execvp(a[0], a)


def qmp(*comandos):
    s = socket.socket(socket.AF_UNIX)
    s.connect(SOCK)
    f = s.makefile("rw")
    f.readline()
    for c in ({"execute": "qmp_capabilities"}, *comandos):
        f.write(json.dumps(c) + "\n")
        f.flush()
        while True:
            r = json.loads(f.readline())
            if "return" in r:
                break
            if "error" in r:
                sys.exit(r["error"]["desc"])
        time.sleep(0.04)


def tecla(*nomes):
    qmp({"execute": "send-key", "arguments": {"keys": [{"type": "qcode", "data": n} for n in nomes]}})


def escrever(texto):
    # Só minúsculas, algarismos e poucos símbolos, que coincidem no teclado PT e US.
    mapa = {" ": ["spc"], "\n": ["ret"], ".": ["dot"], ",": ["comma"], "-": ["slash"]}
    for ch in texto:
        if ch.isupper():
            tecla("shift", ch.lower())
        else:
            tecla(*mapa.get(ch, [ch]))
        time.sleep(0.06)


def clicar(x, y):
    pos = [{"type": "abs", "data": {"axis": e, "value": int(v * 32767 / m)}}
           for e, v, m in (("x", x, LARGURA), ("y", y, ALTURA))]
    botao = lambda d: {"execute": "input-send-event",
                       "arguments": {"events": [{"type": "btn", "data": {"button": "left", "down": d}}]}}
    qmp({"execute": "input-send-event", "arguments": {"events": pos}}, botao(True), botao(False))


cmd, args = sys.argv[1], sys.argv[2:]
if cmd == "arrancar":
    arrancar(*args)
elif cmd == "foto":
    qmp({"execute": "screendump", "arguments": {"filename": args[0], "format": "png"}})
elif cmd == "tecla":
    tecla(*args)
elif cmd == "escrever":
    escrever(args[0])
elif cmd == "clicar":
    clicar(int(args[0]), int(args[1]))
elif cmd == "desligar":
    qmp({"execute": "quit"})
