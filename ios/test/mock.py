import json, os, re, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
B="http://127.0.0.1:8765"; D=os.path.dirname(os.path.abspath(__file__))+"/"
cats=[{"category_id":"1","category_name":"DE | Action"},{"category_id":"2","category_name":"DEUTSCH | Familie"},{"category_id":"3","category_name":"EN | Drama"},{"category_id":"4","category_name":"DE (TR) Mix"}]
plot="Ein Testfilm mit einer etwas längeren Beschreibung, damit man den Umbruch sieht. "*3
def rows(t):
    out=[]
    for i in range(1,13):
        out.append({"category_id":str(1+i%4),("series_id" if t=="series" else "stream_id"):i,"name":f"DE - {t} Titel {i} (cat {1+i%4})","container_extension":"mp4",("cover" if t=="series" else "stream_icon"):B+"/c.jpg","plot":plot})
    return out
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def send(self,body,type="application/json",code=200):
        self.send_response(code); self.send_header("Content-Type",type); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        u=urlparse(self.path); q={k:v[0] for k,v in parse_qs(u.query).items()}
        try:
            if u.path=="/player_api.php":
                a=q.get("action","")
                if not a: d={"user_info":{"exp_date":"1798000000","status":"Active","active_cons":"0","max_connections":"1"}}
                elif a.endswith("categories"): d=cats
                elif a=="get_vod_info": d={"info":{"plot":plot,"genre":"Action","releasedate":"2025","duration":"01:30:00","youtube_trailer":"dQw4w9WgXcQ"}}
                elif a=="get_series_info": d={"info":{},"episodes":{str(s):[{"id":s*100+e,"episode_num":e,"season":s,"title":f"Teil {e}","container_extension":"mp4","info":{"plot":plot,"movie_image":B+"/c.jpg"}} for e in range(1,6)] for s in (1,2)}}
                else: d=rows({"get_live_streams":"live","get_vod_streams":"vod","get_series":"series"}[a])
                return self.send(json.dumps(d).encode())
            if u.path=="/c.jpg": return self.send(open(D+"c.jpg","rb").read(),"image/jpeg")
            f=D+"v.mp4"; data=open(f,"rb").read()
            m=re.match(r"bytes=(\d+)-",self.headers.get("Range","") or "")
            start=int(m[1]) if m else 0
            self.send_response(206 if m else 200); self.send_header("Content-Length",str(len(data)-start)); self.send_header("Accept-Ranges","bytes")
            if m: self.send_header("Content-Range",f"bytes {start}-{len(data)-1}/{len(data)}")
            self.end_headers(); self.wfile.write(data[start:])
        except (BrokenPipeError,ConnectionResetError): pass
ThreadingHTTPServer(("127.0.0.1",8765),H).serve_forever()
