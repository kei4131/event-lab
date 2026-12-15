import numpy as np,pandas as pd,duckdb as db,sys
from pathlib import Path
from decimal import Decimal,ROUND_HALF_UP
out=Path('results')
bands=[[75,76,77],list(range(86,93))]
def ci(w,n):
 if n==0:return np.nan,np.nan
 z=1.96;p=w/n;a=1+z*z/n;m=(p+z*z/2/n)/a;h=z*np.sqrt(p*(1-p)/n+z*z/4/n**2)/a
 return m-h,m+h
def dayci(net,days,weight,adj=False):
 k,j=np.unique(days,return_inverse=True)
 if len(k)<2:return np.nan,np.nan
 b=np.random.default_rng(4131).multinomial(len(k),np.ones(len(k))/len(k),4000)
 numer=b@np.bincount(j,net);den=b@np.bincount(j,weight)
 tail=.0125 if adj else .025
 return np.quantile(numer[den>0]/den[den>0],[tail,1-tail]) if (den>0).any() else (np.nan,np.nan)
def polyfee(qty,px):
 # hundredths of a share, thousandths of a dollar, .07, five places
 return ((qty.astype('int64')*7*px*(1000-px)+50000)//100000)/100000
def predict_cash(n,p,y,rate):
 fee=n*np.minimum(p,1-p)*rate
 shares=n-fee/np.where(p>0,p,1)
 return shares*y-n*p,fee
def build(root,src,t):
 a=np.zeros((len(t),300,2,3),np.int32)
 file=root/(src+'.parquet')
 for block in np.array_split(t,1+len(t)//2000):
  f=db.sql(f"""select t,k,u,a,b,least(coalesce(z,0),999999) z from '{file}' where t between {block.min()} and {block.max()}""").df()
  f=f[f.t.isin(block)].fillna(0)
  assert not f.duplicated(['t','k','u']).any() and f.k.between(0,299).all()
  a[np.searchsorted(t,f.t),f.k,1-f.u.astype(int)]=f[['a','b','z']].values
 ask,bid,z=a.transpose(3,0,1,2)
 good=(ask>bid)&(bid>0)&(ask<1000)&(z>0)
 bad=good.all(2)&((ask.sum(2)<1000)|(bid.sum(2)>1000))
 good[bad]=False
 print(src,len(t),good.any((1,2)).sum(),good.sum(),bad.sum(),flush=True)
 a[~good]=0
 return a
def first(x,c):
 # Only observed nonempty books, earliest second then Up
 m=(x[:,:298,:,0]//10==c).reshape(len(x),-1)
 j=m.argmax(1)
 return m.any(1),j//2,j%2
def observe(x,c,delay):
 h,k,s=first(x,c);i=np.arange(len(x));j=k+delay
 a,b,z=x[i,j,s].T
 return h,k,s,a,b,z,h&(a>0)&(a<=10*c)
def stamp(s):return int(pd.Timestamp('2026-'+s,tz='UTC').timestamp())
def study(root):
 g=pd.read_csv(root/'gamma.csv')
 cohort={'pred':('12-09','12-10'),'q12':('10-20','10-21'),'q188':('08-07 11:00','08-07 12:00'),'estrada':('11-28 18:00','12-14'),'wh':('03-27','05-25')}
 rows=[];summary=[];daily=[]
 for source,(start,end) in cohort.items():
  pred=source=='pred'
  m=pd.read_csv(root/'predict.csv') if pred else g
  m=m[(m.t>=stamp(start))&(m.t<stamp(end))&~m.t.between(stamp('03-30'),stamp('04-11')-1)]
  t=m.t.values;days=t//86400;assert m.t.is_unique and m.t.is_monotonic_increasing
  x=build(root,source,t)
  samples={source:np.ones(len(t),bool)}
  if source=='wh':samples['later']=t>=stamp('04-11')
  for delay in [2,1]:
   for band in bands:
    netset=[];filled=[];wins=[];grossset=[];alt=[];shares=[];wides=[]
    for c in band:
     h,k,s,a,b,z,f=observe(x,c,delay)
     r=c/100;p=a/1000
     qty=np.minimum(z,int(500/(r+(0 if pred else .07)*r*(1-r))+1e-8))*f
     if pred:qty=qty*(qty*a>=100000)
     n=qty/100;f=n>0
     y=np.where(s==0,m.win.values,1-m.win.values);win=f&(y==1)
     gross=n*(y-p)
     if pred:
      net,fee=predict_cash(n,p,y,m.rate.values)
      other=share=net
     else:
      fee=polyfee(qty,a);net=gross-fee
      other=gross-n*m.rate.values*(p*(1-p))**m.power.values
      share=gross-fee*y/np.where(p>0,p,1)
     assert (n*p+(0 if pred else fee)<=5.000005).all() and (net[~f]==0).all()
     for name,v in samples.items():
      N=f[v].sum();W=win[v].sum()
      rows.append([name,delay,c,v.sum(),h[v].sum(),N,W,W/N if N else np.nan,*ci(W,N),fee[v].sum(),gross[v].sum(),net[v].sum(),net[v].sum()/N if N else np.nan,*dayci(net[v],days[v],f[v]),net[v].mean(),*dayci(net[v],days[v],np.ones(v.sum())),other[v].mean(),share[v].mean()])
     netset.append(net);filled.append(f);wins.append(win);grossset.append(gross);alt.append(other);shares.append(share)
     wides.append(net*((x[np.arange(len(x)),k,s,0]-x[np.arange(len(x)),k,s,1]<=20)&(a-b<=20)))
    score=np.mean(netset,axis=0);F=np.array(filled);W=np.array(wins)
    for name,v in samples.items():
     mean=lambda z:np.mean(np.array(z)[:,v])
     summary.append([name,delay,band[0],v.sum(),len(set(days[v])),F[:,v].any(0).sum(),F[:,v].sum(),mean(W)/mean(F) if mean(F)>0 else np.nan,mean(grossset),score[v].mean(),*dayci(score[v],days[v],np.ones(v.sum()),True),mean(alt),mean(shares),mean(wides),sum(q[v].sum()>0 for q in netset)])
     for day in np.unique(days[v]):
      u=(days==day)&v
      daily.append([name,delay,band[0],str(pd.Timestamp(day*86400,unit='s').date()),u.sum(),F[:,u].any(0).sum(),score[u].mean()])
 for data,cols,file in [(rows,'source delay cents events signals fills wins rate wilsonL wilsonH fee gross net per_fill fillL fillH per_event eventL eventH metadata_ev share_ev','levels'),(summary,'source delay lower events days unique_filled parameter_fills pooled_rate gross_ev ev L H metadata_ev share_ev narrow_ev positive','bands'),(daily,'source delay lower day events unique_filled ev','daily')]:
  pd.DataFrame(data,columns=cols.split()).to_csv(out/(file+'.csv'),index=False,float_format='%.10g')
if __name__=='__main__':study(Path(sys.argv[1]))
