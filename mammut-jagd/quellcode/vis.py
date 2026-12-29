import json,numpy as np,OpenEXR,post,shots,sys
from multiprocessing import Pool
from scipy.ndimage import gaussian_filter1d
D='../out/final'
def one(a):
    k,f,c=a; p,t,l=c; F,R,U=post.cambasis(p,t); z=post.SUN@F
    if z<=.1: return 0.
    E=OpenEXR.File(f'{D}/{k}_{f:04d}.exr',separate_channels=True); m=[v.pixels for q in E.parts for n,v in q.channels.items() if 'Mist' in n][0].astype(float)*8000; H,W=m.shape; fp=W*l/36
    sx,sy=W/2+post.SUN@R/z*fp,H/2-post.SUN@U/z*fp; w=int(W*.02); off=max(-sx,sx-W,-sy,sy-H,0)/W
    x,y=int(np.clip(sx,0,W-1)),int(np.clip(sy,0,H-1)); v=(m[max(y-w,0):y+w,max(x-w,0):x+w]>7000).mean()
    return float(v*np.exp(-off*4))
if __name__=='__main__':
    with Pool(4) as P:
        for k in shots.ORDER:
            m=json.load(open(f'{D}/{k}.json')); v=np.array(P.map(one,[(k,f,m['cam'][f+1]) for f in range(m['N'])])); s=gaussian_filter1d(v,2.5,mode='nearest'); np.save(f'{D}/vis_{k}.npy',s); print(k,'raw max jump',np.abs(np.diff(v)).max().round(2),'smoothed',np.abs(np.diff(s)).max().round(2),'range',s.min().round(2),s.max().round(2))
