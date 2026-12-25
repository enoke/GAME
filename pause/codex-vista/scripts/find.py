"""find.py QUERY...: photographs on Commons, title, size and address of a small copy."""
import json, sys, urllib.parse, urllib.request
for q in sys.argv[1:]:
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(dict(action="query", format="json", generator="search", gsrsearch=q, gsrnamespace=6, gsrlimit=12, prop="imageinfo", iiprop="url|size", iiurlwidth=960))
    d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "scenery-reference/1.0"}), timeout=20))
    print("==", q)
    for p in d.get("query", {}).get("pages", {}).values():
        i = p["imageinfo"][0]; print(p["title"], i["width"], i["height"], i["thumburl"].split("?")[0])
