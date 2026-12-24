"""Post-mix full episode audio. Usage: python3 mix.py cut.mp4 mix.wav 0 29.5 58.8 ..."""
import sys,subprocess,json
import numpy as np
from scipy import signal as s,ndimage as nd
from scipy.io import wavfile

src,dst,*starts=sys.argv[1:]
R=48000
rng=np.random.default_rng(311)
def db(v): return 20*np.log10(np.maximum(1e-7,v))
def amp(d): return 10**(d/20)
def rms(x): return np.sqrt(np.mean(x*x,dtype=np.float64))
def t(n): return np.arange(n,dtype='f')/R
def run(*a): return subprocess.check_output(a)
info=json.loads(run('ffprobe','-v','error','-show_entries','stream=codec_type,duration,start_time','-of','json',src))['streams']
v=next(i for i in info if i['codec_type']=='video')
a=next(i for i in info if i['codec_type']=='audio')
M=round(R*float(v['duration']))
edges=[round(R*float(i)) for i in starts]+[M]
assert edges[0]==0 and np.min(np.diff(edges))>0, 'Need increasing starts beginning at 0, no end time'
raw=run('ffmpeg','-v','error','-i',src,'-map','0:a:0','-ac','2','-ar',str(R),'-f','f32le','-')
x=np.frombuffer(raw,'<f4').reshape(-1,2)
offset=round(R*(float(a.get('start_time',0))-float(v.get('start_time',0))))
if abs(len(x)+offset-M)>R*.08: raise ValueError('Check source track durations before mixing')
y=np.zeros((M,2),'f')
n=min(M-max(offset,0),len(x)+min(offset,0))
y[max(offset,0):max(offset,0)+n]=x[max(-offset,0):max(-offset,0)+n]
del raw,x
def pair(z): return [round(float(db(rms(a))),1) for a in z]
def report(tag):
    for b in edges[1:-1]:
        print(tag,'join',round(b/R,3),'100ms RMS dBFS',pair([y[max(0,b-4800):b],y[b:b+4800]]))

report('in')
# Measure the louder sustained syllables rather than normalizing over quiet reactions.
k=np.array([[1.53512486,-2.69169619,1.19839281,1,-1.69065929,.73248077],
            [1,-2,1,1,-1.99004745,.99007225]],'f')
for i,(a,b) in enumerate(zip(edges,edges[1:])):
    n=(b-a)//9600
    if n<6: continue
    w=s.sosfilt(k,y[a:a+n*9600],axis=0)
    levels=db(np.sqrt((w*w).reshape(n,-1).mean(1)))+2.32
    loud=np.percentile(levels,84)
    gain=np.clip((-18.5-loud)*.84,-4,4)*np.clip((loud+38)/9,0,1)
    y[a:b]*=amp(gain)
    print('scene',i+1,'active',round(float(loud),1),'gain dB',round(float(gain),1))

def noise(n,band):
    z=rng.standard_normal((n+R//8,3),dtype='f')
    z=s.sosfilt(s.butter(2,band,'bandpass',fs=R,output='sos').astype('f'),z,axis=0)[R//8:]
    z=z[:,:1]+.73*z[:,1:]
    return z/rms(z)
# A single quiet stereo shoreline. Swell and foam move independently of scene cuts.
for a in range(0,M,12*R):
    n=min(12*R+R//2,M-a)
    u=t(n)+a/R
    swell=.48+.27*np.sin(.91*u+1.5*np.sin(.22*u))+.16*np.sin(.53*u+.56)+.08*np.cos(1.43*u)
    bed=noise(n,[85,530])*(.62+.64*swell[:,None])
    bed+=noise(n,[390,1720])*(.21+.51*swell[:,None]**2)
    bed+=noise(n,[1350,5300])*(.084+.23*swell[:,None]**3)
    # Equal-power overlap. No background gap at the synthesis block boundaries.
    edge=np.cos(np.pi*np.maximum(0,t(n)-12))
    if a: edge*=np.sin(np.pi*np.minimum(.5,t(n)))
    envelope=np.clip(np.minimum(u/.65,(M/R-u)/1.1),0,1)
    y[a:a+n]+=amp(-50)*(edge*np.sqrt(envelope))[:,None]*bed

# Rebuild diffuse (unintelligible) room tone from each side of a join.
# No time stretching, repeated words, or dipping the original dialogue.
def bridge(z,pre,post):
    z=z[:2*R].mean(1)
    h=2400
    if len(z)<h*3: return 0
    z=z[h//2:]
    Z=z[:len(z)//h*h].reshape(-1,h)
    lev=np.sqrt((Z*Z).mean(1))
    q=np.percentile(lev,28)
    if q<1e-5: return 0
    spec=np.abs(np.fft.rfft(Z[lev<=q]*np.hanning(h)))
    env=nd.gaussian_filter1d(np.median(spec,0),2.5)
    f=np.fft.rfftfreq(h,1/R)
    env*=np.minimum(1,f/105)**2/(1+(f/4600)**2)
    N=pre+post
    shape=np.interp(np.fft.rfftfreq(N,1/R),f,env)
    w=rng.standard_normal((N,3))
    w=np.fft.irfft(np.fft.rfft(w,axis=0)*shape[:,None],n=N,axis=0)
    w=w[:,:1]+.68*w[:,1:]
    # Rise under the outgoing scene, decay into the incoming one.
    fac=np.r_[np.sin(t(pre)*R/pre*np.pi/2)**2,np.cos(t(post)*R/post*np.pi/2)**2]
    return (w*fac[:,None]*(min(q*.76,amp(-35))/max(rms(w),1e-8))).astype('f')

for a,b,c in zip(edges,edges[1:],edges[2:]):
    pre=min(round(.37*R),(b-a)//2)
    post=min(round(1.36*R),(c-b)//2)
    l=bridge(y[a:b][::-1],pre,post)
    r=bridge(y[b:c],min(post,round(.37*R)),min((b-a)//2,round(.86*R)))
    y[b-pre:b+post]+=l
    if isinstance(r,np.ndarray):
        end=b+min(post,round(.37*R))
        y[end-len(r):end]+=r[::-1]

# Stereo linked peak safety, 10 ms lookahead with a smooth release. No shift.
p=np.maximum.reduceat(np.max(np.abs(y),axis=1),np.arange(0,M,48))
g=np.minimum(1,amp(-2.4)/np.maximum(nd.maximum_filter1d(p,85,origin=31),1e-6))
g=nd.uniform_filter1d(g,17)
for a in range(0,M,5*R):
    b=min(M,a+5*R)
    y[a:b]*=np.interp(np.arange(a,b)/48-.5,np.arange(len(g)),g)[:,None]
assert np.isfinite(y).all()
report('out')
print('s',M/R,'RMS dBFS',round(float(db(rms(y))),1),'peak dBFS',round(float(db(np.max(np.abs(y)))),2))
wavfile.write(dst,R,y)
