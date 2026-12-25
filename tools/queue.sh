# queue.sh: "take NAME" waits for the shared lock data/.NAME-lock, first come, first served; "give NAME" hands it on.
# Many agents share one graphics card and 16 GB of memory, so one game, one build and one check run at a time.
# FIRST=1 puts a job before all others that wait. A job also waits up to three minutes for 1.5 GB of free memory.
take() {
  local lock=data/.$1-lock line=data/.$1-queue first now then holder key free wait=0; mkdir -p $line
  ticket=$line/${FIRST:+0}$(printf '%(%s)T' -1)$RANDOM$$
  while :; do
    printf '%(%s)T' -1 > $ticket; read -r now < $ticket
    for first in $line/*; do break; done
    if [ "$first" = "$ticket" ]; then
      while read -r key free _; do [ "$key" = MemFree: ] && break; done < /proc/meminfo
      if [ ${free:-9999999} -lt 1500000 ] && [ $wait -lt 90 ]; then wait=$((wait + 1))
      elif mkdir $lock 2>/dev/null; then echo $$ > $lock.pid; rm -f $ticket; return; fi
      read -r holder 2>/dev/null < $lock.pid && ! kill -0 $holder 2>/dev/null && { rm -f $lock.pid; rmdir $lock 2>/dev/null; }  # its owner was stopped
    else  # somebody ahead who has not been seen for a minute is gone
      then=0; read -r then 2>/dev/null < "$first"; [ $((now - ${then:-0})) -gt 60 ] && rm -f "$first"
    fi
    sleep 2
  done
}
give() { rm -f data/.$1-lock.pid $ticket; rmdir data/.$1-lock 2>/dev/null; }
