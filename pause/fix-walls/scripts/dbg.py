import sys; sys.path[:0]=["C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/r3","C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/r3/tests"]
from test_landmark_nthu import *
from test_landmark_qingjiao_path import RADIUS,TALL
print(RADIUS,TALL)
for gap in (5.0,3.0):
    house, other = Polygon(rect(-20, 0, 40, 30)), Polygon(rect(-20, -gap - 20, 40, 20))
    m = K.Campus(FRAME, level); m.learn_ways([item("building", "yes", s.exterior.coords) for s in (house, other)])
    old=K._side_stairs
    for name, shape in (("甲館", house), ("乙館", other)):
        with m.house(name, shape):
            K.block(m, shape, 2, base=GROUND + 1.9)
            if shape is house: p, way, z = K.entrance(m, shape, 0.0, 0.0, GROUND + 1.9)
    walk=Walk(level,m)
    for s in (-1,1):
        for y in (-0.7,-0.8,-0.95):
            h,w=walk.along(m.scene([(13*s,-gap+.7),(13*s,y),(0,y)])); print(gap,s,y,np.round(h[::4],2).tolist(),w[:6])
