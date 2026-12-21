import json,sys,urllib.parse,subprocess
UA="WeekendFunBot/1.0 (penguin-yeh github pages)"
def search(q,n=6):
    u="https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(dict(action="query",format="json",generator="search",gsrsearch=q+" filetype:bitmap",gsrnamespace=6,gsrlimit=n,prop="imageinfo",iiprop="url|size",iiurlwidth=800))
    r=json.loads(subprocess.run(["curl","-s","-m","20","-A",UA,u],capture_output=True).stdout or b"{}")
    out=[]
    for p in sorted(r.get("query",{}).get("pages",{}).values(),key=lambda p:p.get("index",0)):
        ii=p["imageinfo"][0]; out.append((p["title"],ii.get("thumburl"),ii.get("descriptionurl")))
    return out
if __name__=="__main__":
    for q in sys.argv[1:]:
        print("##",q)
        for t,th,d in search(q): print("  ",t,"|",th)
