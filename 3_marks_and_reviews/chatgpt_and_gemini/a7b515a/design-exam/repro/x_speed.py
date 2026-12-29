import sys,time; from x_worlds import *
for n in (30,60,100,150,200):
    e={f'k{i}':(-1)**i*(15+i%40) for i in range(n)}; t=time.time(); c,w=world(list(e),add(e)(900.),1000.); a=time.time()-t; s=repair._summary(c,w); print(n,'loud',len(w.belief),'combinations',f'{a:.1f} s to weigh, {time.time()-t:.1f} s in all',flush=True)
