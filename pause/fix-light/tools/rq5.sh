cd C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light
H="hao,#c9ee24dd,2,8.67,12.33,1.5,-116.9,-4,11,0,4,62;haon,#c9ee24dd,2,8.67,12.33,1.5,-116.9,-4,20,0,4,62;h14,#c9ee24dd,2,8.67,12.33,1.0,-116.9,2,14,1,12,80"
LIMIT=110 bash goplay.sh _light shots/photo/fix-light/q5 "--at=$H" --variants=now --wait=75 --rooms > q5.txt 2>&1
grep -hiE "error|waited" q5.txt | head -20
