from pathlib import Path
import math
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.spatial import cKDTree

OUT = Path(__file__).resolve().parents[1] / 'assets'
W, H = 1050, 700
Y, X = np.mgrid[0:H,0:W].astype('float32'); x=(X-W/2)/H; y=(Y-H/2)/H

def noise(r,n,m=None):
    return cv2.resize(r.standard_normal((n,m or round(n*W/H))).astype('float32'),(W,H),interpolation=cv2.INTER_CUBIC)

def rgb(a): return Image.fromarray(np.clip(a,0,255).astype('uint8'))

def cmix(a,b,v):
    t=np.clip(v,0,1)[...,None];return np.array(a)*(1-t)+np.array(b)*t

def grain(im,r,amp=3.3):
    z=r.normal(0,amp,(im.height,im.width,1));return rgb(np.asarray(im).astype(float)+z)

def font(n,bold=False):
    for name in ('msyhbd.ttc' if bold else 'msyh.ttc','simhei.ttf','DejaVuSans.ttf'):
        for path in (Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/name,Path(name)):
            try:return ImageFont.truetype(str(path),n)
            except OSError:pass
    return ImageFont.load_default()

def stamp(im,pt,s,size,fill,bold=False): ImageDraw.Draw(im).text(pt,s,font=font(size,bold),fill=fill,stroke_width=0)

def place(base,paper,angle,center):
    sheet=paper.convert('RGBA').rotate(angle,resample=Image.Resampling.BICUBIC,expand=True); sh=Image.new('RGBA',base.size); mask=Image.new('L',base.size); corner=(int(center[0]-sheet.width/2),int(center[1]-sheet.height/2));mask.paste(sheet.getchannel('A'),(corner[0]+9,corner[1]+12));mask=mask.filter(ImageFilter.GaussianBlur(11)).point(lambda i:int(i*.29)); sh.paste((26,29,26,255),mask=mask); base.alpha_composite(sh);base.alpha_composite(sheet,corner)

def terrain(r):
    warp=.032*noise(r,7)+.011*noise(r,20)+.003*noise(r,48);v=x*.85+y*.44+.20*np.sin(4.7*y+.85*x)+.082*np.sin(8.2*y-1.4*x)+warp
    belt=np.exp(-((v-.18)/.48)**2);f=55*v+1.5*np.sin(6*y)+.26*noise(r,13);bands=.5+.5*np.cos(f);fract=np.abs(np.sin(2.3*f+.12*noise(r,44)))**13;rough=noise(r,13)*.012+noise(r,46)*.005+noise(r,142)*.0014
    z=.18*belt+.061*belt*bands**2+.011*belt*fract+rough+.012*noise(r,4);dy,dx=np.gradient(z);dx*=H*1.5;dy*=H*1.5;norm=np.sqrt(1+dx*dx+dy*dy);illum=(-dx*(-.68)-dy*(-.43)+.54)/norm
    mineral=np.clip(.17+.48*belt+.27*bands*belt+.17*fract*belt,.0,1);a=cmix((28,45,43),(165,173,140),mineral);a*=np.clip(.70+.56*illum,.26,1.27)[...,None];a+= (2.6*noise(r,100)+r.normal(0,2.8,(H,W)))[...,None]
    im=rgb(a);overlay=Image.new('RGBA',im.size);d=ImageDraw.Draw(overlay);d.line((W-143,53,W-43,53),fill=(232,230,207,160),width=2)
    for i in range(11):d.line((W-143+i*10,53,W-143+i*10,53+(10 if i%5==0 else 4)),fill=(232,230,207,180),width=1)
    return Image.alpha_composite(im.convert('RGBA'),overlay).convert('RGB')

def printroom(r):
    base=grain(rgb(cmix((127,143,146),(197,193,171),(.55+.36*x-.32*y+.045*noise(r,8)))),r).convert('RGBA'); p=Image.new('RGB',(540,670),'#e6dfc9');d=ImageDraw.Draw(p);d.rectangle((28,30,511,633),outline='#182e59',width=2);d.rectangle((55,52,102,606),fill='#223966');d.line((135,110,487,110),fill='#334568',width=4);stamp(p,(142,115),'放映',95,'#26385b',True);stamp(p,(145,525),'社团海报习作',21,'#364b63');place(base,grain(p,r,3),13,(350,354))
    p=Image.new('RGB',(495,625),'#193f86');d=ImageDraw.Draw(p);d.rectangle((26,29,467,598),outline='#e9d8a9',width=2)
    for j in range(15):
        rad=208-j*10; d.arc((262-rad,286-rad,262+rad,286+rad),23,317,fill='#eee5c9',width=4 if j%3 else 7)
    d.polygon([(26,373),(337,92),(421,106),(109,422)],fill='#c94835');d.polygon([(204,444),(439,247),(469,254),(469,310),(276,466)],fill='#c94835');stamp(p,(42,494),'校 园 展 映',42,'#f4ebca',True);d.line((43,566,447,566),fill='#e6d9b1',width=2);place(base,grain(p,r,4.8),-12,(730,354));return grain(base.convert('RGB'),r,1.7)

