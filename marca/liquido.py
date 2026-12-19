#!/usr/bin/env python3
"""Gera os fundos estáticos de "metal líquido" (marca/liquido/*.png) com o MESMO campo do protetor/intro.
Corre no PC anfitrião (precisa de playwright + chromium). O build do ISO só lê os PNG.
Uso: liquido.py <chromium>"""
import asyncio, base64, sys
from pathlib import Path
from playwright.async_api import async_playwright
raiz = Path(__file__).resolve().parent
pag = raiz.parent / "build/rootfs/usr/share/ferrazos/protetor/index.html"
FASES = {"a": 6.0, "b": 61.0, "c": 130.0, "d": 420.0}   # instantes diferentes do campo
async def main(chrome):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=chrome, args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width": 1920, "height": 1080})
        await pg.goto("file://" + str(pag) + "?papel"); await pg.wait_for_timeout(800)
        for nome, t in FASES.items():
            d = await pg.evaluate("t=>{ondas.length=0; tAbs=t; fundo(); return c.toDataURL('image/png')}", t)
            (raiz / "liquido" / f"{nome}.png").write_bytes(base64.b64decode(d.split(",")[1]))
        await b.close()
asyncio.run(main(sys.argv[1]))
