# photo.sh OUT [NAME...]: the views of the photographs in the comparison sheet (places in cams.py)
W=/c/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls
V=$(cat $W/cams.txt); O=$1; shift; S=""; if [ $# -gt 0 ]; then for w in "$@"; do S="$S;$(echo "$V" | tr ';' '\n' | grep "^$w" | paste -sd ';')"; done; V=${S#;}; fi
LIMIT=${LIMIT:-420} COLS=${COLS:-4} WIDE=${WIDE:-700} bash $W/look.sh $O "$V"
