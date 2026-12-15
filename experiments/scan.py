from pathlib import Path
import json,sys,math
import numpy as np,pandas as pd,duckdb
cfg=json.load(open('research/freeze.json'))
R=np.arange(50,100)/100
out=Path('reports')
def load(root):
 g=pd.read_csv(root/'labels.csv');g=g[(g.t>=cfg['first'])&(g.t<cfg['end_exclusive'])]
 assert g.t.is_unique and g.t.is_monotonic_increasing
 s=duckdb.sql(f"select * from '{root}/seconds.parquet' where t<{cfg['end_exclusive']}").df()
 assert not s.duplicated(['t','k','u']).any() and s.ok.all()
 x=np.zeros((len(g),300,2,3),dtype=np.int32)
 i=np.searchsorted(g.t.values,s.t);assert (g.t.values[i]==s.t).all()
 x[i,s.k,1-s.u.astype(int)]=s[['a','b','z']].values
 a,b,z=x.transpose(3,0,1,2)
 good=(a<1000)&(a>b)&(b>0)&(z>0)
 bad=good.all(2)&((a.sum(2)<1000)|(b.sum(2)>1000))
 good[bad]=False
 print('all, conflicting seconds, valid sides, valid events, median valid seconds, both sides observed',len(g),bad.sum(),good.sum((0,1)),good.any((1,2)).sum(),np.median(good.any(2).sum(1)),good.any(1).all(1).sum())
 a[~good]=0
 return g,x
