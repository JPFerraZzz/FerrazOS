#!/usr/bin/env bash
# Corre dentro do contentor construtor. Não executar no anfitrião.
set -euo pipefail
[ -f /.dockerenv ] || { echo "Isto só corre dentro do contentor (usa ./construir.sh)."; exit 1; }

VERSAO=1.0
SUITE=resolute
ESPELHO=http://archive.ubuntu.com/ubuntu
B=/mnt/b
R=$B/chroot
ISO=$B/iso

passo() { printf '\n\033[1;36m▸ %s\033[0m\n' "$*"; }

[ "${1:-}" = "--limpo" ] && rm -f /work/trabalho.img

passo "Preparar a imagem de trabalho (ext4)"
NOVA=0
if [ ! -f /work/trabalho.img ]; then truncate -s 40G /work/trabalho.img; NOVA=1; fi
for i in $(seq 0 31); do [ -b /dev/loop$i ] || mknod /dev/loop$i b 7 $i; done
[ $NOVA = 1 ] && mkfs.ext4 -q -F -m0 /work/trabalho.img
mkdir -p $B
mount -o loop,noatime /work/trabalho.img $B

desmontar() {
  for m in dev/pts dev proc sys run; do mountpoint -q $R/$m && umount -l $R/$m || true; done
}
fim() { desmontar; sync; umount $B 2>/dev/null || umount -l $B || true; }
trap fim EXIT

if [ ! -f $B/.debootstrap-ok ]; then
  passo "Debootstrap do Ubuntu $SUITE"
  rm -rf $R
  debootstrap --arch=amd64 --components=main,restricted,universe,multiverse $SUITE $R $ESPELHO
  touch $B/.debootstrap-ok
fi

passo "Copiar configuração do FerrazOS"
# Ficheiro a ficheiro, para não alterar permissões de /etc, /root, etc.
(cd /src/build/rootfs && find . -type f -print0) | while IFS= read -r -d '' f; do
  install -D -m 644 "/src/build/rootfs/$f" "$R/$f"
