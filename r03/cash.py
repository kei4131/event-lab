"""Integer hundredth shares, mill prices and five decimal cash. No trading interface."""
from core import *
def buy(budget,limit,ask,depth):
 unit=limit/1000
 req=np.floor(budget*100/np.where(unit>0,unit+.07*unit*(1-unit),1)+1e-8).astype('int64')
 # Fee rounding can push exact proportional budgets a few microdollars over.
 req-=((req*limit/1e5+polyfee(req,limit))>budget+1e-10)
 eligible=(req>=500)&(limit>0)
 qty=np.where(eligible&(ask<=limit)&(ask>0),np.minimum(req,depth),0)
 fee=polyfee(qty,ask)
 assert np.all(qty*ask/1e5+fee<=budget+1e-7)
 return req,eligible,qty,fee
def sale(q,bid,depth):
 n=np.where((q>=500)&(bid>0),np.minimum(q,depth),0)
 return n,polyfee(n,bid)
def tally(y,q,ask,cost,bid,sold,fee):
 assert np.all((q>=sold)&(sold>=0))
 return ((q-sold)*y/100+sold*bid/1e5-q*ask/1e5)-cost-fee
def ledger(name,g,x,mid,sizes,motion,terms,days):
 t=g.t.values;i=np.arange(len(t));a=mid[mid.k==44].set_index('t').reindex(t)
 side=1-a.u.fillna(1).astype(int).values;hit=a.q.notna().values
 limit=a.a.fillna(0).values.astype(int);y=a.y.fillna(0).values
 ask,_,depth,_,_=x[i,46,side].T
 req,eligible,q,fee=buy(5,limit,ask,depth)
 assert np.all((q==0)|hit);hold=q*y/100-q*ask/1e5-fee
 base=dict(t=t,signal=hit,up=1-side,limit=limit,ask=ask,depth=depth,y=y,qty=q,entryfee=fee,hold=hold)
 group=pd.cut(a.q,[.5,.6,.75,.9,1],right=False,labels=False).values
 # Movement relative to signal, including signals without execution.
 path=x[i,:,side,:2].astype(float);path[path[:,:,0]==0]=np.nan
 mids=path.mean(2)/1000
 for h in [0,30,150]:
  if h:
   k=48+h
   bid=x[i,k,side,1]
   keys=pd.MultiIndex.from_arrays([t,np.full(len(t),k),1-side])
   b=sizes.reindex(keys)
   ok=hit&(bid>0)
   assert np.all(b.stamp.values[ok]==((t[ok]+k)*1000+x[i[ok],k,side[ok],4]))
   size=b.sell.fillna(0).values.astype(int)
   sold,sf=sale(q,bid,size)
   net=tally(y,q,ask,fee,bid,sold,sf)
   base.update({v+str(h):w for v,w in dict(bid=bid,size=size,sold=sold,fee=sf,net=net).items()})
   for day in np.unique(t//86400):
    m=t//86400==day;days.append([name,'C'+str(h),day,(net-hold)[m].sum(),m.sum()])
   for band in range(4):
    ids=i[group==band];idx=ids[np.isfinite(mids[ids,k])]
    if not len(idx):continue
    v=mids[idx,44:k+1];delta=v[:,-1]-v[:,0]
    peak=np.fmax.accumulate(v,axis=1)
    dd=np.nanmax(peak-v,axis=1)
    motion.append([name,h,band,len(ids),len(idx),(delta>0).mean(),(delta<0).mean(),*np.quantile(delta,[.05,.5,.95]),dd.mean(),((np.nanmax(v,axis=1)>v[:,0])&(delta<0)).mean(),(path[idx,k,1]-path[idx,44,1]).mean()/1000,(path[idx,k,0]-path[idx,44,0]).mean()/1000])
  else:
   net=hold;sf=sold=bid=np.zeros(len(t))
  assert np.all(net>=-5.000001)
  gross=net+fee+sf
  after05=gross-.05*(q/100*ask/1000*(1-ask/1000)+sold/100*bid/1000*(1-bid/1000))
  n=q>0
  terms.append([name,h,len(t),sum(hit),sum(n),sum(n&(q<req)),sum(sold>0),sum((sold>0)&(sold<q)),sum(n&(q<500)),sum(n&(bid==0)) if h else np.nan,fee.sum(),sf.sum(),gross.mean(),after05.mean(),net.mean(),net.std(),sum(net<=-4),np.quantile(net[n],.05),net[n&(y==1)].mean(),net[n&(y==0)].mean(),y[sold>0].mean() if h and sum(sold>0) else np.nan,y[n&(sold==0)].mean() if h else np.nan])
 f=pd.DataFrame(base)
 f.loc[~hit,['up','y']]=np.nan
 save(f,'ledger_'+name)
def liquidity(name,x,liq):
 for k in range(14,300,30):
  a,b,z=x[:,k,:,:3].transpose(2,0,1)
  m=a>0
  liq.append([name,299-k,len(a),m.all(1).mean(),m.mean(),(a[m]-b[m]).mean()/1000,np.median(z[m])/100,(z[m]>=500).mean()])
