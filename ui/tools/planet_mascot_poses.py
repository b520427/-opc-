"""Extract standalone poses from the supplied 4×3 mascot model sheet, not a UI screenshot."""
from pathlib import Path
from hashlib import sha256
import json

import cv2
import numpy as np
from PIL import Image, ImageDraw


UI = Path(__file__).resolve().parents[1]
MASTER = UI/'assets/planet/mascot-actions.png'
OUT = UI/'assets/planet/poses'
REVIEW = UI/'previews/planet-polish-r5/mascot'
# Coordinates are zero-indexed in the user's own pose sheet.
POSES = {'guide':(0,1,'侧身伸臂指路'), 'wave':(0,0,'站立抬爪招呼'),
         'listen':(1,0,'托腮歪头等回应'), 'cheer':(1,3,'闭眼举爪跃起')}


def extract(source, row, col):
    source=source.crop((col*960,row*1280,(col+1)*960,(row+1)*1280))
    rgb=np.array(source.resize((480,640),Image.Resampling.LANCZOS))
    # Estimate the sheet's pale, uneven backdrop per scanline using the
    # two clear margins. Luminance-only masking also cuts out the pale scarf.
    arr=rgb.astype(np.float32)
    y,x=np.mgrid[:rgb.shape[0],:rgb.shape[1]]
    k=x[:,:,None]/(rgb.shape[1]-1)
    left=np.median(arr[:,2:12],axis=1)[:,None,:]
    right=np.median(arr[:,-12:-2],axis=1)[:,None,:]
    bg=cv2.GaussianBlur((left*(1-k)+right*k).astype(np.float32),(0,0),4)
    distance=np.linalg.norm(arr-bg,axis=2)
    mask=cv2.morphologyEx((distance>7).astype(np.uint8),cv2.MORPH_CLOSE,
                          cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
    contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    matte=np.zeros_like(mask)
    for contour in contours:
        if cv2.contourArea(contour)>70:cv2.drawContours(matte,[contour],-1,255,-1)
    # Keep the original contact shadow rather than a pale opaque slab. Only
    # low-chroma darkening beneath the torso is used for this alpha estimate.
    shade=(bg-arr).mean(axis=2)
    floor=(y>.85*rgb.shape[0])&(np.ptp(bg-arr,axis=2)<18)&(shade>0)&(matte>0)
    rgb[floor]=np.array([93,103,137],dtype=np.uint8)
    matte[floor]=np.clip(shade[floor]*255/144,0,255).astype(np.uint8)
    matte=cv2.GaussianBlur(matte,(3,3),.48)
    im=Image.fromarray(rgb).convert('RGBA'); im.putalpha(Image.fromarray(matte))
    im=im.crop(im.getbbox())
    im.thumbnail((480,512),Image.Resampling.LANCZOS)
    padded=Image.new('RGBA',(im.width+12,im.height+12))
    padded.paste(im,(6,6))
    return padded


def main():
    OUT.mkdir(parents=True,exist_ok=True);REVIEW.mkdir(parents=True,exist_ok=True)
    comparison=Image.new('RGB',(640,310),'#e3edf8')
    rows={}
    with Image.open(MASTER) as source:
        assert source.size==(3840,3840)
        for i,(name,(r,c,meaning)) in enumerate(POSES.items()):
            art=extract(source,r,c)
            path=OUT/(name+'.webp');art.save(path,quality=94,method=6,alpha_quality=100)
            rows[name]={'source_cell':[r+1,c+1],'action':meaning,'size':art.size,'sha256':sha256(path.read_bytes()).hexdigest()}
            sample=art.copy();sample.thumbnail((152,211),Image.Resampling.LANCZOS)
            comparison.paste(sample,(i*160+(160-sample.width)//2,213-sample.height),sample)
            small=art.copy();small.thumbnail((54,64),Image.Resampling.LANCZOS);comparison.paste(small,(i*160+(160-small.width)//2,286-small.height),small)
            ImageDraw.Draw(comparison).text((i*160+8,290),name,fill='#203956')
    (REVIEW/'source.json').write_text(json.dumps({'source':'ui/assets/planet/mascot-actions.png',
       'source_sha256':sha256(MASTER.read_bytes()).hexdigest(),'poses':rows},ensure_ascii=False,indent=2),'utf8')
    comparison.save(REVIEW/'pose-review.png')


if __name__=='__main__':
    main()