done
chmod 600 $R/etc/netplan/01-ferrazos.yaml $R/root/.config/rustdesk/RustDesk2.toml
mkdir -p $R/tmp/ferrazos
cp /src/build/chroot.sh /src/build/pacotes/*.list $R/tmp/ferrazos/
install -Dm755 /src/ferramentas/gravar-pen.sh $R/usr/local/sbin/ferraz-gravar-pen

passo "Gerar a marca (fundos, logótipo, tema do GRUB, abertura, fontes)"
python3 -I /src/marca/aero.py /src/marca $R

passo "Instalar pacotes no chroot"
mount -t proc proc $R/proc
mount -t sysfs sys $R/sys
mount --bind /dev $R/dev
mount -t devpts devpts $R/dev/pts
mount -t tmpfs tmpfs $R/run
printf '#!/bin/sh\nexit 101\n' > $R/usr/sbin/policy-rc.d
chmod 755 $R/usr/sbin/policy-rc.d
rm -f $R/etc/resolv.conf
cp /etc/resolv.conf $R/etc/resolv.conf
chroot $R /usr/bin/env -i HOME=/root PATH=/usr/sbin:/usr/bin:/sbin:/bin \
  DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 bash /tmp/ferrazos/chroot.sh
rm -f $R/usr/sbin/policy-rc.d $R/etc/resolv.conf
ln -s ../run/systemd/resolve/stub-resolv.conf $R/etc/resolv.conf
rm -rf $R/tmp/* $R/var/tmp/*
: > $R/etc/machine-id
rm -f $R/var/lib/dbus/machine-id
desmontar

passo "Montar a árvore do ISO"
rm -rf $ISO && mkdir -p $ISO/{live,boot/grub/i386-pc,.disk,EFI/boot}
cp "$(ls -1v $R/boot/vmlinuz-* | tail -1)" $ISO/live/vmlinuz
cp "$(ls -1v $R/boot/initrd.img-* | tail -1)" $ISO/live/initrd.img
chroot $R dpkg-query -W -f='${Package} ${Version}\n' > $ISO/live/pacotes.txt
echo "FerrazOS $VERSAO \"Aero\" - amd64 ($(date +%F))" > $ISO/.disk/info
mkdir -p $ISO/boot/grub/themes && cp -r $R/usr/share/grub/themes/ferrazos $ISO/boot/grub/themes/ferrazos
cp /usr/share/grub/unicode.pf2 $ISO/boot/grub/

passo "Comprimir o sistema (squashfs, demora)"
mksquashfs $R $ISO/live/filesystem.squashfs -noappend -comp zstd -Xcompression-level 19 -b 1M -no-progress

passo "Arranque UEFI (Secure Boot) e BIOS"
SHIM=/usr/lib/shim/shimx64.efi.signed.latest
[ -f $SHIM ] || SHIM=/usr/lib/shim/shimx64.efi.signed
cp $SHIM $ISO/EFI/boot/bootx64.efi
cp /usr/lib/grub/x86_64-efi-signed/gcdx64.efi.signed $ISO/EFI/boot/grubx64.efi
cp /usr/lib/shim/mmx64.efi $ISO/EFI/boot/mmx64.efi
cat > $B/stub.cfg <<'EOF'
search --set=root --file /.disk/info
set prefix=($root)/boot/grub
configfile $prefix/grub.cfg
EOF
rm -f $B/efi.img
mkfs.vfat -C $B/efi.img 12288 >/dev/null
mmd -i $B/efi.img ::/EFI ::/EFI/boot ::/EFI/ubuntu
mcopy -i $B/efi.img $ISO/EFI/boot/*.efi ::/EFI/boot/
mcopy -i $B/efi.img $B/stub.cfg ::/EFI/ubuntu/grub.cfg

cp /usr/lib/grub/i386-pc/*.mod /usr/lib/grub/i386-pc/*.lst $ISO/boot/grub/i386-pc/
grub-mkimage -O i386-pc-eltorito -p /boot/grub -o $ISO/boot/grub/bios.img \
  biosdisk iso9660 part_gpt part_msdos search configfile normal

for TIPO in live instalar; do
SAIDA=/work/saida/ferrazos-$VERSAO-$TIPO-amd64.iso
CFG=grub.cfg; [ $TIPO = instalar ] && CFG=grub-instalar.cfg
passo "Criar o ISO ($TIPO)"
cp /src/build/iso/$CFG $ISO/boot/grub/grub.cfg
(cd $ISO && find . -type f ! -name md5sum.txt ! -path './boot/grub/bios.img' -print0 | xargs -0 md5sum > md5sum.txt)
xorriso -as mkisofs -r -J -joliet-long -V FERRAZOS -iso-level 3 -o $B/ferrazos.iso \
  --grub2-mbr /usr/lib/grub/i386-pc/boot_hybrid.img -partition_offset 16 --mbr-force-bootable \
  -append_partition 2 28732ac11ff8d211ba4b00a0c93ec93b $B/efi.img -appended_part_as_gpt \
  -iso_mbr_part_type a2a0d0ebe5b9334487c068b6b72699c7 \
  -c boot.catalog -b boot/grub/bios.img -no-emul-boot -boot-load-size 4 -boot-info-table --grub2-boot-info \
  -eltorito-alt-boot -e '--interval:appended_partition_2:::' -no-emul-boot \
  $ISO

passo "Copiar para $SAIDA"
cp $B/ferrazos.iso "$SAIDA"
rm -f $B/ferrazos.iso
(cd /work/saida && sha256sum "$(basename "$SAIDA")" > "$(basename "$SAIDA").sha256")
done
cp $ISO/live/pacotes.txt /work/saida/pacotes.txt
chown "${DONO:-0:0}" /work/saida/* 2>/dev/null || true
ls -lh /work/saida
passo "Feito."
