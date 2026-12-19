#!/usr/bin/env python3
"""Gera o menu de aplicações do FerrazOS (grupos ao estilo Kali) a partir do catálogo e dos projetos.

Corre dentro do chroot, depois de os pacotes estarem instalados: só entra no menu o que existe.
Escreve: lançadores em /usr/share/applications, grupos em /usr/share/desktop-directories e o
menu em /usr/share/ferrazos/menu/xfce-applications.menu (o chroot.sh instala-o no lugar do original).
Teste:  FERRAZ_RAIZ=/tmp/x FERRAZ_TUDO=1 gerar-menu.py   (TUDO ignora o que está instalado)
"""
import json
import os
import re
import shutil
import unicodedata
from pathlib import Path
from xml.sax.saxutils import escape

RAIZ = Path(os.environ.get("FERRAZ_RAIZ", "/"))
TUDO = bool(os.environ.get("FERRAZ_TUDO"))
SHARE = RAIZ / "usr/share/ferrazos"
APPS = RAIZ / "usr/share/applications"
DIRS = RAIZ / "usr/share/desktop-directories"
SAIDA = SHARE / "menu/xfce-applications.menu"

ORDEM = ["Web", "Desenvolvimento", "Hacking", "Projetos", "Laboratório", "Criptografia e cofre", "Estudo",
         "Relatórios e escritório", "Multimédia"]
ICONES = {
    "Web": "applications-internet", "Desenvolvimento": "applications-development", "Hacking": "security-high",
    "Projetos": "folder-documents", "Laboratório": "applications-science", "Criptografia e cofre": "dialog-password",
    "Estudo": "accessories-dictionary", "Relatórios e escritório": "applications-office", "Multimédia": "applications-multimedia",
    "Definições": "preferences-system", "Acessórios": "applications-accessories", "Sistema": "applications-system",
    "Outras aplicações": "applications-other",
    # subgrupos
    "Editores e IA": "accessories-text-editor", "Linguagens e compiladores": "text-x-script", "Contentores e versões": "folder-development",
    "Recolha de informação": "system-search", "Aplicações web": "applications-internet", "Exploits e engenharia inversa": "utilities-terminal",
    "Wi-Fi": "network-wireless", "Hardware e rádio": "cpu", "Palavras-passe": "dialog-password", "Redes e sniffing": "network-workgroup",
    "Pós-exploração e túneis": "network-vpn", "Forense e auditoria": "edit-find", "Websites": "text-html",
    "Físicos e portáteis": "drive-removable-media-usb", "Apps": "phone",
}
TIPOS = {  # tipo -> (subgrupo no menu, rótulo)
    "website": ("Websites", "Website"),
    "app-web": ("Aplicações web", "Aplicação web"),
    "fisico": ("Físicos e portáteis", "Projeto físico / portátil"),
    "app": ("Apps", "App"),
}


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def seguro(s):
    """Texto que pode ir dentro de aspas num Exec= sem escapes."""
    return re.sub(r"[\"'`$\\]", "", s)


def indice_desktop():
    """nome do ficheiro e primeiro comando do Exec -> ficheiro .desktop"""
    idx = {}
    for f in sorted(APPS.glob("*.desktop")):
        idx.setdefault(f.stem, f.name)
        for linha in f.read_text(errors="ignore").splitlines():
            if linha.startswith("Exec="):
                cmd = linha[5:].split()
                while cmd and (cmd[0] in ("env", "sh", "bash", "-c") or "=" in cmd[0]):
                    cmd = cmd[1:]
                if cmd:
                    idx.setdefault(os.path.basename(cmd[0]), f.name)
                break
    return idx


def existe(cmd):
    return TUDO or shutil.which(cmd.split()[0]) is not None


def lancador(grupo, nome, descricao, exec_, icone, terminal=False, chave=None):
    cat = "X-Ferraz-" + slug("-".join(grupo))
    ficheiro = f"ferraz-{slug('-'.join(grupo))}-{slug(chave or nome)}.desktop"
    (APPS / ficheiro).write_text(
        "[Desktop Entry]\nType=Application\nVersion=1.0\n"
        f"Name={nome}\nComment={descricao}\nExec={exec_}\nIcon={icone}\nTerminal={'true' if terminal else 'false'}\n"
        f"Categories={cat};\n", encoding="utf-8")
    return ficheiro


