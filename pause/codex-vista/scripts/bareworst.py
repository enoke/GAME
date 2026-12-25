import pickle,sys
V="C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista/"
n=pickle.load(open(V+sys.argv[1]+".pkl","rb"))
for r in sorted(n,key=lambda r:-r[7])[:40]:
    print(r[1],r[2],r[3],r[0],r[4],r[9],round(r[5]),"cover",round(r[6],2),"free",round(float(r[7]),1))
