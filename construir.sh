#!/usr/bin/env bash
# Constrói o ISO do FerrazOS. Corre no PC anfitrião (sem sudo; precisa do Docker).
#   ./construir.sh            constrói (reaproveita o que já estiver feito)
#   ./construir.sh --limpo    recomeça do zero
set -euo pipefail

PROJ="$(cd "$(dirname "$0")" && pwd)"
TRABALHO="${FERRAZOS_WORK:-/media/jpferraz/GLOB/ferrazos-build}"

command -v docker >/dev/null || { echo "Falta o Docker."; exit 1; }
[ -d "$(dirname "$TRABALHO")" ] || { echo "Liga o disco: $(dirname "$TRABALHO") não existe."; exit 1; }
mkdir -p "$TRABALHO/saida"

docker build -t ferrazos-builder "$PROJ/build"

# --privileged: preciso para montar a imagem de trabalho e fazer chroot.
docker run --rm --privileged --name ferrazos-build \
  -e DONO="$(id -u):$(id -g)" \
  -v "$PROJ:/src:ro" \
  -v "$TRABALHO:/work" \
  ferrazos-builder /src/build/dentro.sh "$@"
