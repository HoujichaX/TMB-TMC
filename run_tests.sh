#!/bin/sh
# 全部の検査を順に走らせる。NG が一つでもあれば終了コードが 0 にならない
# 各検査は、終了コードが 0 で、かつ最後の行が「NG 0」のときだけ通る
# (終了コードを返さない検査があるので、両方を見る)
set -e
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
status=0
for f in lang/test_kouzou.py \
         proto03/check_03a.py proto03/check_program.py proto03/check_03b.py \
         proto03/check_03ch.py proto03/check_ki.py \
         jisho/check_jisho.py \
         setsuzoku/check_setsuzoku.py setsuzoku/check_yaku.py \
         setsuzoku/check_ba.py setsuzoku/check_honyaku.py \
         tests/final_check.py sousetsu/check_tau.py sousetsu/check_ring.py \
         proto/check_01f.py proto02/check_02e.py proto04/check_04.py proto05/check_05.py \
         proto06/check_06.py proto07/check_07.py proto08/check_08.py proto09/check_09.py \
         proto10/check_10.py
do
  rc=0
  out=$(python3 "$f") || rc=$?
  last=$(printf '%s\n' "$out" | tail -n 1)
  printf '%-34s %s\n' "$f" "$last"
  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$last" | grep -Eq 'NG 0($|[^0-9])'; then
    status=1
    printf '%s\n' "$out"
    echo "失敗: $f(終了コード $rc)"
  fi
done
exit $status