def main():
    APPS.mkdir(parents=True, exist_ok=True)
    DIRS.mkdir(parents=True, exist_ok=True)
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    for velho in APPS.glob("ferraz-*-*.desktop"):  # recomeça limpo
        velho.unlink()
    idx = indice_desktop()
    grupos = {}  # caminho (tuple) -> {"cat": bool, "ficheiros": [...]}

    def grupo(caminho):
        for i in range(1, len(caminho) + 1):
            grupos.setdefault(tuple(caminho[:i]), {"cat": False, "ficheiros": []})
        return grupos[tuple(caminho)]

    # ---- catálogo
    for linha in (SHARE / "menu/catalogo.txt").read_text(encoding="utf-8").splitlines():
        if not linha.strip() or linha.lstrip().startswith("#"):
            continue
        g, tipo, alvo, nome, desc = [x.strip() for x in linha.split("|")]
        caminho = g.split("/")
        gr = grupo(caminho)
        if tipo == "g":
            f = idx.get(alvo + ".desktop") or idx.get(alvo)
            if f:
                gr["ficheiros"].append(f)
        elif tipo in ("c", "x") and existe(alvo):
            if tipo == "c":
                banner = f"{seguro(nome)}: {seguro(desc)}. Escreve {seguro(alvo)} -h ou man {seguro(alvo)}."
                exec_ = f"bash -c \"echo '{banner}'; echo; exec bash\""
            else:
                exec_ = f"bash -c \"{seguro(alvo)}; echo; read -p 'Enter para fechar' x\""
            lancador(caminho, nome, desc, exec_, "utilities-terminal", terminal=True, chave=alvo)
            gr["cat"] = True
        elif tipo == "w":
            lancador(caminho, nome, desc, f"brave-browser {alvo}", "applications-internet", chave=nome)
            gr["cat"] = True

    # ---- projetos (com o tipo bem à vista)
    projetos = json.loads((SHARE / "projetos.json").read_text(encoding="utf-8"))
    hub = grupo(["Projetos"])
    lancador(["Projetos"], "Hub de Projetos", "Todos os projetos, com o tipo de cada um", "ferraz-projetos", "ferrazos", chave="hub")
    hub["cat"] = True
    for p in projetos:
        sub, rotulo = TIPOS.get(p["tipo"], ("Apps", "Projeto"))
        caminho = ["Projetos", sub]
        gr = grupo(caminho)
        alvo = p.get("url") or p.get("repo")
        exec_ = f"brave-browser {alvo}" if alvo else "ferraz-projetos"
        lancador(caminho, f"{p['nome']}  ·  {rotulo.lower()}", f"{rotulo}. {p['descricao']}", exec_, ICONES.get(sub, "folder"), chave=p["nome"])
        gr["cat"] = True

    # ---- diretórios (os grupos que se veem no menu)
    def escrever_dir(caminho):
        nome = caminho[-1]
        (DIRS / f"ferraz-{slug('-'.join(caminho))}.directory").write_text(
            f"[Desktop Entry]\nType=Directory\nName={nome}\nIcon={ICONES.get(nome, 'folder')}\n", encoding="utf-8")

    for extra in ("Definições", "Acessórios", "Sistema", "Outras aplicações"):
        escrever_dir([extra])

    def xml_grupo(caminho, nivel):
        gr = grupos[caminho]
        escrever_dir(list(caminho))
        filhos = sorted((c for c in grupos if len(c) == len(caminho) + 1 and c[:len(caminho)] == caminho), key=lambda c: c[-1])
        # Dentro de "Hacking" e "Desenvolvimento" a ordem do catálogo é a que interessa.
        filhos.sort(key=lambda c: list(grupos).index(c))
        ind = "  " * nivel
        s = [f"{ind}<Menu>", f"{ind}  <Name>{escape(caminho[-1])}</Name>",
             f"{ind}  <Directory>ferraz-{slug('-'.join(caminho))}.directory</Directory>"]
        s += [xml_grupo(c, nivel + 1) for c in filhos]
        itens = []
        if gr["cat"]:
            itens.append(f"<Category>X-Ferraz-{slug('-'.join(caminho))}</Category>")
        itens += [f"<Filename>{escape(f)}</Filename>" for f in gr["ficheiros"]]
        if itens:
            s.append(f"{ind}  <Include>{''.join(itens)}</Include>")
        s.append(f"{ind}</Menu>")
        return "\n".join(s)

    topo = [(g,) for g in ORDEM if (g,) in grupos]
    corpo = "\n".join(xml_grupo(t, 1) for t in topo)
    extras = ""
    for nome, cats in (("Acessórios", ["Utility"]), ("Outras aplicações", ["Graphics", "Network", "Education", "Game"]),
                       ("Definições", ["Settings"]), ("Sistema", ["System"])):
        inc = "".join(f"<Category>{c}</Category>" for c in cats)
        extras += (f"  <Menu>\n    <Name>{nome}</Name>\n    <Directory>ferraz-{slug(nome)}.directory</Directory>\n"
                   f"    <Include>{inc}</Include>\n  </Menu>\n")
    layout = "".join(f"    <Menuname>{escape(t[-1])}</Menuname>\n" for t in topo)
    layout += "".join(f"    <Menuname>{n}</Menuname>\n" for n in ("Acessórios", "Outras aplicações", "Definições", "Sistema"))
    SAIDA.write_text(
        '<!DOCTYPE Menu PUBLIC "-//freedesktop//DTD Menu 1.0//EN"\n'
        ' "http://www.freedesktop.org/standards/menu-spec/menu-1.0.dtd">\n'
        "<Menu>\n  <Name>Xfce</Name>\n  <DefaultAppDirs/>\n  <DefaultDirectoryDirs/>\n  <DefaultMergeDirs/>\n"
        f"{corpo}\n{extras}  <Layout>\n{layout}  </Layout>\n</Menu>\n", encoding="utf-8")
    n = sum(1 for _ in APPS.glob("ferraz-*-*.desktop"))
    print(f"menu gerado: {len(topo)} grupos, {n} lançadores")


main()
