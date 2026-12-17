"""Grain tests. A: grain fixed to the screen? median residual of two far-apart frame groups, correlated.
B: grain re-randomised per sample? residual of neighbour samples, correlated.
corr > 0.3 in A = a screen-fixed texture: extract it as an overlay layer. corr < 0.2 in B = animated grain: cannot be copied, name it."""
from common import *
def resid(n,k=7):
    g=cv2.cvtColor(frame(n),cv2.COLOR_BGR2GRAY).astype(np.float32); return g-cv2.GaussianBlur(g,(k,k),0)
def med(fs): return np.median(np.stack([resid(n) for n in fs]),0)
def corr(a,b,box=(100,100,400,400)):
    x0,y0,x1,y1=box; return round(float(np.corrcoef(a[y0:y1,x0:x1].ravel(),b[y0:y1,x0:x1].ravel())[0,1]),3)
if __name__=='__main__':
    import sys; g1=list(map(int,sys.argv[1].split(','))); g2=list(map(int,sys.argv[2].split(',')))
    print('A screen-fixed (split groups):',corr(med(g1),med(g2)),'| B neighbour samples:',corr(resid(g1[0]),resid(g1[1])))
