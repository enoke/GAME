O=C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap; P=C:/Users/enoke/Desktop/Program/GAME/data/scenes
W="wall,150,1.7,-250,90,8,-200,15,0,7,50"
T="cypress,-135,1.7,330,-100,6,325,10,0,7,62;cypress1,-135,1.7,330,-100,6,325,10,0,1,62;araucaria,-40,1.7,-335,-60,7,-361,10,0,7,55"
C="cedars,11264,25,25600,11400,-10,25700,10,0,7,62;cedars2,11264,1.7,25600,11290,8,25620,10,0,7,62"
for g in old:godot new:$O/game/godot; do
  bash $O/ride.sh con_${g%%:*} ${g#*:} 清華大學與交通大學 look $P --clean "--at=$T" | grep "ERROR\|RESULT\|saved"
  bash $O/ride.sh con_${g%%:*}_m ${g#*:} moscow_kremlin look $P --clean "--at=$W" | grep "ERROR\|RESULT\|saved"
  bash $O/ride.sh con_${g%%:*}_c ${g#*:} 新竹 look $P --clean "--at=$C" | grep "ERROR\|RESULT\|saved"
  bash $O/motion.sh con_${g%%:*}_f ${g#*:} 新竹 "ced_walk,11264,1.7,25600,11290,8,25620,11,0,7,1.5;ced_run,11264,25,25600,11400,-10,25700,11,0,7,6"
done
bash $O/try.sh after2
date +%H:%M
