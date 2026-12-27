#!/bin/sh
# 全部の検査を順に走らせる。NG が一つでもあれば終了コードが 0 にならない
set -e
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
for f in lang/test_kouzou.py \
         proto03/check_03a.py proto03/check_program.py proto03/check_03b.py \
         proto03/check_03ch.py proto03/check_ki.py \
         jisho/check_jisho.py \
         setsuzoku/check_setsuzoku.py setsuzoku/check_yaku.py \
         setsuzoku/check_ba.py setsuzoku/check_honyaku.py \
         tests/final_check.py sousetsu/check_tau.py sousetsu/check_ring.py \
         proto/check_01f.py proto02/check_02e.py
do
  printf '%-34s ' "$f"
  python3 "$f" | tail -1
done
