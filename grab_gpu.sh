#!/usr/bin/env bash
# 搶卡：大卡（G4／A100）常回 503 Service Unavailable 時用。
# 每輪同時開 4 路向 Colab 要卡，誰先拿到就留誰、其餘立刻還；沒拿到停 3 秒再搶，
# 被回「太頻繁」才退 120 秒。拿到後印出機器名稱就結束，機器留給你接著用。
#
# 用法： bash grab_gpu.sh [名稱前綴] [最多搶幾分鐘]
#   例： bash grab_gpu.sh mygrab 600
# 拿到後： colab exec -s <印出的名稱> -f job.py   （用完記得 colab stop -s <名稱>）
#
# Grab a scarce Colab GPU: 4 parallel requests per round (G4 x2, A100 x2),
# keep the first that succeeds, release the rest, retry every ~3 s.
set -u
PREFIX=${1:-grab}
MINUTES=${2:-600}
SLOTS=${SLOTS:-"1:G4 2:A100 3:G4 4:A100"}
COLAB=${COLAB:-$(command -v colab || echo "$HOME/.local/bin/colab")}
TMP=$(mktemp -d)
DEADLINE=$(( $(date +%s) + MINUTES * 60 ))
has_ses() { "$COLAB" sessions 2>&1 | grep -qw "$1"; }

rounds=0
while [ "$(date +%s)" -lt "$DEADLINE" ]; do
  rounds=$((rounds+1))
  pids=""
  for slot in $SLOTS; do
    n=${slot%%:*}; gpu=${slot#*:}
    timeout 180 "$COLAB" new -s "$PREFIX-$n" --gpu "$gpu" < /dev/null > "$TMP/$n.out" 2>&1 &
    pids="$pids $!"
  done
  # 只等這幾路。不能裸寫 wait：它會連你在背景開的其他程式（例如防睡眠）一起等，整支卡死。
  wait $pids
  got=""
  for slot in $SLOTS; do
    n=${slot%%:*}; gpu=${slot#*:}
    if [ -z "$got" ] && grep -aq "READY" "$TMP/$n.out" && has_ses "$PREFIX-$n"; then
      got="$PREFIX-$n"; echo "第 $rounds 輪拿到 $gpu：$got"
    elif has_ses "$PREFIX-$n"; then
      "$COLAB" stop -s "$PREFIX-$n" > /dev/null 2>&1   # 多拿到的立刻還，避免同時計費
    fi
  done
  [ -n "$got" ] && { rm -rf "$TMP"; echo "$got"; exit 0; }
  msg=$(cat "$TMP"/*.out | grep -aoE 'Service Unavailable|Too many[^.]*|quota[^.]*' | sort | uniq -c | tr '\n' ' ')
  [ $((rounds % 20)) -eq 1 ] && echo "[$(date '+%T')] 第 $rounds 輪沒拿到：$msg"
  if echo "$msg" | grep -qiE 'too many|quota'; then sleep 120; else sleep 3; fi
done
rm -rf "$TMP"
echo "搶了 $MINUTES 分鐘、$rounds 輪都沒拿到" >&2
exit 1
