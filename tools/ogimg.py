import sys,re,subprocess,html
from urllib.parse import urljoin
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
def og(url):
    try: h=subprocess.run(["curl","-sL","-m","25","-A",UA,url],capture_output=True).stdout.decode('utf-8','ignore')
    except Exception as e: return None
    for pat in [r'<meta[^>]+property=["\']?og:image(?::url)?["\']?\s+content=([^"\'\s>][^\s>]*)',r'<meta[^>]+property=["\']og:image(?::url)?["\'][^>]*content=["\']([^"\']+)',r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*property=["\']og:image',r'<meta[^>]+name=["\']twitter:image["\'][^>]*content=["\']([^"\']+)']:
        m=re.search(pat,h,re.I)
        if m: return urljoin(url,html.unescape(m.group(1).strip()))
    return None
if __name__=="__main__":
    for u in sys.argv[1:]: print(og(u),"<-",u)
