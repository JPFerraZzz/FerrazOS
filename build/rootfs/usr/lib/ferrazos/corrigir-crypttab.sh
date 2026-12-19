#!/bin/bash
# Corre dentro do chroot da instalação, antes de gerar o initramfs.
# O hook cryptroot não percebe que a raiz é LUKS dentro de um chroot e deixava o crypttab do initramfs
# vazio (o sistema caía na shell do initramfs). A opção "initramfs" obriga a incluir a entrada.
F=/etc/crypttab
touch "$F"
if ! grep -q '^luks-' "$F"; then
  # sem linha do Calamares: criar a partir da partição LUKS
  for d in $(blkid -t TYPE=crypto_LUKS -o device 2>/dev/null); do
    u=$(blkid -s UUID -o value "$d")
    [ -n "$u" ] && echo "luks-$u UUID=$u none luks,initramfs" >> "$F"
  done
else
  # junta "initramfs" às opções (4.º campo); se não houver opções, põe luks,initramfs
  sed -i -E '/^luks-/ { /initramfs/! { /[[:space:]]luks[^[:space:]]*[[:space:]]*$/ { s/[[:space:]]*$/,initramfs/; b }; s/[[:space:]]*$/ luks,initramfs/ } }' "$F"
fi
echo "crypttab final:"; cat "$F"