def replay(x,mode,delay):
 # Per event: vectorize all limits. Outcome is absent from this function.
 cents=np.arange(50,100);r=cents*10
 qty=np.floor(500/(R+(cfg['fee'] if mode=='B' else 0)*R*(1-R))+1e-9).astype(int)
 assert qty.min()>=500
 k=np.arange(300)
 for a,b,z in x.transpose(0,3,1,2):
  if mode=='A':
   side=np.zeros(50,int);at=side.copy();signal=np.ones(50,bool)
  else:
   bins=a[:298].ravel()//10
   first=np.full(101,600)
   np.minimum.at(first,bins,np.arange(len(bins)))
   j=first[cents];signal=j<600;side=j%2;at=np.minimum(299,j//2+delay)
  ask=a[at,side]
  if mode=='B':
   placed=signal
   fill=signal&(ask>0)&(ask<=r)
   price=ask/1000;idx=at
  else:
   placed=signal&(ask>r)
   book=a.T[side]
   hit=(book>0)&(book<=r[:,None]-(1 if delay==1 else 10))&(k>at[:,None])
   fill=placed&hit.any(1);idx=hit.argmax(1);price=R
  size=np.minimum(qty,z[idx,side]//delay)*fill
  yield np.stack([signal,placed,side,price,size/100,(size>0)&(size<qty)])
def cash(p,n,win,fee):
 cost=n*p
 fees=np.round(cost*fee*(1-p),5)
 gross=n*win-cost
 assert (cost+fees<=5.000005).all()
 return cost,fees,gross,gross-fees
def ci(w,n):
 z=1.959964
 if not n:return np.nan,np.nan
 p=w/n;m=(p+z*z/(2*n))/(1+z*z/n);h=z*np.sqrt((p*(1-p)+z*z/(4*n))/n)/(1+z*z/n)
 return m-h,m+h
def sign(x):
 n=np.count_nonzero(x);w=(x>0).sum()
 return sum(math.comb(n,j) for j in range(w,n+1))/2**n
def stats(d,days,mode,delay,phase,fee,rows):
 sig,post,side,p,n,part,win=d
 cost,fees,gross,net=cash(p,n,win,fee)
 fill=n>0
 dates,idx=np.unique(days,return_inverse=True)
 count=np.eye(len(dates))[idx].T
 byday=count@net;tr=count@fill;op=count.sum(1)
 weights=np.random.default_rng(cfg['seed']).multinomial(len(dates),np.ones(len(dates))/len(dates),cfg['bootstrap'])
 boot=weights@byday;den=weights@tr
 lo,hi=np.quantile(boot/(weights@op)[:,None],[.025,.975],axis=0)
 for j,r in enumerate(R):
  f=fill[:,j];v=net[:,j];y=v[f];N=len(y);w=int(win[f,j].sum());W,H=ci(w,N)
  L,H2=np.quantile(boot[den[:,j]>0,j]/den[den[:,j]>0,j], [.025,.975]) if N else (np.nan,np.nan)
  eq=np.r_[0,v.cumsum()];streak=np.diff(np.r_[-1,np.where(y>=0)[0],N]).max()-1
  def avg(a):return np.mean(a) if len(a) else np.nan
  def div(a,b):return a/b if b else np.nan
  paid=cost[:,j].sum();s=int(sig[:,j].sum());orders=int(post[:,j].sum())
  rows.append([mode,delay,phase,fee,r,5/r,avg(p[f,j]),avg(cost[f,j]),r,len(v),s,orders,N,N/len(v),div(N,s),div(N,orders),w,N-w,s-N,len(v)-s,part[:,j].sum(),div(w,N),div(w,N)-r,avg(y[y>0]),avg(y[y<0]),avg(gross[f,j]),avg(y),v.mean(),div(v.sum(),paid+fees[:,j].sum()),v.sum(),fees[:,j].sum(),0,y.std(ddof=1) if N>1 else np.nan,streak,(np.maximum.accumulate(eq)-eq).max(),W,H,L,H2,lo[j],hi[j],min(1,50*sign(byday[:,j]/op)),len(dates),max(count@(v<0)),byday[:,j].min()])
 return byday/op[:,None]
def intervals(dev,val,test,testdays):
 pos=dev.mean(0)>0
 runs=np.where(np.diff(np.r_[False,pos,False]))[0].reshape(-1,2)
 cand=[]
 for i,j in runs:
  if j-i>=3:cand.append([R[i],R[j-1],dev[:,i:j].mean(),val[:,i:j].mean(),i,j])
 locked=[x[:4] for x in cand if x[3]>0]
 (out/'locked.json').write_text(json.dumps(locked))
 res=[]
 for l,h,d,v,i,j in cand:
  t=np.array([test[testdays==day,i:j].mean() for day in np.unique(testdays)]) if v>0 else None
  res.append([l,h,d,v,test[:,i:j].mean() if v>0 else None,min(1,len(locked)*sign(t)) if v>0 else None])
 pd.DataFrame(res,columns='from to dev val test adjusted_p'.split()).to_csv(out/'intervals.csv',index=False)
def main(root):
 g,x=load(root);days=pd.to_datetime(g.t,unit='s').values.astype('datetime64[D]')
 V,T=map(np.datetime64,[cfg['validation'],cfg['holdout']])
 split={'dev':days<V,'val':(days>=V)&(days<T),'test':days>=T,'all':days==days}
 rows=[];curves={};daily=[]
 for mode in 'BAC':
  for delay in cfg['delays']:
   d=np.stack(list(replay(x,mode,delay)),axis=1)
   win=(g.win.values[:,None]==1-d[2])
   d=np.concatenate([d,win[None]])
   fee=cfg['fee'] if mode=='B' else 0
   net=cash(d[3],d[4],win,fee)[-1]
   if mode=='B' and delay==1:
    intervals(net[split['dev']],net[split['val']],net[split['test']],days[split['test']])
   for phase,m in split.items():
    stats(d[:,m],days[m],mode,delay,phase,fee,rows)
   if mode=='B':
    for f in cfg['cost_scenarios'][:-1]:stats(d,days,mode,delay,'all',f,rows)
   curves[mode+str(delay)]=net.cumsum(0).round(7)
   for day in np.unique(days):
    m=days==day
    for j,r in enumerate(R):daily.append([mode,delay,day,r,m.sum(),(d[4,m,j]>0).sum(),(net[m,j]<0).sum(),net[m,j].sum()])
   if mode=='B' and delay==1:
    pd.DataFrame(net,columns=R).corr().to_csv(out/'correlation.csv',float_format='%.5f')
 cols='mode delay phase fee_rate limit target avg_price avg_stake break_even events signals submitted fills q fill_signal fill_order wins losses cancelled_or_missed no_signal partial win_rate gap avg_gain avg_loss gross_ev net_ev order_ev roi total fees other_cost sd loss_run drawdown win_lo win_hi ev_lo ev_hi order_lo order_hi sign_p50 days max_day_losses worst_day'
 pd.DataFrame(rows,columns=cols.split()).to_csv(out/'scan.csv',index=False,float_format='%.10g')
 pd.DataFrame(daily,columns='mode delay day limit events fills losses net'.split()).to_csv(out/'daily.csv',index=False,float_format='%.10g')
 np.savez_compressed(out/'equity.npz',t=g.t.values,**curves)
 a=np.arange(501,1001);r=np.minimum(99,50000//a)/100
 pd.DataFrame(dict(target=a/100,limit=r,implied=5/r)).to_csv(out/'mapping.csv',index=False)
if __name__=='__main__':main(Path(sys.argv[1]))
