import os, random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
os.makedirs('media',exist_ok=True)
F=["Nordlicht","Die stille Bucht","Kaltfront","Das letzte Signal","Hafenviertel","Sommer in Grau","Zweite Schicht","Der Kartenzeichner","Bergab","Neonregen","Falkenstein","Drei Tage Wind"]
S=["Station 9","Die Werft","Tiefenrausch","Morgenrot","Kommissar Behrens","Unter Tage","Inselwinter","Grenzland","Kanal 4","Der Leuchtturm"]
pal=[((12,40,80),(90,190,220)),((60,20,60),(240,130,90)),((10,50,50),(120,220,170)),((70,20,20),(240,180,80)),((20,20,60),(150,120,240)),((30,40,50),(200,210,220))]
def grad(w,h,a,b):
    g=Image.new('RGB',(1,2)); g.putpixel((0,0),a); g.putpixel((0,1),b); return g.resize((w,h),Image.BILINEAR)
def font(s):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
def scene(w,h,seed):
    r=random.Random(seed); a,b=pal[seed%6]; im=grad(w,h,a,b); d=ImageDraw.Draw(im)
    R=int(min(w,h)*.16); x=r.randint(R,w-R); y=int(h*.42); d.ellipse((x-R,y-R,x+R,y+R),fill=(255,240,210))
    for k in range(3):
        base=h*(.6+.13*k); f=r.uniform(1,3); p=r.uniform(0,6); c=tuple(int(v*(.75-.22*k)) for v in a)
        d.polygon([(0,h)]+[(i,base+math.sin(i/w*6*f+p)*h*.06+math.sin(i/w*23+p)*h*.015) for i in range(0,w+8,8)]+[(w,h)],fill=c)
    return im
for pre,L in(('f',F),('s',S)):
    for i,t in enumerate(L):
        im=scene(400,600,i*7+(3 if pre=='s' else 0)); d=ImageDraw.Draw(im); lines=t.split(' ') ; y=600-60-44*len(lines)
        for l in lines:
            s=38
            while font(s).getlength(l)>360: s-=1
            d.text((200,y),l,font=font(s),fill='white',anchor='mm'); y+=46
        im.save(f'media/{pre}{i+1}.jpg',quality=90)
for i in range(1,9): scene(480,270,i*5+1).save(f'media/e{i}.jpg',quality=90)
scene(1920,1080,6).filter(ImageFilter.GaussianBlur(1)).save('media/v.png')
