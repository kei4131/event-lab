import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r03'))
from core import *
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.pipeline import make_pipeline
def var(h):
 return np.where(h>=60,h-40,h**3/10800)
def design(f,px,winter):
 f=f.copy().reset_index(drop=True)
 t=f.t.to_numpy();now=t+f.k.to_numpy()-1;h=299-f.k.to_numpy();sign=2*f.u.values-1
 def get(k,c='px'):return px[c].reindex(k).values
 cur=get(now);base=get(t-1);s=get(now,'sigma')
 f['day']=t//86400;f['tau']=h;f['vol']=s;f['short']=get(now,'rv')
 f['dist']=sign*np.log(cur/base);f['z']=f.dist/(s*np.sqrt(h));f['old']=ndtr(f.z)
 for k in [5,30,120]:f['r'+str(k)]=sign*np.log(cur/get(now-k))
 f['known']=np.maximum(59-h,0)/60 if winter else 0.
 if winter:
  n=np.maximum(59-h,0)
  mean=(get(now,'total')-get(now-n,'total')+(60-n)*cur)/60
  f['M2']=ndtr(sign*(mean-get(t-1,'avg'))/(cur*s*np.sqrt(var(h+1))))
 else:f['M2']=f.old
 f['M0']=f.q;f['ask']=f.a/1000
 return f.replace([np.inf,-np.inf],np.nan).dropna(subset=features+['old'])
features=['tau','vol','short','dist','z','r5','r30','r120','known','M2']
def fit(a,b,cols,y):
 return make_pipeline(StandardScaler(),Ridge(alpha=100)).fit(a[cols],y).predict(b[cols])
def bounds(v,n,d):
 out=[]
 for size in (1,2):
  ix=block_ids(d,size);k=max(ix)+1
  w=np.random.default_rng(4131).multinomial(k,np.ones(k)/k,2000)[:,ix]
  out.extend(np.quantile(w@v/(w@n),[.025,.975]))
 return out
