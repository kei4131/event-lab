import sys
from pathlib import Path
import numpy as np,pandas as pd,duckdb as db
from scipy.special import ndtr
from scipy.stats import binomtest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r02'))
from scan import load,records,holm,metric,block_ids,execute,polyfee
out=Path('results')
def save(df,name):
 pd.DataFrame(df).to_csv(out/(name+'.csv'),index=False,float_format='%.10g')
def read(p):
 return db.sql(f"select * from '{p}'").df()
def fitted(f,train,test):
 a=f.loc[train];b=f.loc[test].copy()
 assert a.t.max()+300<=b.t.min()
 for cols,key in [(['c'],'one'),(['c','tau'],'two')]:
  b=b.join(a.groupby(cols).y.mean().rename(key),on=cols)
 return b
def pricing(name,g,mid,btc,scores,days,quality):
 f=mid.copy().reset_index(drop=True);f['mid']=f.q;f['ask']=f.a/1000
 f['tau']=299-f.k;f['day']=f.t//86400
 spot=btc['spot'];now=f.t+f.k+1
 start=spot.px.reindex(f.t-1).values
 s=spot.reindex(now-2)
 f['sigma']=s.sigma.values
 def theory(x0,x1):
  z=np.log(x1/x0)/(f.sigma.where(f.sigma>0)*np.sqrt(f.tau))
  return ndtr(z*(2*f.u-1))
 f['normal']=theory(start,s.px.values)
 f['feed']=np.nan
 if name!='wh':
  q=btc['pred' if name=='pred' else 'pm']
  src0=q.reindex(f.t);b=src0.px.where(src0.recv_ms.values<now.values*1000).values
  v=np.full(len(f),np.nan)
  for lag in range(1,6):
   a=q.reindex(now-lag)
   use=np.isnan(v)&(a.recv_ms.values<now.values*1000)&(a.recv_ms.values>=a.index.values*1000)
   v[use]=a.px.values[use]
  f['feed']=theory(b,v)
 if name=='pred':
  edge=g.t.values[int(.6*len(g))]
  train=f.t<edge;test=f.t>=edge+3600
 else:
  dates=np.unique(g.t//86400);edge=dates[int(.6*len(dates))]*86400
  train=f.t<edge-3600;test=f.t>=edge
 cutoff=f.sigma[train].median()
 z=fitted(f,train,test)
 for role in (['proxy'] if name=='wh' else ['proxy','published']):
  models=['mid','ask','one','two','normal']
  u=z
  if role=='published':
   models.append('feed');u=u[u.t.between(1796774400,1796860799)]
  h=u.dropna(subset=models)
  quality.append([name,role,edge,len(f),sum(train),len(u),len(h),h.t.nunique(),cutoff])
  for key,b in [('all',h),*[(str(i)+'s',k) for i,k in h.groupby('tau')],('low',h[h.sigma<=cutoff]),('high',h[h.sigma>cutoff])]:
   if b.empty:continue
   for model in models:
    scores.append([name,role,key,model,len(b),b.t.nunique(),*metric(b.y,b[model]),(b[model]-b.mid).mean(),(b[model]-b.mid).abs().mean()])
  if role=='proxy' and name!='pred':
   diff=(h.normal.clip(.001,.999)-h.y)**2-(h.mid.clip(.001,.999)-h.y)**2
   for day,x in diff.groupby(h.day):days.append([name,'B',day,x.sum(),len(x)])
def inference(d):
 rows=[]
 for (source,test),f in d.groupby(['source','test']):
  f=f.sort_values('day');v=f.num.values;den=f.den.values
  assert f.day.is_unique
  pos=sum(v>0);neg=sum(v<0)
  p=binomtest(pos,pos+neg).pvalue if pos+neg else 1
  row=[source,test,len(v),pos,neg,v.sum()/den.sum(),p]
  for n in [1,2]:
   ix=block_ids(f.day.values,n);k=ix.max()+1
   w=np.random.default_rng(4131).multinomial(k,np.ones(k)/k,2000)[:,ix]
   row.extend(np.quantile((w@v)/(w@den),[.025,.975]))
  rows.append(row)
 a=pd.DataFrame(rows,columns='source test days pos neg estimate p dayL dayH pairL pairH'.split())
 assert len(a)==8
 a['holm']=holm(a.p.values);save(a,'inference')
def table(rows,cols,name):save(pd.DataFrame(rows,columns=cols.split()),name)
