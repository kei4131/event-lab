"""Post-run exposure audit only, no model selection or new tests."""
from experiment import *
root,Q=map(Path,sys.argv[1:])
for src in ['wh','estrada']:
 g,x,_=load(root,src)
 a=next(z for label,z in records(g,x,False) if label=='touch')
 days=np.unique(g.t//86400)
 a=a[a.t>=days[int(len(days)*.7)]*86400].reset_index(drop=True)
 j=np.searchsorted(g.t,a.t)
 missing=x[j,a.k+2,1-a.u,0]==0
 last=np.where(x[:,:,:,0]>0,np.arange(300)[None,:,None],-1).max(1)
 print(src,'test, lag1/3 before start, no arrival, no same side later from arrival',len(a),sum(a.k<1),sum(a.k<3),sum(missing),sum(last[j,1-a.u]<a.k+2))
 if src=='estrada':
  print('known,negative,over 2s at decision',db.sql(f"""select count(age_ms),countif(age_ms<0),countif(age_ms+1000-ms>2000) from a join '{Q}/{src}.parquet' using(t,k,u)""").fetchall())
