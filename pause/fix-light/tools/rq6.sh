cd C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light
B="pond,-585,1.7,12,-560,-3,42,11,1,7,65;cheng,62,1.7,-355,150,-3,-330,9,0,7,60;zhu,585,1.7,170,640,-3,240,16,0,7,60;eve,62,1.7,-355,150,-3,-330,17.6,0,7,60"
LIMIT=110 bash goplay.sh 清華大學與交通大學 shots/photo/fix-light/q6 "--at=$B" --variants=oldlake,newlake --wait=50 --time > q6.txt 2>&1
grep -hiE "error|waited|gpu" q6.txt | head -20