def waveform(r):
    im=rgb(cmix((22,29,40),(46,63,70),(.45-.43*y+.06*noise(r,5)))); d=ImageDraw.Draw(im);left,right=57,W-44;mid=340
    for i in range(19): px=left+i*(right-left)/18;d.line((px,94,px,H-92),fill=(72,85,94),width=1)
    for j in range(8): py=105+j*68;d.line((left,py,right,py),fill=(63,77,81),width=1)
    n=350;t=np.linspace(0,1,n);env=sum(a*np.exp(-((t-b)/s)**2) for a,b,s in [(1,.17,.08),(.56,.34,.045),(1.08,.51,.10),(.72,.71,.075),(.44,.89,.04)]);wig=.22+.78*np.abs(np.sin(164*t+2*np.sin(t*43)))*(.65+.45*r.random(n));amp=env*wig*155+2
    for j,ar in enumerate(amp):
        px=int(left+t[j]*(right-left));d.line((px,mid-ar,px,mid+ar*.85),fill=(164+int(38*t[j]),206,187),width=2)
    sx=round(left+.55*(right-left));d.line((sx,80,sx,562),fill='#efac77',width=2);d.polygon([(sx-7,77),(sx+7,77),(sx,89)],fill='#efac77')
    for j,txt in enumerate(['00:00','00:12','00:24','00:36']):stamp(im,(left+j*300,586),txt,20,'#b2c0bd');return_img=im
    return grain(return_img,r,2)

def cards(r):
    base=grain(rgb(cmix((151,145,124),(209,201,169),(.64-.32*y+.1*np.sin(3*x)+.04*noise(r,9)))),r,3).convert('RGBA')
    for idx,(angle,cx,cy) in enumerate([(7,480,382),(-5,543,365),(6,560,331)]):
        p=Image.new('RGB',(606,404),['#d6cfb0','#d4bb80','#eee7d0'][idx]);d=ImageDraw.Draw(p);d.line((44,72,558,72),fill='#6b786c',width=2);d.line((75,80,75,364),fill='#bd8e7f',width=2)
        for j in range(7):d.line((40,115+j*36,565,115+j*36),fill='#abb5a5',width=1)
        if idx==2:
            stamp(p,(42,21),'参考文献',24,'#344d43',True);stamp(p,(458,25),'004 / 12',19,'#5c6251');stamp(p,(93,122),'沉积构造',48,'#36463e',True);stamp(p,(94,224),'野外观察与地层记录',24,'#536057');d.line((92,294,368,294),fill='#7f7961',width=2);d.line((92,306,287,306),fill='#7f7961',width=2)
        place(base,grain(p,r,3.8),angle,(cx,cy))
    return base.convert('RGB')

def thinsection(r):
    pts=r.uniform([-135,-120],[W+135,H+120],(135,2));skew=np.c_[pts[:,0]*.78+.18*pts[:,1],pts[:,1]*1.2];p=np.stack([X*.78+.18*Y+4*noise(r,22),Y*1.2+4*noise(r,25)],axis=-1);dist,idx=cKDTree(skew).query(p,k=2);a=idx[:,:,0];c=np.array([[96,151,143],[184,139,92],[103,109,143],[198,192,152],[69,99,109],[174,142,138],[94,114,96],[64,75,80],[212,207,187]])[r.integers(0,9,len(pts))][a];theta=r.uniform(0,math.pi,len(pts))[a];f=r.uniform(.11,.55,len(pts))[a]; tw=np.sin((X*np.cos(theta)+Y*np.sin(theta))*f+.55*noise(r,18));l=.81+.20*(tw>0)+.1*np.sin((X*.75+Y*.4)*.016+r.uniform(0,6,len(pts))[a]);gap=dist[:,:,1]-dist[:,:,0];l*=.27+.73*np.minimum(1,gap/2.7); img=c*l[...,None]+(2*noise(r,20)+r.normal(0,3.8,(H,W)))[...,None];return rgb(img)

def timetable(r):
    base=grain(rgb(cmix((96,116,112),(178,181,158),.6-.35*y+.1*x+.045*noise(r,8))),r).convert('RGBA');p=Image.new('RGB',(810,505),'#f0e9d3');d=ImageDraw.Draw(p);stamp(p,(40,21),'空堂 · 周计划',35,'#2d4f50',True);stamp(p,(640,35),'WEEK  11',18,'#536b65');left,top,cw,rh=72,116,136,55
    for i,day in enumerate(['一','二','三','四','五']):stamp(p,(left+i*cw+55,77),day,20,'#335552')
    for j in range(6):stamp(p,(24,top+j*rh+8),f'{8+2*j:02d}',16,'#63756d')
    for j in range(7):d.line((left,top+j*rh,left+cw*5,top+j*rh),fill='#839d94',width=1)
    for i in range(6):d.line((left+i*cw,top,left+i*cw,top+rh*6),fill='#839d94',width=1)
    for i,j,n,c in [(0,1,2,'#6b9d98'),(1,0,2,'#b5aa76'),(1,4,1,'#63918f'),(2,2,2,'#7d9a78'),(3,1,1,'#bea577'),(3,4,2,'#6a9993'),(4,2,2,'#8c9e7c')]:d.rectangle((left+i*cw+5,top+j*rh+4,left+(i+1)*cw-5,top+(j+n)*rh-5),fill=c)
    place(base,grain(p,r,3.2),-8,(543,348));return base.convert('RGB')

if __name__=='__main__':
    for i,(key,fn) in enumerate([('field',terrain),('poster',printroom),('voice',waveform),('index',cards),('bench',thinsection),('grid',timetable)]):
        image=fn(np.random.default_rng(6721+i));target=OUT/(key+'.webp');tmp=target.with_suffix('.working');image.save(tmp,'WEBP',quality=84,method=5);os.replace(tmp,target);print(key,image.size,target.stat().st_size,flush=True)