def price(src,g,x,m,px,stats,tests):
 dates=np.unique(g.t//86400);l,r=[dates[int(len(dates)*z)]*86400 for z in (.5,.7)]
 f=design(m,px,src=='estrada')
 ix=np.searchsorted(g.t,f.t);a,b=x[ix,f.k-5,1-f.u,:2].T
 f['change']=np.where(a>0,f.q-(a+b)/2000,0);f['missing']=a==0;f['width']=f.a-f.b;f['depth']=np.log1p(m.reset_index(drop=True).loc[f.index,'z'])
 tr=f[f.t<l-3600];ca=f[(f.t>=l)&(f.t<r-3600)].copy();te=f[f.t>=r].copy()
 assert tr.t.max()+3600<ca.t.min() and ca.t.max()+3600<te.t.min()
 tree=ExtraTreesRegressor(n_estimators=32,max_depth=5,min_samples_leaf=20,random_state=4131).fit(tr[features],tr.y)
 for u in (ca,te):u['M3']=tree.predict(u[features])
 for cols,key in [(['c'],'emp'),(['c','tau'],'emp2')]:te=te.join(tr.groupby(cols).y.mean().rename(key),on=cols)
 for i,extra in [(1,[]),(4,['M2']),(5,['M3']),(6,['M2','M3']),(7,['M2','M3','width','depth','change','missing'])]:
  te['M'+str(i)]=te.q+fit(ca,te,['q']+extra,ca.y-ca.q)
 models=['M'+str(i) for i in range(8)]+['ask','old','emp','emp2']
 u=te.dropna(subset=models).copy()
 print(src,'edges',l,r,'train cal eligible test external common events',len(tr),len(ca),sum(m.t>=r),len(te),len(u),u.t.nunique(),flush=True)
 u[models]=u[models].clip(.001,.999)
 u['band']=pd.cut(u.q,[.5,.6,.75,.9,.95,.99,1],right=False).astype(str);u['high']=u.vol>tr.vol.median();u['all']='all'
 for axis in ['all','day','tau','band','high']:
  for key,v in u.groupby(axis):
   for model in models:
    stats.append([src,axis,key,model,len(v),v.t.nunique(),sum(v.y==0),*metric(v.y,v[model]),(v.y-v[model]).mean()])
 for ref in ['M0','M1']:
  for model in models[1:8] if ref=='M0' else models[4:8]:
   d=((u.y-u[model])**2-(u.y-u[ref])**2).groupby(u.day).agg(['sum','size'])
   v=d['sum'].values;n=d['size'].values
   tests.append([src,model,ref,len(d),sum(v<0),v.sum()/n.sum(),*bounds(v,n,d.index.values),binomtest(sum(v<0),sum(v!=0)).pvalue if sum(v!=0) else 1])
 save(u[['t','k','u','y']+models],'pred_'+src)
 return l,r
def selection(src,g,x,touch,px,l,r,res,byday):
 ix=np.searchsorted(g.t,touch.t)
 p=x[ix,touch.k+2,1-touch.u,0]/1000
 f=design(touch.assign(move=np.where(p>0,p-touch.q,np.nan)),px,src=='estrada')
 for target in ['y','fill','move']:
  v=f.dropna(subset=[target]);tr=v[v.t<l-3600];te=v[v.t>=r].copy()
  for key,cols in [('market',['q','tau']),('plus',['q']+features)]:
   pred=fit(tr,te,cols,tr[target].astype(float))
   te['p']=pred if target=='move' else pred.clip(.001,.999)
   for day,b in te.groupby('day'):
    byday.append([src,target,key,day,len(b),b.t.nunique(),((b[target].astype(float)-b.p)**2).mean()])
   for state,b in [('all',te),('fill',te[te['fill']]),('miss',te[~te['fill']])]:
    y=b[target].astype(float)
    res.append([src,target,key,state,len(b),b.t.nunique(),y.mean(),b.p.mean(),((y-b.p)**2).mean(),(y-b.p).mean()])
def stream(src,m,btc,px,rows):
 f=design(m[m.t.between(1796774400,1796860799)],px,src=='estrada')
 end=f.t.values+f.k.values+1
 def obs(key,when,exact=False):
  a=read(btc/(key+'.parquet')).set_index('sec')
  v=np.full(len(f),np.nan)
  for j in range(1 if exact else 5):
   b=a.reindex(when-j)
   ok=np.isnan(v)&(b.recv_ms.values<end*1000)&(b.recv_ms.values>=b.index.values*1000)
   v[ok]=b.px.values[ok]
  return v
 w=src=='estrada';key='pm' if w else 'pred'
 start=obs(key,f.t.values,True);cur=obs(key,end-1)
 f['stream']=ndtr((2*f.u-1)*np.log(cur/start)/(f.vol*np.sqrt(f.tau)))
 if w:
  # Ten fixed cross sections allow direct retrieval of all already published path seconds.
  a=read(btc/'instant.parquet').set_index('sec')
  def at(k):
   b=a.reindex(k);return np.where(b.recv_ms.values<end*1000,b.px.values,np.nan)
  spot=obs('instant',end-1);n=np.maximum(59-f.tau.values,0)
  past=sum(np.where(n>j,at(end-1-j),0.) for j in range(44))
  f['specified']=ndtr((2*f.u-1)*((past+(60-n)*spot)/60-start)/(spot*f.vol*np.sqrt(var(f.tau+1))))
 else:f['specified']=f.stream
 models=['M0','ask','old','M2','stream','specified']
 v=f.dropna(subset=models)
 for model in models:rows.append([src,model,len(f),len(v),v.t.nunique(),*metric(v.y,v[model])])
def main(root,btc):
 px=read(btc/'spot.parquet').set_index('sec').sort_index()
 px['total']=px.px.cumsum();px['avg']=px.px.rolling(60).mean().where(px.index.to_series().diff(59)==59)
 px['rv']=np.sqrt(np.log(px.px).diff().pow(2).rolling(30).mean())
 stats=[];tests=[];dyn=[];streams=[];byday=[]
 for src in ['wh','estrada','pred']:
  g,x,_=load(root,src);it=records(g,x,src=='pred');_,m=next(it)
  if src!='wh':stream(src,m,btc,px,streams)
  if src=='pred':break
  l,r=price(src,g,x,m,px,stats,tests)
  for k,touch in it:
   if k=='touch':selection(src,g,x,touch,px,l,r,dyn,byday);break
  del x,it,touch
 a=pd.DataFrame(tests,columns='source model ref days improved delta dayL dayH pairL pairH p'.split())
 a['holm']=holm(a.p.values);save(a,'tests')
 table(stats,'source axis key model rows events losses brier logloss ece bias','scores')
 table(dyn,'source target model state rows events actual predicted mse residual','selection')
 table(byday,'source target model day rows events mse','dynamic_days')
 table(streams,'source model eligible rows events brier logloss ece','streams')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
