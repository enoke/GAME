import sys, pickle, json, time, shutil
sys.path.insert(0,"C:/Users/enoke/Desktop/Program/GAME")
from pathlib import Path
import importlib.util
q=importlib.util.spec_from_file_location("worldgen.indoors.light","C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light/light_r3.py"); mod=importlib.util.module_from_spec(q); import worldgen.indoors; sys.modules[q.name]=mod; q.loader.exec_module(mod); worldgen.indoors.light=mod
from worldgen.indoors import store
t=time.time(); S=Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad"); out=Path("C:/Users/enoke/Desktop/Program/GAME/data/scenes/_light/indoors/nycu")
h=pickle.load(open(S/"indoors/hao.pkl","rb")); h=h[0] if isinstance(h,list) else h
e=store.build(h,out/(h.key+".land")); print(e["rooms"],e["lost"],h.key,round(time.time()-t))
mine=json.loads((S/"photo/vista/next/data/scenes/_rooms/indoors/nycu/index.json").read_text("utf8"))[0]; e["at"],e["turn"]=mine["at"],mine["turn"]; print(e["at"],e["turn"])
(out/"index.json").write_text(json.dumps([e],ensure_ascii=False),"utf8")
