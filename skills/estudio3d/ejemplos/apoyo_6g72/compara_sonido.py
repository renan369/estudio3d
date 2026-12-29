"""Compara el sonido del modelo con una grabación real: python compara_sonido.py grabacion.wav [libre]
Saca las vueltas de la grabación (tres explosiones por vuelta, por suma de armónicos y camino suave), el modelo hace las mismas
y se comparan los niveles por tercios de octava de 63 a 4000 Hz. Grabaciones: suthnr.com/garage/mods/exhaust (Stealth R/T sin turbo, micrófono a 1 m de la cola),
stealth-exhaust-stock.wav y, con «libre», stealth-exhaust-vr4-with-cat2.wav; pasarlas antes a 11025 Hz mono de 16 bits: ffmpeg -i x.wav -ac 1 -ar 11025 -c:a pcm_s16le y.wav"""
import json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from scipy.io import wavfile
def carga(f):
    r,x=wavfile.read(f); x=x.astype(float); x=x.mean(1) if x.ndim>1 else x; return r,x/(32768 if abs(x).max()>300 else 128)
def esp(x,r,t=.25,paso=.05):
    n=int(t*r); h=np.hanning(n); I=range(0,len(x)-n,int(paso*r)); return np.array([abs(np.fft.rfft(x[i:i+n]*h,4*r)) for i in I]),np.arange(4*r//2+1)/4,paso
def vueltas(x,r):
    S,q,paso=esp(x,r); L=np.log(S+S.mean()*.02); 
    m=np.array([np.convolve(l,np.ones(241)/241,'same') for l in L]); L=L-m
    F=np.geomspace(30,340,320); w=[1,1,1,.8,.7,.6,.5,.4]; C=np.zeros((len(L),len(F)))
    for k,p in enumerate(w,1): C+=p*L[:,np.clip(np.round(F*k*4).astype(int),0,L.shape[1]-1)]
    # los puntos medios entre armónicos deben estar bajos: evita la mitad del tono
    for k in(.5,1.5,2.5,3.5): C-=.6*L[:,np.round(F*k*4).astype(int)]
    n=len(F); d=abs(np.subtract.outer(range(n),range(n))); pen=.25*d; pen[d>22]=1e3
    A=C[0]; B=[]
    for c in C[1:]:
        M=A[None]-pen; B.append(M.argmax(1)); A=c+M.max(1)
    i=int(A.argmax()); P=[i]
    for b in B[::-1]: i=int(b[i]); P.append(i)
    return F[P[::-1]]*20,paso,C[range(len(C)),P[::-1]]
B=[31.5,40,50,63,80,100,125,160,200,250,315,400,500,630,800,1000,1250,1600,2000,2500,3150,4000]
def bandas(x,r):
    s=abs(np.fft.rfft(x*np.hanning(len(x))))**2; q=np.fft.rfftfreq(len(x),1/r); return np.array([10*np.log10(s[(q>=c*.89)&(q<c*1.122)].sum()+1e-9) for c in B])
if __name__ == '__main__':
    r, x = carga(sys.argv[1]); v, p, _ = vueltas(x, r); t = np.arange(len(v)) * p + .125
    with tempfile.TemporaryDirectory() as d:
        json.dump({'paso': p, 'rpm': v.tolist()}, open(d + '/rpm.json', 'w'))
        subprocess.run(['node', str(Path(__file__).with_name('imita_sonido.js')), d + '/rpm.json', d + '/m.wav', *sys.argv[2:3]], check=True)
        m = carga(d + '/m.wav')
    def media(r, x, a, z):
        n = int(.4 * r); L = [bandas(x[i:i + n], r) for i in range(0, len(x) - n, n // 2) if a < np.interp((i + n / 2) / r, t, v) < z]
        return np.mean([b - 10 * np.log10((10 ** (b / 10)).sum()) for b in L], 0)
    for a, z in ((740, 1000), (1100, 1900), (2000, 4000)):
        e = (media(*m, a, z) - media(r, x, a, z))[3:]; print(f'{a}-{z} vueltas: {np.sqrt((e ** 2).mean()):.1f} dB de diferencia media;', ' '.join(f'{b}:{k:+.0f}' for b, k in zip(B[3:], e)))
