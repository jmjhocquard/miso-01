import sys,time; sys.path[:0]=['scripts/anim','scripts/build']
import puppet as P, numpy as np, clips
for n,m in clips.CLIPS.items():
    if len(sys.argv)>1 and n not in sys.argv[1:]: continue
    t=time.time()
    try: c=m(); out,rep=P.solve(c)
    except Exception as e: import traceback; print(n,'FAILED'); traceback.print_exc(limit=-3); continue
    ms=max([m[2] for m in rep['miss']] or [0]); rc=max([m[1] for m in rep['reach']] or [0]); print(f"{n:16s}{c.n:4d}  miss {ms:.3f} ({len(rep['miss'])})  ladle off {rc:.3f}  pushed {rep['push']:.3f}  {time.time()-t:.1f}s")
