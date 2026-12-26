#!/usr/bin/env bash
# Ressources système (Linux/WSL2 et macOS) utiles au suivi du projet.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "Ressources système — $(date '+%Y-%m-%d %H:%M')"
if [ "$(uname -s)" = Darwin ]; then
  read -r _ l1 l5 l15 _ < <(sysctl -n vm.loadavg)
  echo "  CPU     : charge $l1 / $l5 / $l15 (1/5/15 min) sur $(sysctl -n hw.ncpu) cœurs"
  # Disponible : pages libres, inactives, spéculatives et purgeables (estimation)
  vm_stat | awk -v total="$(sysctl -n hw.memsize)" '
    /page size of/ {size = $8}
    /^Pages (free|inactive|speculative|purgeable):/ {pages += $NF}
    END {mb = 1048576; t = total / mb; a = pages * size / mb
         printf "  Mémoire : %d / %d Mo utilisés (%d %%), %d Mo disponibles\n", t - a, t, (t - a) * 100 / t, a}'
  sysctl -n vm.swapusage | tr ',' '.' | awk '{printf "  Swap    : %d / %d Mo\n", $6, $3}'
else
  read -r l1 l5 l15 _ < /proc/loadavg
  echo "  CPU     : charge $l1 / $l5 / $l15 (1/5/15 min) sur $(nproc) cœurs"
  free -m | awk '/^Mem:/  {printf "  Mémoire : %d / %d Mo utilisés (%d %%), %d Mo disponibles\n", $3, $2, $3*100/$2, $7}
                 /^Swap:/ {if ($2>0) printf "  Swap    : %d / %d Mo\n", $3, $2}'
fi
df -h "$ROOT" | awk 'NR==2 {printf "  Disque  : %s / %s utilisés (%s), %s libres\n", $3, $2, $5, $4}'
if command -v docker >/dev/null && docker info >/dev/null 2>&1; then
  n=$(($(docker ps -q | wc -l)))
  echo "  Docker  : actif, $n conteneur(s) en cours"
  docker ps --format '            - {{.Image}} ({{.Status}})' 2>/dev/null
else
  echo "  Docker  : INACCESSIBLE"
fi
pgrep -x 'blastem' >/dev/null && echo "  BlastEm : en cours d'exécution" || echo "  BlastEm : arrêté"
echo "  Top processus (CPU) :"
ps -Ao pcpu,pmem,comm | sed 1d | tr ',' '.' | LC_ALL=C sort -rn | sed -n '1,3p' |
  awk '{cpu = $1; mem = $2; $1 = $2 = ""; sub(/^ +/, ""); sub(/.*\//, "")
        printf "            %5s %% CPU  %5s %% RAM  %s\n", cpu, mem, $0}'
