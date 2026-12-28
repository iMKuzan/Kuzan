import os, sys, traceback, json
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/"pc"))
os.environ["PYTHON_VLC_LIB_PATH"]=r"C:\Program Files\VideoLAN\VLC\libvlc.dll"; os.environ["PYTHON_VLC_MODULE_PATH"]=r"C:\Program Files\VideoLAN\VLC"
import iptv_player as m
from PIL import ImageGrab
m.CONFIG.write_text(json.dumps({"server":"http://127.0.0.1:8767","user":"demo","pw":"demo","favs":[]}))
m.UPDATE="http://127.0.0.1:1/"; out=[]
def say(*a):
    t=" ".join(map(str,a)); out.append(t); print(t,flush=True)
(R/"shots").mkdir(exist_ok=True)
app=m.App(); app.minsize(500,400); app.geometry("700x500+150+120")
app.report_callback_exception=lambda *e:(traceback.print_exception(*e),say("FEHLER",e[1]))
real=app.monitor
def pos(t): app.update(); say(t,"fenster",app.winfo_rootx(),app.winfo_rooty(),app.winfo_width(),app.winfo_height(),"video",app.video.winfo_rootx(),app.video.winfo_rooty(),app.video.winfo_width(),app.video.winfo_height(),app.state(),app.geometry())
def shot(n): app.update(); ImageGrab.grab().save(R/"shots"/(n+".png"))
fake=lambda b: setattr(app,"monitor",lambda:b)
wiggle=lambda x: app.event_generate("<Motion>",warp=True,x=x,y=200)
steps=[(2000,lambda:(say("bildschirm",app.winfo_screenwidth(),app.winfo_screenheight(),"monitor",real()),app.open("Filme"))),
(2500,lambda:(app.lift(),app.focus_force(),pos("start"),app.play(app.entries("en")[0]))),
(9000,app.fullscreen),(800,lambda:(pos("echt"),wiggle(300))),(1500,lambda:(app.find_subtitles(),app.choose_subtitle(*app.subtitles[0]))),(1500,lambda:wiggle(320)),(1200,lambda:(say("osd",app.osd.state(),app.osd.geometry()),shot("1_vollbild"))),
(50,app.toggle_pause),(900,lambda:shot("2_pause")),(50,app.toggle_pause),
(50,app.fullscreen),(800,lambda:pos("zurueck")),
(50,lambda:(fake((180,90,640,480)),app.fullscreen())),(1500,lambda:(pos("soll 180 90 640 480"),wiggle(200))),(1000,lambda:(say("osd",app.osd.geometry()),shot("3_versetzt"))),(50,app.fullscreen),(800,lambda:pos("zurueck")),
(50,lambda:(fake((-1920,0,1920,1080)),app.fullscreen())),(1500,lambda:pos("soll -1920 0 1920 1080")),(50,app.fullscreen),(800,lambda:pos("zurueck")),
(50,lambda:app.state("zoomed")),(800,lambda:(pos("maximiert"),app.fullscreen())),(1500,lambda:pos("soll -1920 aus maximiert")),(50,app.fullscreen),(800,lambda:(pos("wieder maximiert"),shot("4_fenster"))),
(50,lambda:(print("::notice::"+"%0A".join(out),flush=True),os._exit(0)))]
def run(i=0):
    d,f=steps[i]
    def go():
        try: f()
        except Exception as e: traceback.print_exc(); say("FEHLER",i,repr(e))
        run(i+1)
    app.after(d,go)
run(); app.mainloop()
