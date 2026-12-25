cd C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light
H="hao,#c9ee24dd,2,8.67,12.33,1.5,-116.9,-4,11,0,4,62;haon,#c9ee24dd,2,8.67,12.33,1.5,-116.9,-4,20,0,4,62;h14,#c9ee24dd,2,8.67,12.33,1.0,-116.9,2,14,1,12,80"
LIMIT=110 bash goplay.sh _light shots/photo/fix-light/q7 "--at=$H" --variants=now --wait=75 --rooms > q7.txt 2>&1
A="lib,#13c40dcc,1,-4.8,-16.4,1.6,17,4,11,0,4,68;kex,#1340c910,1,22.0,-5.6,1.6,-150,-6,11,0,4,68;gong,#4a1c690b,1,-8.3,-9.4,1.6,90,-6,11,1,4,68;zid,#06f575a1,1,11.6,8.2,1.6,140,-6,15,3,4,68;hall,#56edf8c9,2,-12,-0.1,1.6,0,-5,11,0,4,68;gym,#f2280a96,1,-15.5,13.6,1.6,95,-6,11,0,4,68;act,#be6f728c,1,52.6,-12.4,1.6,-4,-6,20,0,4,68;edu,#ae7448bd,1,15.8,-4.6,1.6,-90,-6,11,0,4,68"
LIMIT=130 bash goplay.sh 清華大學與交通大學 shots/photo/fix-light/q7 "--at=$A" --variants=now --wait=75 --rooms --time > q7b.txt 2>&1
grep -hiE "error|waited|gpu" q7.txt q7b.txt | head -30
