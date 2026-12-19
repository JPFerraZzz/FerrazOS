FROM ubuntu:26.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    debootstrap ubuntu-keyring ca-certificates curl gnupg \
    squashfs-tools xorriso mtools dosfstools e2fsprogs gdisk cryptsetup-bin fdisk \
    grub-common grub2-common grub-pc-bin grub-efi-amd64-bin grub-efi-amd64-signed shim-signed \
    librsvg2-bin fontconfig python3 python3-fonttools python3-brotli \
    qemu-system-x86 qemu-utils ovmf imagemagick
