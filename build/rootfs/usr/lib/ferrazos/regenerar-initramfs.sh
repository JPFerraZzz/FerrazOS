#!/bin/bash
# Corre dentro do chroot da instalação, DEPOIS do módulo "initramfs" do Calamares e antes do GRUB.
# Motivo: em 2026-12-15 o módulo do Calamares acabava em <1 s sem gerar nada, e o sistema ficava com
# os initramfs do ISO (sem entrada LUKS) e caía na shell do initramfs. Aqui regenero de forma explícita,
# verifico o resultado e falho em voz alta se o crypttab não entrou. O registo fica no sistema instalado.
LOG=/var/log/ferrazos-initramfs.log
mkdir -p /var/log
exec > >(tee -a "$LOG") 2>&1
echo "=== $(date -u +%FT%TZ) regenerar-initramfs ==="

# Há LUKS neste sistema?
LUKS_DEVS=$(blkid -t TYPE=crypto_LUKS -o device 2>/dev/null)
echo "dispositivos LUKS: ${LUKS_DEVS:-nenhum}"
echo "--- /etc/crypttab"; cat /etc/crypttab 2>/dev/null

# O hook cryptroot resolve UUID=... por /dev/disk/by-uuid; garante que existe.
for d in $LUKS_DEVS; do
  u=$(blkid -s UUID -o value "$d")
  if [ -n "$u" ] && [ ! -e "/dev/disk/by-uuid/$u" ]; then
    echo "a criar /dev/disk/by-uuid/$u -> $d"
    mkdir -p /dev/disk/by-uuid && ln -sf "$d" "/dev/disk/by-uuid/$u"
  fi
done

echo "--- update-initramfs -u -k all"
if ! update-initramfs -u -k all; then
  echo "ERRO: update-initramfs falhou"; exit 1
fi

# Verificação: com LUKS, cada initramfs tem de ter o crypttab preenchido.
[ -z "$LUKS_DEVS" ] && { echo "sem LUKS: nada a verificar"; exit 0; }
FALHOU=0
for img in /boot/initrd.img-*; do
  [ -f "$img" ] || continue
  T=$(mktemp -d)
  if unmkinitramfs "$img" "$T" >/dev/null 2>&1 && [ -s "$(find "$T" -path '*cryptroot/crypttab' -type f | head -n1)" ]; then
    echo "OK: $img tem entrada em cryptroot/crypttab"
  else
    echo "ERRO: $img NÃO tem entrada em cryptroot/crypttab (o sistema não arrancaria)"; FALHOU=1
  fi
  rm -rf "$T"
done
exit $FALHOU
