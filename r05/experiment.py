import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r04'))
from run import *
from sklearn.metrics import roc_auc_score
H=[1,2,5,10,30,60]
pairs=[(2,1),(5,2),(6,2),(7,2),(7,5),(7,6)]
scores=[];tests=[];daily=[];groups=[];states=[];choice=[];coverage=[];checks=[]
def matrix(x,g,a,px,winter):
 f=a.reset_index(drop=True)
 i=np.searchsorted(g.t,f.t);k=f.k.values;s=1-f.u.values
 z=x[i,k,s]
 q=f.q.values
 bid=z[:,1]/1000
 B=[bid,(q+bid)/2,q-bid,np.log1p(z[:,2]),1000-z[:,4]]
 hist=[]
 for lag in range(11):
  v=x[i,np.maximum(k-lag,0),s,:2]/1000
  bad=(k<lag)|(v[:,0]==0);v[bad]=np.nan;hist.append(v[:,0])
  if lag in [1,2,5,10]:B.extend([np.nan_to_num(q-v[:,0]),np.nan_to_num(bid-v[:,1]),bad])
 hist=np.array(hist);delta=np.diff(hist,axis=0)
 n=np.maximum(np.isfinite(delta).sum(0),1)
 B.extend([np.isfinite(hist).mean(0),np.sum(abs(delta)>0,axis=0)/n,np.sqrt(np.nansum(delta**2,axis=0)/n)])
 def ext(lag):
  d=design(f[['t','k','q','a','u']].assign(k=k-lag),px,winter).reindex(f.index)
  d.loc[k<lag,:]=np.nan
  return d[['r5','r30','r120','vol','short','dist','z','M2','known']].values
 E=ext(0)
 tr=f.t.values<np.unique(g.t//86400)[len(np.unique(g.t//86400))//2]*86400-3600
 print("external unavailable total, training",np.isnan(E[:,0]).sum(),np.isnan(E[tr,0]).sum(),flush=True)
 E=np.where(np.isfinite(E),E,np.nanmean(E[tr],axis=0))
 m=np.column_stack([f.u,299-k,q,*B,E])
 C=[0,1];Q=[2];b=list(range(2,m.shape[1]-9));X=list(range(-9,-3));S=[-3,-2,-1]
 return m,[[],C+Q,C+b,C+X,C+S,C+b+X,C+b+S,C+b+X+S],ext
def outcome(a,x,i,k,s,h,pred):
 v=x[i,k+h,s];ask=v[:,0];r=a.c.values/100
 req=np.floor(500/(r+(0 if pred else .07)*r*(1-r))+1e-8)
 qty=np.minimum(req,v[:,2])
 status=np.select([ask==0,ask>10*a.c.values,(qty*ask<100000 if pred else req<500),qty<req],['unknown','away','minimum','partial'],'full')
 return v,status,np.isin(status,['partial','full'])
def describe(src,h,a,v,status,fill):
 q=a.q.values;b=a.b.values/1000;u=v[:,0]/1000;w=v[:,1]/1000;ok=u>0
 dd=u-q;md=(dd+w-b)/2
 prev=a.prev.values
 frame=pd.DataFrame(dict(side=a.u,tau=(299-a.k)//30,band=np.digitize(q,[.60,.75,.90,.95]),narrow=a.a-a.b<=20,enough=a.z>=a.request,all='all'))
 for axis in frame:
  for key,idx in frame.groupby(axis).indices.items():
   j=idx[ok[idx]];p=j[np.isfinite(prev[j])];x=dd[j]
   if len(j)==0:continue
   corr=np.corrcoef(prev[p],dd[p])[0,1] if len(p)>2 and prev[p].std()*dd[p].std()>0 else np.nan
   rev=p[prev[p]!=0]
   groups.append([src,h,axis,key,len(idx),len(j),np.unique(a.t.values[j]).size,x.mean(),x.var(),abs(x).mean(),(x>0).mean(),(x<0).mean(),md[j].mean(),md[j].var(),(w-b)[j].mean(),(dd-w+b)[j].mean(),(v[j,2]-a.z.values[j]).mean()/100,corr,np.mean(dd[rev]*prev[rev]<0) if len(rev) else np.nan])
 for st in np.unique(status):
  j=status==st
  states.append([src,h,st,j.sum(),a.t[j].nunique(),a.y[j].mean(),q[j].mean(),u[j].mean() if st!='unknown' else np.nan])
def evaluate(src,h,target,a,y,train,test,m,cols,fill,status,ext):
 prob=target not in ['move','abs']
 ti=np.flatnonzero(train);j=np.flatnonzero(test)
 t=y[ti];v=y[j];day=a.t.values[j]//86400
 cell=(a.c.values*10+(299-a.k.values)//30).astype(int)
 mean=np.bincount(cell[ti],t,minlength=1000)/np.maximum(1,np.bincount(cell[ti],minlength=1000))
 cond=np.where(np.bincount(cell[ti],minlength=1000)[cell[j]]>0,mean[cell[j]],t.mean())
 preds={'avg':np.full(len(j),t.mean()),'M0':cond}
 if not prob:preds['flat']=np.zeros(len(j))
 base=m[ti];future=m[j];old={}
 for model in range(1,8):
  c=cols[model];reg=make_pipeline(StandardScaler(),Ridge(alpha=100)).fit(base[:,c],t)
  preds['M'+str(model)]=reg.predict(future[:,c])
  if h==2 and target in ['move','fill'] and model in (2,7):
   tree=ExtraTreesRegressor(n_estimators=32,max_depth=5,min_samples_leaf=20,random_state=4131,n_jobs=1)
   preds['tree'+str(model)]=tree.fit(base[:,c],t).predict(future[:,c])
   if model==7:
    for lag,mat in ext.items():
     d=future.copy();d[:,-9:]=np.where(np.isfinite(mat[j]),mat[j],base[:,-9:].mean(0))
     preds['lag'+str(lag)]=reg.predict(d[:,c])
 unique,ix=np.unique(day,return_inverse=True);den=np.bincount(ix)
 events=a.t.values[j];n_events=np.unique(events).size
 for label,p in preds.items():
  assert np.isfinite(p).all()
  clipped=np.mean((p<.001)|(p>.999)) if prob else np.nan
  if prob:p=p.clip(.001,.999)
  err=p-v;loss=err**2
  ll,ece=metric(v,p)[1:] if prob else (np.nan,np.nan)
  auc=roc_auc_score(v,p) if prob and v.min()!=v.max() else np.nan
  scores.append([src,h,target,label,len(j),n_events,len(unique),loss.mean(),abs(err).mean(),err.mean(),np.mean(np.sign(v)==np.sign(p)) if not prob else np.mean((p>=.5)==v),np.quantile(abs(err),.95),ll,ece,auc,clipped])
  total=np.bincount(ix,weights=loss);old[label]=total
  for day0,n,num in zip(unique,den,total):daily.append([src,h,target,label,day0,n,num])
  if h==2 and target in ('fill','move','y','obsfill'):
   for st in ['full','partial','away','minimum','unknown','filled','miss','recent','narrow']:
    mask={'recent':a.ms.values[j]>=500,'narrow':(a.a.values[j]-a.b.values[j])<=20,'filled':fill[j],'miss':~fill[j]}.get(st,status[j]==st)
    if mask.any():choice.append([src,target,label,st,mask.sum(),v[mask].mean(),p[mask].mean(),loss[mask].mean(),np.mean((p[mask]>=.5)!=v[mask]) if prob else np.nan])
 if target in ['fill','move']:
  for l,r in pairs:
   d=old['M'+str(l)]-old['M'+str(r)]
   tests.append([src,h,target,l,r,d.sum()/den.sum(),sum(d<0),len(d),*bounds(d,den,unique),max((d.sum()-d)/(den.sum()-den)),binomtest(sum(d<0),sum(d!=0)).pvalue if any(d!=0) else 1])
def panel(src,root,px):
 g,x,_=load(root,src)
 f=next(f for name,f in records(g,x,src=='pred') if name=='touch').reset_index(drop=True)
 dates=np.unique(g.t//86400);l,r=[dates[int(z*len(dates))]*86400 for z in (.5,.7)]
 if src!='pred':
  mat,cols,delays=matrix(x,g,f,px,src=='estrada')
  shifts={lag:delays(lag) for lag in [1,3]}
 for h in H:
  valid=f.k.values+h<=299
  a=f[valid].copy().reset_index(drop=True);k=a.k.values;s=1-a.u.values;i=np.searchsorted(g.t,a.t)
  assert not a.duplicated(['t','c']).any()
  v,status,fill=outcome(a,x,i,k,s,h,src=='pred')
  if h==2:assert np.array_equal(fill,a['fill'])
  ok=v[:,0]>0
  prev=x[i,np.maximum(0,k-h),s,0]
  a['prev']=np.where((prev>0)&(k>=h),a.q-prev/1000,np.nan)
  a['request']=np.floor(500/(a.c/100+(0 if src=='pred' else .07)*a.c/100*(1-a.c/100))+1e-8)
  describe(src,h,a,v,status,fill)
  tr=a.t.values<l-3600;te=a.t.values>=r
  for part,mask in [('all',np.ones(len(a),bool)),('test',te)]:
   if part=='test' and src=='pred':continue
   coverage.append([src,h,part,len(f)-len(a),mask.sum(),a.t[mask].nunique(),(a.t[mask]//86400).nunique(),sum(ok&mask),a.t[ok&mask].nunique(),1-ok[mask].mean(),fill[mask].mean(),fill[mask&ok].mean(),(a.a[mask]-a.b[mask]).mean()/1000])
  if src=='pred':continue
  assert a.t[tr].max()+3600<a.t[te].min()
  m=mat[valid]
  move=(v[:,0]-a.a.values)/1000
  targets={'fill':fill,'move':move}
  if h==2:targets.update(obsfill=fill,y=a.y.values,available=ok,update=move!=0,rise=move>0,abs=abs(move),conditional=a.y.values)
  for target,y in targets.items():
   mask=fill if target=='conditional' else ok if target in ['move','rise','abs','update','obsfill'] else np.ones(len(a),bool)
   evaluate(src,h,target,a,y.astype(float),tr&mask,te&mask,m,cols,fill,status,shifts if h==2 else {})
  print(src,h,flush=True)
def main(root,btc):
 px=read(btc/'spot.parquet').set_index('sec').sort_index()
 px['total']=px.px.cumsum();px['avg']=px.px.rolling(60).mean().where(px.index.to_series().diff(59)==59);px['rv']=np.sqrt(np.log(px.px).diff().pow(2).rolling(30).mean())
 for src in ['wh','estrada','pred']:panel(src,root,px)
 t=pd.DataFrame(tests,columns='source h target model ref delta improved days dayL dayH pairL pairH worst_loo p'.split())
 assert len(t)==144
 t['holm']=holm(t.p.values);save(t,'tests')
 for rows,name,fields in [(daily,'daily','source h target model day rows sum_loss'),(choice,'choice','source target model group rows actual forecast loss class_error'),(scores,'scores','source h target model rows events days mse mae bias accuracy p95abs logloss ece auc clip_rate'),(groups,'groups','source h axis group rows valid events ask var_ask abs_ask rise fall mid var_mid bid spread depth autocorr reverse'),(states,'states','source h state rows events payment signal arrival'),(coverage,'coverage','source h part excluded rows events days visible visible_events missing fill obsfill spread')]:table(rows,fields,name)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
