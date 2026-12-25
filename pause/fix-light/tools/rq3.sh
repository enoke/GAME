cd C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light
A="lib,#13c40dcc,1,-4.8,-16.4,1.6,17,4,11,0,4,68;lib2,#13c40dcc,2,-6,-2.7,1.6,90,-6,11,0,4,68;hao,#c9ee24dd,2,8.67,12.33,1.5,-116.9,-4,11,0,4,62;haon,#c9ee24dd,2,8.67,12.33,1.5,-116.9,-4,20,0,4,62;kex,#1340c910,1,22.0,-5.6,1.6,90,-6,11,0,4,68;gong,#4a1c690b,1,-8.3,-9.4,1.6,90,-6,11,1,4,68;zid,#06f575a1,1,11.6,8.2,1.6,90,-6,15,3,4,68;hall,#56edf8c9,2,-12,-0.1,1.6,0,-5,11,0,4,68;dorm,#93330735,1,-12.1,-1.9,1.6,-94,-6,11,0,4,68;gym,#f2280a96,1,-15.5,13.6,1.6,95,-6,11,0,4,68;act,#be6f728c,1,52.6,-12.4,1.6,-4,-6,20,0,4,68;edu,#ae7448bd,1,15.8,-4.6,1.6,-90,-6,11,0,4,68"
B="pond,-585,1.7,12,-560,-3,42,11,1,7,65;gate,33,1.65,-298,-37,8,-350,11,0,4,60;clock,72,1.65,-478,46,3,-458,10,1,4,60"
LIMIT=150 bash goplay.sh 清華大學與交通大學 shots/photo/fix-light/q3 "--at=$A" --variants=now --wait=75 --rooms > q3a.txt 2>&1
LIMIT=100 bash goplay.sh 清華大學與交通大學 shots/photo/fix-light/q3 "--at=$B" --variants=now --wait=50 > q3b.txt 2>&1
LIMIT=150 bash go.sh 清華大學與交通大學 shots/photo/fix-light/q3o "--at=$A" --variants=now --wait=75 --rooms > q3c.txt 2>&1
LIMIT=100 bash go.sh 清華大學與交通大學 shots/photo/fix-light/q3o "--at=$B" --variants=now --wait=50 > q3d.txt 2>&1
grep -hiE "error|waited" q3[abcd].txt | head -20
