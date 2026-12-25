import sys; exec(open("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista/shard.py",encoding="utf8").read().split('if __name__')[0])
E,L,F=(-93,1.7,190),(-40,8,60),50
for py in range(572,606,4):
    print(py, [(lambda o: "-" if not o else f"{o[0][1][:3]} {o[0][0]:.0f}")(hits(*ray(E,L,F,px,py))) for px in range(780,826,5)])
