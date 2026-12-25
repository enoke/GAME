import sys; sys.path.insert(0,"C:/Users/enoke/Desktop/Program/GAME")
from worldgen.indoors import pieces, furnish
r=sorted(((sum(len(q[0]) for q in p.parts)//3,k) for k,p in pieces.PIECES.items()),reverse=True)
print(r[:40]); print(len(r), sum(a for a,_ in r))
print({k:p.shows for k,p in pieces.PIECES.items() if p.shows})
