#!/usr/bin/env bash
# Grava o ISO do FerrazOS numa pen e, opcionalmente, cria o cofre cifrado (persistência).
#   sudo ./gravar-pen.sh ferrazos.iso /dev/sdX            só o live / instalador
#   sudo ./gravar-pen.sh ferrazos.iso /dev/sdX --cofre    live com cofre cifrado
# Ao regravar um ISO novo, um cofre já existente é mantido.
set -euo pipefail

INICIO=25165824   # setor onde começa o cofre (12 GiB); o ISO tem de acabar antes
erro() { echo "ERRO: $*" >&2; exit 1; }

[ $# -ge 2 ] || erro "uso: sudo $0 ferrazos.iso /dev/sdX [--cofre]"
ISO=$1; DISCO=$2; COFRE=${3:-}
[ "$(id -u)" = 0 ] || erro "corre com sudo."
[ -f "$ISO" ] || erro "ISO não encontrado: $ISO"
[ -b "$DISCO" ] || erro "$DISCO não é um disco."
for c in sgdisk cryptsetup lsblk blockdev partx wipefs; do command -v $c >/dev/null || erro "falta o programa $c"; done

TIPO=$(lsblk -dno TYPE "$DISCO")
if [ "${FERRAZ_TESTE:-}" != 1 ]; then
  [ "$TIPO" = disk ] || erro "indica o disco inteiro (ex.: /dev/sdb), não uma partição."
  [ "$(lsblk -dno TRAN "$DISCO" | tr -d ' ')" = usb ] || erro "$DISCO não é um disco USB."
  [ "$(lsblk -dno RM "$DISCO" | tr -d ' ')" = 1 ] || erro "$DISCO não é removível (disco externo?). Recusado."
fi
RAIZ=$(lsblk -no PKNAME "$(findmnt -no SOURCE / 2>/dev/null)" 2>/dev/null || true)
[ -z "$RAIZ" ] || [ "/dev/$RAIZ" != "$DISCO" ] || erro "esse é o disco do sistema."

TAM_ISO=$(stat -c %s "$ISO")
[ "$TAM_ISO" -lt $((INICIO * 512)) ] || erro "ISO demasiado grande para o esquema de partições."
SETORES=$(blockdev --getsz "$DISCO")
[ "$SETORES" -gt $((INICIO + 4194304)) ] || erro "a pen é pequena demais (mínimo 16 GB)."

# O ISO já usa as partições 1-3 (a 3 é um "Gap" do xorriso): o cofre é a 4.
case "$DISCO" in *[0-9]) P3=${DISCO}p4 ;; *) P3=${DISCO}4 ;; esac

# Há um cofre LUKS nosso no sítio certo?
EXISTE=0
if [ "$(dd if="$DISCO" bs=512 skip=$INICIO count=1 status=none | head -c 4 | tr -d "\0")" = LUKS ]; then EXISTE=1; fi

lsblk -o NAME,SIZE,MODEL,LABEL,MOUNTPOINTS "$DISCO"
echo
if [ $EXISTE = 1 ]; then
  echo "Cofre existente encontrado: o ISO é regravado e o cofre é MANTIDO."
else
  echo "TUDO o que está em $DISCO vai ser APAGADO."
fi
if [ "${FERRAZ_TESTE:-}" != 1 ]; then
  read -rp "Escreve $DISCO para confirmar: " R
  [ "$R" = "$DISCO" ] || erro "cancelado."
fi

for p in $(lsblk -lnpo NAME "$DISCO" | tail -n +2); do umount "$p" 2>/dev/null || true; done
if lsblk -lnpo MOUNTPOINTS "$DISCO" | grep -q .; then erro "a pen ainda está montada."; fi

echo "A gravar o ISO..."
dd if="$ISO" of="$DISCO" bs=4M conv=fsync status=progress
sync
echo "A verificar a gravação..."
blockdev --flushbufs "$DISCO"
A=$(sha256sum < "$ISO")
B=$(head -c "$TAM_ISO" "$DISCO" | sha256sum)
[ "$A" = "$B" ] || erro "a pen não ficou igual ao ISO (pen com defeito?)."

if [ $EXISTE = 1 ] || [ "$COFRE" = --cofre ]; then
  sgdisk -e "$DISCO" >/dev/null
  sgdisk -n 4:$INICIO:0 -t 4:8309 -c 4:cofre "$DISCO" >/dev/null
  partx -u "$DISCO" 2>/dev/null || partprobe "$DISCO"
  command -v udevadm >/dev/null && udevadm settle || true
  sleep 2
  [ -b "$P3" ] || erro "a partição $P3 não apareceu; tira e volta a pôr a pen."
fi

if [ $EXISTE = 0 ] && [ "$COFRE" = --cofre ]; then
  umount "$P3" 2>/dev/null || true
  wipefs -aq "$P3"
  echo
  echo "Escolhe a frase-chave do cofre (longa, 4 ou mais palavras). Se a perderes, não há recuperação."
  cryptsetup luksFormat --type luks2 --pbkdf argon2id ${FERRAZ_CHAVE:+--batch-mode --key-file "$FERRAZ_CHAVE"} "$P3"
  cryptsetup open ${FERRAZ_CHAVE:+--key-file "$FERRAZ_CHAVE"} "$P3" ferraz-cofre
  M=$(mktemp -d)
  trap 'umount "$M" 2>/dev/null || true; cryptsetup close ferraz-cofre 2>/dev/null || true' EXIT
  mkfs.ext4 -q -L persistence /dev/mapper/ferraz-cofre
  mount /dev/mapper/ferraz-cofre "$M"
  echo "/ union" > "$M/persistence.conf"
  umount "$M"; rmdir "$M"
  cryptsetup close ferraz-cofre
  trap - EXIT
fi
sync
echo "Pronto. Arranca o PC pela pen (nos ThinkPad: F12)."
