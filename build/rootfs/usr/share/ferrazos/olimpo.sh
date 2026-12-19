# FerrazOS: atalhos do Olimpo e do Submundo.
# Carregado por /etc/bash.bashrc em shells interativos.
case $- in *i*) ;; *) return 0 2>/dev/null || exit 0 ;; esac

_o_cor() { printf '\033[%sm%s\033[0m\n' "$1" "$2"; }

# Zeus: o raio que atualiza tudo (apt update + upgrade).
zeus() {
  _o_cor '1;33' '⚡ Zeus empunha o raio... a atualizar o Olimpo.'
  sudo apt update && sudo apt upgrade -y "$@" \
    && _o_cor '1;32' '⚡ O Olimpo está em dia.' \
    || _o_cor '1;31' '⚡ O raio falhou. Os deuses estão zangados.'
}
# Só ver o que há de novo, sem instalar (o relâmpago antes do trovão).
alias raio='sudo apt update'
# Hades: leva os pacotes órfãos e limpa a cache (as almas esquecidas do Submundo).
hades() {
  _o_cor '1;35' '☠ Hades reclama as almas órfãs...'
  sudo apt autoremove --purge -y && sudo apt clean \
    && _o_cor '1;32' '☠ O Submundo está limpo.'
}
# Sair do terminal.
alias fugir='exit'
# Estige: limpa o ecrã.
alias estige='clear'
# Portas à escuta.
alias cerbero='sudo ss -tulpn'
# Teste rápido de rede.
alias hermes='ping -c 4 1.1.1.1'
alias olimpo='printf "zeus   atualizar tudo\nraio   só apt update\nhades  limpar órfãos e cache\nfugir  sair\nestige limpar o ecrã\ncerbero portas à escuta\nhermes ping rápido\n"'
