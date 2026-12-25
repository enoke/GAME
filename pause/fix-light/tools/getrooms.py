import json,sys,time,urllib.parse,urllib.request,pathlib
D=pathlib.Path(sys.argv[1]); UA={"User-Agent":"photo-reference-check/1.0 (generic client)"}
api="https://commons.wikimedia.org/w/api.php?"
def get(q): return json.load(urllib.request.urlopen(urllib.request.Request(api+urllib.parse.urlencode(q),headers=UA),timeout=30))
n=0
for s in ("incategory:\"Classrooms in Taiwan\"","classroom interior university Taiwan","library interior Taiwan university","university corridor Taiwan interior","incategory:\"Interiors of libraries in Taiwan\"","incategory:\"Interiors of universities in Taiwan\"","lecture hall university Taiwan","dormitory room university Taiwan"):
    try: r=get(dict(action="query",format="json",generator="search",gsrsearch=s+" filetype:bitmap",gsrnamespace=6,gsrlimit=12,prop="imageinfo",iiprop="url|mime",iiurlwidth=640))
    except Exception as e: print(s,e); continue
    for p in (r.get("query",{}).get("pages",{}) or {}).values():
        i=p["imageinfo"][0]; f=D/f"{p['pageid']}.jpg"
        if f.exists() or i.get("mime")!="image/jpeg": continue
        try: f.write_bytes(urllib.request.urlopen(urllib.request.Request(i["thumburl"],headers=UA),timeout=30).read()); n+=1
        except Exception as e: print(p["title"].encode("ascii","replace"),e)
        time.sleep(0.4)
    print(s,n)
