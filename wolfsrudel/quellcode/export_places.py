import json,sys,numpy as np,world
fo=lambda n,s,xr,yr,t:world.forest(n,s,xr,yr,t)
x0,x1,y0,y1=-22,16,-34,12;cx,cy=(x0+x1)/2,(y0+y1)/2
ok=lambda x,y:not abs((np.degrees(np.arctan2(y+32,x+18))-62+180)%360-180)<9
A=[p for p in fo(1500,1,(cx-240,cx+260),(cy-230,cy+230),.50) if max(abs(p[0]-cx)-19,abs(p[1]-cy)-23)>24 and ok(p[0],p[1])][:650]
B=[p for p in fo(1700,9,(-470,470),(-470,470),.52) if max(abs(p[0]-cx),abs(p[1]-cy))>235 and np.hypot(p[0],p[1])<470]
json.dump([[round(float(v),1 if i<2 else 2) for i,v in enumerate(p)] for p in A+B],open(sys.argv[1]+'/baeume.json','w'),separators=(',',':'));print(len(A),len(B))
