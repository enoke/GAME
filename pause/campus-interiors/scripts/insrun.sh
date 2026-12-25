# insrun.sh LIST OUT: pictures inside of the places in ins_LIST.txt
S=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/indoors; cd /c/Users/enoke/Desktop/Program/GAME
EXTRA="--clean --inside=$(tr -d '\r\n' < $S/ins_$1.txt)" LIMIT=240 tools/game.sh 清華大學與交通大學 inside shots/indoors/$2 > $S/r2i_$1.txt 2>&1; grep -v "^  ok" $S/r2i_$1.txt | cut -c1-200
