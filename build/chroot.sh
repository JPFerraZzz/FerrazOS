#!/usr/bin/env bash
# Corre dentro do chroot do FerrazOS.
set -euo pipefail
D=/tmp/ferrazos
RUSTDESK_V=1.5.3
RUSTDESK_SHA=81096d2f65fd43352540c351bca15bb0712a2a6f9efa4c95e9fff25cb97b3b81

lista() { sed 's/#.*//' "$D/$1.list" | tr -s ' \n' ' '; }
instalar() { apt-get install -y -o Dpkg::Options::=--force-confold "$@"; }

cat > /etc/apt/sources.list.d/ubuntu.sources <<'EOF'
Types: deb
URIs: http://archive.ubuntu.com/ubuntu
Suites: resolute resolute-updates
Components: main restricted universe multiverse
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg

Types: deb
URIs: http://security.ubuntu.com/ubuntu
Suites: resolute-security
Components: main restricted universe multiverse
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
EOF
rm -f /etc/apt/sources.list

# Sem snap, sem telemetria.
cat > /etc/apt/preferences.d/ferrazos-bloqueios <<'EOF'
Package: snapd apport whoopsie popularity-contest ubuntu-report ubuntu-advantage-tools ubuntu-pro-client
Pin: release *
Pin-Priority: -1
EOF

echo 'wireshark-common wireshark-common/install-setuid boolean true' | debconf-set-selections
echo 'keyboard-configuration keyboard-configuration/layoutcode string pt' | debconf-set-selections
echo 'macchanger macchanger/automatically_run boolean false' | debconf-set-selections

apt-get update
dpkg --configure -a   # retoma uma construção interrompida
instalar ca-certificates curl gnupg eatmydata
export LD_PRELOAD=libeatmydata.so
apt-get -y full-upgrade

# ---------- Repositórios de terceiros (assinados, cada um com a sua chave) ----------
K=/usr/share/keyrings
curl -fsSL https://brave-browser-apt-release.s3.brave.com/brave-browser-archive-keyring.gpg -o $K/brave-browser-archive-keyring.gpg
curl -fsSL https://brave-browser-apt-release.s3.brave.com/brave-browser.sources -o /etc/apt/sources.list.d/brave-browser-release.sources
curl -fsSL https://pkgs.tailscale.com/stable/ubuntu/resolute.noarmor.gpg -o $K/tailscale-archive-keyring.gpg
curl -fsSL https://pkgs.tailscale.com/stable/ubuntu/resolute.tailscale-keyring.list -o /etc/apt/sources.list.d/tailscale.list
curl -fsSL https://gitlab.com/paulcarroty/vscodium-deb-rpm-repo/raw/master/pub.gpg | gpg --dearmor --yes -o $K/vscodium-archive-keyring.gpg
echo "deb [signed-by=$K/vscodium-archive-keyring.gpg] https://download.vscodium.com/debs vscodium main" > /etc/apt/sources.list.d/vscodium.list
apt-get update

# ---------- Pacotes ----------
instalar $(lista base)
instalar --no-install-recommends $(lista desktop)
# sem recomendados: rkhunter e chkrootkit arrastavam o postfix (porta 25 à escuta)
instalar --no-install-recommends rkhunter chkrootkit
for g in office dev rede media seguranca estudo cripto lab; do instalar $(lista $g); done
instalar brave-browser tailscale codium

# Claude Code (CLI da Anthropic). Se o npm falhar, o ISO segue sem ele.
if ! npm install -g @anthropic-ai/claude-code; then
  echo "AVISO: Claude Code não instalado (npm indisponível)."
fi

# Metasploit vem do repositório da Rapid7; se a chave for recusada, o ISO segue sem ele.
curl -fsSL https://apt.metasploit.com/metasploit-framework.gpg.key | gpg --dearmor --yes -o $K/metasploit.gpg
echo "deb [arch=amd64 signed-by=$K/metasploit.gpg] https://apt.metasploit.com/ lucid main" > /etc/apt/sources.list.d/metasploit.list
if apt-get update -o APT::Update::Error-Mode=any && instalar metasploit-framework; then
  :
