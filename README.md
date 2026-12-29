# FerrazOS

Sistema Linux que montei para mim, baseado em Ubuntu 26.04 LTS com XFCE.

**[Site](https://jpferrazzz.github.io/FerrazOS/)** · **[Instalar](#instalar)**

![Ambiente de trabalho do FerrazOS](docs/img/partilha.jpg)

## Instalar

| Como queres usar | Imagem | O que acontece ao disco | Guia |
|---|---|---|---|
| **Live boot**, sem deixar rasto | `ferrazos-1.0-live-amd64.iso` | Não é tocado. Ao desligar, nada fica guardado | [Pen live](#pen-live) |
| **Pen com cofre** cifrado | `ferrazos-1.0-live-amd64.iso` | Não é tocado. Os ficheiros ficam na pen | [Pen com cofre](#pen-com-cofre) |
| **Pen com Ventoy** para instalar | `ferrazos-1.0-instalar-amd64.iso` | Só muda quando mandas instalar | [Ventoy](#pen-com-ventoy) |
| **Instalar no PC** | `ferrazos-1.0-instalar-amd64.iso` | **É apagado** e fica cifrado | [Instalar no PC](#instalar-no-pc) |

As imagens passam o limite de 2 GB por ficheiro do GitHub, por isso constróis as tuas a partir do código.

### Requisitos

| | |
|---|---|
| Computador | 64 bits (x86-64) com UEFI |
| Testado com | 4 GB de RAM e disco de 30 GB |
| Espaço depois de instalado | cerca de 8 GB |
| Pen | Com `gravar-pen.sh`: 16 GB ou mais (32 GB recomendados com cofre). Com Ventoy (ainda não testado): 8 GB ou mais |
| Para construir | Linux, Docker, cerca de 60 GB livres e internet |

### Construir as imagens

A primeira construção demora mais de uma hora.

    git clone https://github.com/JPFerraZzz/FerrazOS.git
    cd FerrazOS
    FERRAZOS_WORK="$HOME/ferrazos-build" ./construir.sh

Ficam em `~/ferrazos-build/saida/`.

### Pen live

Vê o nome da pen com `lsblk`. **A pen é apagada.**

    sudo ./ferramentas/gravar-pen.sh ~/ferrazos-build/saida/ferrazos-1.0-live-amd64.iso /dev/sdX

No menu de arranque escolhe **Live sem rasto**.

### Pen com cofre

**A pen é apagada** da primeira vez. Regravar uma imagem nova na mesma pen mantém o cofre.

    sudo ./ferramentas/gravar-pen.sh ~/ferrazos-build/saida/ferrazos-1.0-live-amd64.iso /dev/sdX --cofre

### Pen com Ventoy

1. Instala o [Ventoy](https://www.ventoy.net) numa pen. **A pen é apagada.**
2. Copia `ferrazos-1.0-instalar-amd64.iso` para dentro dela.

Este caminho ainda não foi testado.

### Instalar no PC

1. Arranca pela pen (nos ThinkPad, F12).
2. O instalador abre sozinho. Escolhe **Apagar disco** e define a frase-chave.
3. Cria o teu utilizador, instala e reinicia.

**O disco escolhido é apagado.** Sem a frase-chave não há forma de recuperar os dados.

Utilizador da pen live: `ferraz`, palavra-passe `ferraz`. Muda-a no primeiro arranque.

## Porque o criei

Queria um sistema com as ferramentas que uso, com a minha marca, que pudesse levar numa pen
para qualquer computador e também instalar no meu portátil. Faz parte do meu currículo.

Desenvolvi-o com a ajuda de inteligência artificial (o Claude, da Anthropic). O sistema não tem
inteligência artificial integrada; traz o Claude Code como ferramenta de programação.

## Segurança

- Firewall `ufw` fechada à entrada, exceto RustDesk pela interface do Tailscale.
- RustDesk desligado por omissão. Sem servidor SSH, sem snap, sem telemetria.
- Atualizações de segurança automáticas e AppArmor.
- Na pen live o kernel não se atualiza com `apt`: reconstrói a imagem e regrava.
- As ferramentas de segurança só se usam em sistemas teus ou com autorização escrita.

## Onde mexer

- Pacotes: `build/pacotes/*.list`
- Configuração do sistema: `build/rootfs/`
- Marca (logótipo, fundos, arranque): `marca/`
- Menus de arranque: `build/iso/`
- Testes em máquina virtual: `ferramentas/vm.py`
- Site: `docs/`

Testado em máquina virtual com Secure Boot; ainda não em hardware real.
