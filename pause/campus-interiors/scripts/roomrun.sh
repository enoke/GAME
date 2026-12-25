# walkrun.sh NAME...: the walks w_NAME.json one after another, each a run of its own in the queue
S=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/indoors; cd /c/Users/enoke/Desktop/Program/GAME
for n in "$@"; do EXTRA="--clean --tours=$S/w_$n.json" LIMIT=420 tools/game.sh 清華大學與交通大學 indoors shots/indoors/w > $S/r2s_$n.txt 2>&1; echo "== $n: $(grep -c 'stuck 0 times' $S/r2s_$n.txt) free; $(grep -c 'SCRIPT ERROR\|SHADER ERROR' $S/r2s_$n.txt) errors"; grep "entered\|stuck at\|walked\|RESULT\|no way" $S/r2s_$n.txt | cut -c1-190; done