else
  echo "AVISO: Metasploit não instalado (repositório recusado ou indisponível)."
  rm -f /etc/apt/sources.list.d/metasploit.list
  apt-get update
fi

# RustDesk: versão fixa com soma de verificação.
if [ "$(dpkg-query -W -f='${Version}' rustdesk 2>/dev/null || true)" != "$RUSTDESK_V" ]; then
  curl -fsSL -o /tmp/rustdesk.deb "https://github.com/rustdesk/rustdesk/releases/download/$RUSTDESK_V/rustdesk-$RUSTDESK_V-x86_64.deb"
  echo "$RUSTDESK_SHA  /tmp/rustdesk.deb" | sha256sum -c -
  instalar /tmp/rustdesk.deb
fi
# o pacote não instala a unidade dentro do chroot; o ciclo "systemctl disable" deixa-a desligada
install -m 644 /usr/share/rustdesk/files/systemd/rustdesk.service /etc/systemd/system/rustdesk.service

# ---------- Identidade ----------
dpkg-divert --list /usr/lib/os-release | grep -q . || \
  dpkg-divert --add --rename --divert /usr/lib/os-release.ubuntu /usr/lib/os-release
cat > /usr/lib/os-release <<'EOF'
PRETTY_NAME="FerrazOS 1.0 (Aero)"
NAME="FerrazOS"
VERSION_ID="1.0"
VERSION="1.0 (Aero)"
VERSION_CODENAME=resolute
UBUNTU_CODENAME=resolute
ID=ferrazos
ID_LIKE="ubuntu debian"
LOGO=ferrazos
EOF
ln -sf ../usr/lib/os-release /etc/os-release
echo 'FerrazOS 1.0 (Aero) \n \l' > /etc/issue
# Atalhos do Olimpo (Zeus/Hades) em todos os shells interativos
grep -q olimpo.sh /etc/bash.bashrc || printf '\n[ -r /usr/share/ferrazos/olimpo.sh ] && . /usr/share/ferrazos/olimpo.sh\n' >> /etc/bash.bashrc
echo ferrazos > /etc/hostname
printf '127.0.0.1\tlocalhost\n127.0.1.1\tferrazos\n::1\tlocalhost ip6-localhost ip6-loopback\n' > /etc/hosts

# ---------- Idioma, hora, teclado ----------
locale-gen pt_PT.UTF-8 en_US.UTF-8
update-locale LANG=pt_PT.UTF-8
ln -sf /usr/share/zoneinfo/Europe/Lisbon /etc/localtime
echo Europe/Lisbon > /etc/timezone
cat > /etc/default/keyboard <<'EOF'
XKBMODEL="pc105"
XKBLAYOUT="pt"
XKBVARIANT=""
XKBOPTIONS=""
BACKSPACE="guess"
EOF
# O teclado PT tem de estar certo logo ao escrever a frase-chave do cofre.
sed -i 's/^#\?KEYMAP=.*/KEYMAP=y/' /etc/initramfs-tools/initramfs.conf
grep -q '^KEYMAP=y' /etc/initramfs-tools/initramfs.conf || echo KEYMAP=y >> /etc/initramfs-tools/initramfs.conf

# ---------- Utilizador do modo live ----------
if ! id ferraz >/dev/null 2>&1; then
  useradd -m -s /bin/bash -c "Ferraz" ferraz
fi
for g in sudo adm cdrom dip plugdev lpadmin netdev wireshark libvirt; do
  getent group $g >/dev/null && usermod -aG $g ferraz
done
echo 'ferraz:ferraz' | chpasswd
passwd -l root >/dev/null

# ---------- Segurança ----------
chmod 750 /home/ferraz
sed -i 's/^#\?DIR_MODE=.*/DIR_MODE=0750/' /etc/adduser.conf
sed -i 's/^HOME_MODE.*/HOME_MODE 0750/' /etc/login.defs

