#!/bin/bash
# Corre dentro do sistema acabado de instalar, antes de criar o teu utilizador.
set -e
userdel -r ferraz 2>/dev/null || true
rm -f /etc/lightdm/lightdm.conf.d/50-ferrazos-live.conf /etc/polkit-1/rules.d/49-ferrazos-live.rules
DEBIAN_FRONTEND=noninteractive apt-get -y purge live-boot live-boot-initramfs-tools live-boot-doc live-tools calamares
rm -f /usr/share/ferrazos/instalar-ferrazos.desktop /etc/ssh/ssh_host_*
# Registos persistentes no sistema instalado (em live ficam só na RAM).
rm -f /etc/systemd/journald.conf.d/20-live.conf
# O GRUB não lê a raiz cifrada: o tema do menu tem de estar em /boot.
mkdir -p /boot/grub/themes && cp -r /usr/share/grub/themes/ferrazos /boot/grub/themes/
sed -i 's|^GRUB_THEME=.*|GRUB_THEME="/boot/grub/themes/ferrazos/theme.txt"|' /etc/default/grub.d/ferrazos.cfg
