import json, os, re
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
B="http://127.0.0.1:8767"; D=os.path.dirname(os.path.abspath(__file__))+"/media/"
src=open(D+"../gen.py",encoding="utf-8").read(); ns={}
for l in src.splitlines():
    if l.startswith(("F=","S=")): exec(l,ns)
L=["Nordkanal HD","Stadt TV","Kino Eins","Sportblick","Doku Welt","Kinderzeit","Musikwelle","Regional 24","Serienkanal","Nachrichten Plus","Natur HD","Filmklassik"]
P={"vod":["Action","Drama","Thriller","Familie"],"series":["Krimi","Drama","Neu"],"live":["Vollprogramm","Sport","Doku","Kinder"]}
FP="Ein abgelegener Ort im hohen Norden, eine Nacht ohne Strom und ein Funkspruch, den es nicht geben dürfte. Als Mara der Spur folgt, merkt sie, dass jemand im Ort viel zu verbergen hat."
SP="Auf einer alten Forschungsstation nimmt ein kleines Team den Betrieb wieder auf. Doch die Aufzeichnungen ihrer Vorgänger enden mitten im Satz."
EP=[("Ankunft","Das Team erreicht die Station und findet eine verschlossene Tür, die auf keinem Plan steht."),("Funkstille","Der Kontakt zum Festland bricht ab. Jonas repariert die Antenne und hört eine fremde Stimme."),("Der Plan","Ein altes Notizbuch verrät, was die Vorgänger wirklich gesucht haben."),("Unter dem Eis","Zwei von ihnen steigen in den Schacht hinab. Nur einer kommt pünktlich zurück."),("Sturm","Das Wetter schlägt um, und die Vorräte reichen nicht für alle."),("Heimweg","Die Rettung ist unterwegs, doch nicht jeder will die Station verlassen.")]
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def send(self,b,t="application/json"):
        self.send_response(200); self.send_header("Content-Type",t); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u=urlparse(self.path); q={k:v[0] for k,v in parse_qs(u.query).items()}
        try:
            if u.path=="/player_api.php":
                a=q.get("action","")
                k="vod" if "vod" in a else "live" if "live" in a else "series"
                if not a: d={"user_info":{"exp_date":"1830000000","status":"Active","active_cons":"0","max_connections":"1"}}
                elif a.endswith("categories"): d=[{"category_id":str(i),"category_name":"DE | "+n} for i,n in enumerate(P[k][:2])]+[{"category_id":"2","category_name":"EN - Netflix"},{"category_id":"3","category_name":"FR | Cinema"}]
                elif a=="get_vod_info": d={"info":{"plot":FP,"genre":"Thriller","releasedate":"2025","duration":"01:48:00"}}
                elif a=="get_series_info": d={"info":{},"episodes":{str(s):[{"id":s*100+e,"episode_num":e,"season":s,"title":t,"container_extension":"mkv","info":{"plot":p,"movie_image":f"{B}/e{e}.jpg"}} for e,(t,p) in enumerate(EP,1)] for s in (1,2)}}
                else:
                    names={"vod":ns["F"],"series":ns["S"],"live":L}[k]; pre={"vod":"f","series":"s"}.get(k)
                    d=[{"category_id":str((i-1)%len(P[k])),("series_id" if k=="series" else "stream_id"):i,"name":("EN - " if (i-1)%4==2 else "DE - ")+n,"container_extension":"mkv",("cover" if k=="series" else "stream_icon"):f"{B}/{pre}{i}.jpg" if pre else "","plot":SP if k=="series" else FP} for i,n in enumerate(names,1)]
                return self.send(json.dumps(d).encode())
            if u.path.endswith(".jpg"): return self.send(open(D+os.path.basename(u.path),"rb").read(),"image/jpeg")
            data=open(D+("sub.mkv" if u.path.endswith("mkv") else "v.mp4"),"rb").read(); m=re.match(r"bytes=(\d+)-",self.headers.get("Range") or ""); s=int(m[1]) if m else 0
            self.send_response(206 if m else 200); self.send_header("Content-Length",str(len(data)-s)); self.send_header("Accept-Ranges","bytes")
            if m: self.send_header("Content-Range",f"bytes {s}-{len(data)-1}/{len(data)}")
            self.end_headers(); self.wfile.write(data[s:])
        except (BrokenPipeError,ConnectionResetError): pass
ThreadingHTTPServer(("127.0.0.1",8767),H).serve_forever()
