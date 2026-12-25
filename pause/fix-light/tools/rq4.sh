cd C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light
O=shots/photo/fix-light/q4
LIMIT=80 bash goplay.sh 日月潭 $O "--at=sm,-1696,1.7,-1384,0,0,0,10,1,7,60;sme,-1696,1.7,-1384,0,0,0,17.8,0,4,60" --variants=now --wait=50 > q4a.txt 2>&1
LIMIT=80 bash goplay.sh skogafoss $O "--at=sk,-60,1.7,230,-5,22,0,11,0,7,60;skg,-60,1.7,230,-5,22,0,11,3,7,60" --variants=now --wait=50 > q4b.txt 2>&1
LIMIT=80 bash goplay.sh 東京鐵塔 $O "--at=tk,41,1.7,236,0,60,0,10,1,4,60;tkn,41,1.7,236,0,60,0,20,0,4,60" --variants=now --wait=50 > q4c.txt 2>&1
grep -hiE "error|waited" q4[abc].txt | head -20
