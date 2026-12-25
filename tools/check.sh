#!/bin/bash
# check.sh COMMAND...: runs a trial on paper or a small test (more than 300 MB or a minute), one at a time beside the build and the game.
# While nobody builds and 2.5 GB are free, a second check takes the place of the build.
cd "/c/Users/enoke/Desktop/Program/GAME"; . tools/queue.sh
line=check
while read -r key free _; do [ "$key" = MemFree: ] && break; done < /proc/meminfo
[ -d data/.check-lock ] && [ ! -d data/.build-lock ] && [ -z "$(ls data/.build-queue)" ] && [ ${free:-0} -gt 2500000 ] && line=build
take $line; trap 'give $line' EXIT
"$@"