# Firewall: tudo fechado à entrada; RustDesk só pela interface do Tailscale.
ufw default deny incoming
ufw default allow outgoing
ufw allow in on tailscale0 to any port 21118 proto tcp comment 'RustDesk via Tailscale'
sed -i 's/^ENABLED=.*/ENABLED=yes/' /etc/ufw/ufw.conf
systemctl enable earlyoom fstrim.timer ufw apparmor NetworkManager systemd-resolved tailscaled lightdm

for s in rustdesk tor tor@default docker.service containerd cups-browsed avahi-daemon avahi-daemon.socket ssh postgresql bluetooth-meshd; do
  systemctl disable "$s" >/dev/null 2>&1 || true
done
systemctl mask avahi-daemon.service avahi-daemon.socket >/dev/null 2>&1 || true
systemctl enable docker.socket >/dev/null 2>&1 || true
systemctl set-default graphical.target

# ---------- Aparência ----------
update-alternatives --install /usr/share/plymouth/themes/default.plymouth default.plymouth \
  /usr/share/plymouth/themes/ferrazos/ferrazos.plymouth 200
update-alternatives --set default.plymouth /usr/share/plymouth/themes/ferrazos/ferrazos.plymouth
chmod 755 /usr/local/bin/ferraz-* /usr/libexec/xscreensaver/* /usr/lib/ferrazos/*.sh /usr/lib/ferrazos/*.py

# Menu de aplicações ao estilo Kali (grupos, ferramentas, projetos) e protetor de ecrã.
# Tema GTK FerrazOS-Aero = cópia do Arc-Dark (traz o gtk.gresource) + as nossas regras por cima.
T=/usr/share/themes/FerrazOS-Aero
cp -f "$T/gtk-3.0/gtk.css" /tmp/ferraz-gtk.css; cp -f "$T/index.theme" /tmp/ferraz-index.theme
cp -a /usr/share/themes/Arc-Dark/. "$T/"
mv "$T/gtk-3.0/gtk.css" "$T/gtk-3.0/gtk-arc.css"
cp -f /tmp/ferraz-gtk.css "$T/gtk-3.0/gtk.css"; cp -f /tmp/ferraz-index.theme "$T/index.theme"
rm -f "$T/gtk-3.0/gtk-dark.css"
python3 /usr/lib/ferrazos/gerar-menu.py
dpkg-divert --list /etc/xdg/menus/xfce-applications.menu | grep -q . || \
  dpkg-divert --add --rename --divert /etc/xdg/menus/xfce-applications.menu.orig /etc/xdg/menus/xfce-applications.menu
install -m 644 /usr/share/ferrazos/menu/xfce-applications.menu /etc/xdg/menus/xfce-applications.menu
update-desktop-database /usr/share/applications || true
chmod 440 /etc/sudoers.d/ferrazos
visudo -cf /etc/sudoers.d/ferrazos
fc-cache -f
gtk-update-icon-cache -f /usr/share/icons/hicolor || true

# O utilizador ferraz foi criado a partir do /etc/skel: sincroniza mudanças.
cp -a /etc/skel/. /home/ferraz/
chown -R ferraz:ferraz /home/ferraz

# ---------- Arranque ----------
unset LD_PRELOAD
apt-get -y autoremove --purge
update-initramfs -u -k all || update-initramfs -c -k all
dpkg -l live-boot live-boot-initramfs-tools calamares brave-browser tailscale rustdesk | tail -7
apt-get clean
# Menos peso: cache do npm e documentação dos pacotes (as licenças ficam).
rm -rf /root/.npm
find /usr/share/doc -type f ! -name 'copyright*' -delete
rm -rf /var/lib/apt/lists/*
find /var/log -type f -exec truncate -s 0 {} +
rm -f /etc/ssh/ssh_host_* /root/.bash_history
