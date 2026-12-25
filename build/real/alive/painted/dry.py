"""Asks every move for its joints a few times and draws nothing: finds slips in moves.py in seconds.

    python dry.py ME/me.json"""
import os,sys,time,traceback
os.environ['OPENBLAS_NUM_THREADS']='1';sys.dont_write_bytecode=True;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import build,numpy as np
t0=time.time();cast=build.open_cast(sys.argv[1]);print('open',round(time.time()-t0,1));bad=0
for n,(what,fn,num,*r) in cast.plan.items():
    try:
        A=cast.actor(build.painting(cast,what,r[2] or n=='drag'));cast.rope_row=r[2]
        for i in range(5):
            J,ex=fn(A,i/5);assert all(np.isfinite(np.asarray(v,float)).all() for v in J.values()),'not a number'
    except Exception as e:bad+=1;print(n,'->',repr(e)[:300]);tb=traceback.extract_tb(e.__traceback__)[-3:];print('   ',' | '.join(f'{Path_.filename.split("/")[-1].split(chr(92))[-1]}:{Path_.lineno} {Path_.line[:140]}' for Path_ in tb))
print(len(cast.plan),'rows',bad,'bad',round(time.time()-t0,1),'s')
