import sys,numpy as np,time,importlib
C=importlib.import_module(sys.argv[1]); t=time.time(); V,F,N,W=C.mesh(); print(time.time()-t,V.shape,V.min(0),V.max(0))
np.savez('../cache/%s_mesh.npz'%sys.argv[1],V=V,F=F,N=N,W=W)
