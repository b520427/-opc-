"""Render an original geological relief block for the field notebook cover."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

OUT = Path(__file__).resolve().parents[1] / 'assets' / 'field-generated.webp'
rng = np.random.default_rng(421)
n = 241
v, u = np.mgrid[0:1:complex(n), 0:1:complex(n)]

def noise(size):
    samples = rng.uniform(-1, 1, (size, size)).astype('float32')
    return np.asarray(Image.fromarray(samples).resize((n, n), Image.Resampling.BICUBIC))

def peak(x, y, width, height):
    return np.exp(-((u-x)**2 + (v-y)**2) / width**2) * height

terrain = peak(.45,.39,.28,.92) + peak(.72,.58,.17,.46) + peak(.27,.68,.21,.31)
ridges = 1 - np.abs(noise(9) + .38*noise(21) + .15*noise(45))
terrain *= .54 + .57*ridges
terrain += .17*peak(.74,.24,.27,1) + .048*noise(11) + .019*noise(32) + .008*noise(79)
terrain = np.maximum(.012, terrain)
w, h = 1320, 800
yy, xx = np.mgrid[:h,:w]
glow = np.exp(-((xx-750)/600)**2 - ((yy-350)/450)**2)
bg = np.array([16, 56, 57]) + glow[:,:,None]*[11, 25, 24]
im = Image.fromarray(bg.astype('uint8'))
draw = ImageDraw.Draw(im)
def project(a,b,z):
    return (690 + 553*(a-b), 182 + 223*(a+b) - 319*z)
for k in np.arange(-3,4,.16):
    for a,b in [((k,-3),(k,4)),((-3,k),(4,k))]:
        draw.line([project(*a,-.28),project(*b,-.28)], fill=(37,78,77),width=1)
shadow = Image.new('L', im.size); sd=ImageDraw.Draw(shadow)
sd.polygon([project(a,b,-.31) for a,b in [(0,0),(1,0),(1,1),(0,1)]],fill=190)
im.paste((7,32,34),mask=shadow.filter(ImageFilter.GaussianBlur(19)))
draw=ImageDraw.Draw(im)
strata=[(60,81,76),(95,107,91),(166,139,110),(204,167,118),(148,122,101),(123,119,99),(194,170,136),(132,140,116),(92,111,93),(153,160,124),(103,128,104)]
for side in (0,1):
    for i in range(n-1):
        s=i/(n-1); t=(i+1)/(n-1)
        a,b=(s,1) if side==0 else (1,s); c,d=(t,1) if side==0 else (1,t)
        za,zb=(terrain[-1,i],terrain[-1,i+1]) if side==0 else (terrain[i,-1],terrain[i+1,-1])
        def depths(f,top):
            bend=.018*np.sin(f*12+side)+.008*np.sin(f*24)
            return [-.25]+[-.25+j*.022+bend*np.sin(j*np.pi/11) for j in range(1,11)]+[top]
        left,right=depths(s,za),depths(t,zb)
        for j,col in enumerate(strata):
            shade=(.81 if side else 1.0) + rng.uniform(-.045,.045)
            draw.polygon([project(a,b,left[j]),project(c,d,right[j]),project(c,d,right[j+1]),project(a,b,left[j+1])],fill=tuple(int(x*shade) for x in col))
dy,dx=np.gradient(terrain,1/(n-1))
light=np.clip((-.40*dx-.78*dy+1.0)/np.sqrt(1+(.74*dx)**2+(.74*dy)**2),-1,1)
tone=np.clip(.42*terrain+.32*(light+1),0,1)
stops=np.array([[52,96,89],[81,128,110],[126,159,126],[186,193,151],[223,212,167],[237,225,191]])
pixels=np.stack([np.interp(tone,np.linspace(0,1,len(stops)),stops[:,j]) for j in range(3)],axis=-1)
contour=np.maximum(0,1-np.abs((terrain/.041+.5)%1-.5)/.095)
pixels=pixels*(1-.24*contour[:,:,None]) + np.array([233,233,194])*.24*contour[:,:,None]
pixels+=rng.normal(0,2,(n,n,1))
colors=pixels.clip(0,255).astype('uint8'); mx,my=project(u,v,terrain)
points=np.stack((mx,my),axis=2).astype(int).tolist()
for j in range(n-1):
    for i in range(n-1):
        draw.polygon([tuple(points[j][i]),tuple(points[j][i+1]),tuple(points[j+1][i+1]),tuple(points[j+1][i])],fill=tuple(colors[j,i]))
im.save(OUT,'WEBP',quality=92,method=6)
print(f'{OUT.name}: {im.size}, {OUT.stat().st_size:,} bytes')
