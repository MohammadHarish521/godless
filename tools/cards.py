from PIL import Image,ImageFont,ImageDraw
import subprocess as sp,math,numpy as np
from scipy import signal
from scipy.io import wavfile
W,H=1920,1080
X,Y=np.meshgrid(np.linspace(-1,1,W//2,dtype=np.float32),np.linspace(0,1,H//2,dtype=np.float32))
rng=np.random.default_rng(51)
paper=rng.normal(0,1.35,(540,960)).astype('f')
v=(1-X**2)*np.exp(-4*(Y-.56)**2)
base=np.array([4,12,19],dtype='f')+ (v[:,:,None]*np.array([4,18,21],dtype='f'))
def caption(draw,text,y,size,space,col,font='P052-Roman'):
    f=ImageFont.truetype('/usr/share/fonts/opentype/urw-base35/'+font+'.otf',size)
    advances=[f.getlength(c)+space for c in text]
    x=(W-sum(advances)+space)/2
    for c,w in zip(text,advances):
        draw.text((x,y),c,font=f,fill=col,anchor='ls')
        x+=w
def make(name,n):
    out=name=='endcard'
    rate=48000
    t=np.arange(rate*n//24)/rate
    snd=[]
    for side in [0,1]:
        wash=signal.sosfilt(signal.butter(2,[100,1250],fs=rate,btype='bandpass',output='sos'),rng.standard_normal(len(t)))
        a=wash/np.std(wash)*.006*(1+.4*np.sin(1.3*t))
        if not out:
            for i,b in enumerate([.22,.49,1.37]):
                s=np.maximum(0,t-b-.002*side)
                for f,d,l in [(242,6,.043),(618,4,.016),(1021,8,.01),(2037,18,.007)]:
                    a+=l*np.sin(2*np.pi*f*s*(1+.002*i))*np.exp(-d*s)*(1-np.exp(-s*1500))
        snd.append(a*np.clip(np.minimum(t/.15,(n/24-t)/.65),0,1))
    wavfile.write(name+'.wav',rate,np.array(snd,dtype='f').T)
    proc=sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-s','1920x1080','-framerate','24','-i','pipe:0','-i',name+'.wav','-c:v','libx264','-preset','fast','-crf','15','-pix_fmt','yuv420p','-threads','3','-c:a','aac','-b:a','256k',name+'.mp4'],stdin=sp.PIPE)
    for fr in range(n):
        tm=fr/24
        p=Y+.005*np.sin(14*X+tm*1.1+Y*50)+.002*np.cos(24*X-tm+Y*98)
        light=np.maximum(0,np.cos(148*p-tm*2+.3*np.sin(25*X)))**9
        band=np.exp(-((Y-.84)*7)**2)*(.52+.47*np.sin(13*X-tm))
        bg=(base+(band*light)[:,:,None]*np.array([12,36,36],dtype='f')+(paper+rng.normal(0,1.05,X.shape).astype('f'))[:,:,None])
        im=Image.fromarray(np.clip(bg,0,255).astype('uint8')).resize((W,H),Image.Resampling.BILINEAR)
        layer=Image.new('RGBA',im.size)
        dr=ImageDraw.Draw(layer)
        gold=(220,175,99,255)
        ivory=(255,240,213,255)
        if not out:
            caption(dr,"GODLESS",372,53,22,gold)
            caption(dr,title,592,121,1,ivory)
            for i,beat in enumerate([.22,.49,1.37]):
                if tm<beat:continue
                x,y=960+(i-1)*42,712
                r=5
                dr.ellipse((x-r,y-r,x+r,y+r),fill=gold)
                r=7+48*(tm-beat)
                dr.ellipse((x-r,y-r*.30,x+r,y+r*.30),outline=(*gold[:3],int(210*np.exp(-2.4*(tm-beat)))),width=2)
            dr.line((681,711,853,711),fill=gold,width=2)
            dr.line((1067,711,1239,711),fill=gold,width=2)
            caption(dr,episode,245,43,7,ivory,'NimbusRoman-Regular')
        else:
            caption(dr,"GODLESS",592,134,32,ivory)
            r=289+tm*4
            for off in [0,180]:
                dr.arc((960-r,540-r,960+r,540+r),off+23,off+157,fill=gold,width=3)
        f=min(1,tm/.32,(n-1-fr)/(.55*24))
        final=Image.blend(im,Image.alpha_composite(im.convert('RGBA'),layer).convert('RGB'),max(0,f))
        if out and fr>n-25:final=Image.blend(Image.new('RGB',im.size),final,(n-1-fr)/24)
        if fr==43:final.resize((840,472)).save(name+'.jpg',quality=95)
        proc.stdin.write(final.tobytes())
    proc.stdin.close()
    assert proc.wait()==0
if __name__ == '__main__':
    import sys
    from pathlib import Path
    if len(sys.argv) != 3:
        raise SystemExit('Usage: python3 cards.py 04 "No Clapper"')
    episode,title=sys.argv[1:]
    if any(Path(name+'.'+ext).exists() for name in ('opening','endcard') for ext in ('wav','mp4','jpg')):
        raise SystemExit('Choose an empty output directory.')
    make('opening',90)
    make('endcard',66)
