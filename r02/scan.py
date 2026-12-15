"""EV-01 R02: descriptive statistics only. Price inputs are integer mills."""
import sys,hashlib
from pathlib import Path
import numpy as np,pandas as pd,duckdb as db
from scipy.stats import binom
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r01'))
from study import first,polyfee,predict_cash,stamp
OUT=Path('results')
SOURCE={'wh':('03-27','05-25'),'estrada':('11-28 18:00','12-14'),'q12':('10-20','10-21'),'q188':('08-07 11:00','08-07 12:00'),'pred':('12-09','12-10'),'old':('03-30 05:10','04-10 20:45')}
def load(root,name):
 src='wh' if name=='old' else name
 g=pd.read_csv(root/('predict.csv' if name=='pred' else 'gamma.csv'))
 s,e=map(stamp,SOURCE[name])
 g=g[(g.t>=s)&(g.t<e)]
 if name=='wh':g=g[~g.t.between(stamp('03-30'),stamp('04-11')-1)]
 t=g.t.to_numpy();assert np.all(np.diff(t)>0)
 x=np.zeros((len(t),300,2,5),np.int32)
 for block in np.array_split(t,len(t)//1800+1):
  f=db.sql(f"select t,k,u,a,b,least(z,999999) z,n,stamp%1000 ms,stamp//1000-t real_k from '{root}/{src}.parquet' where t between {block.min()} and {block.max()}").df()
  f=f[f.t.isin(block)].copy()
  assert not f.duplicated(['t','k','u']).any() and (f.k==f.real_k).all() and f.k.between(0,299).all()
  assert f.z.notna().all()
  x[np.searchsorted(t,f.t),f.k,1-f.u.astype(int)]=f[['a','b','z','n','ms']].fillna(0).values
 a,b,z,n,ms=x.transpose(3,0,1,2)
 valid=(a>b)&(b>0)&(a<1000)&(z>0)
 conflict=valid.all(2)&((a.sum(2)<1000)|(b.sum(2)>1000))
 valid[conflict]=False
 ledger=[name,len(t),int(valid.any((1,2)).sum()),int(n.sum()),int((n==0).sum()),int(((n>0)&~valid).sum()),int(conflict.sum()),int(valid.sum()),int((valid&(a-b>20)).sum())]
 x[~valid]=0
 return g,x,ledger

def execute(a,z,c,y,rate,power,pred):
 r=c/100;p=a.astype(float)/1000
 request=int(500/(r+(0 if pred else .07*r*(1-r)))+1e-8)
 qty=np.minimum(request,z)*((a>0)&(a<=10*c))
 if pred:qty=qty*(qty*a>=100000)
 n=qty/100;cash=n*p;gross=n*y-cash
 if pred:
  net,fee=predict_cash(n,p,y,rate)
  meta=shares=net;current=np.full(len(n),np.nan)
 else:
  fee=polyfee(qty,a);net=gross-fee
  meta=gross-n*rate*(p*(1-p))**power
  current=gross-n*.05*p*(1-p)
  shares=gross-fee*y/np.where(p>0,p,1)
 assert np.all(cash+(0 if pred else fee)<=5.000005) and (net[qty==0]==0).all()
 return dict(fill=qty>0,partial=(qty>0)&(qty<request),qty=n,cash=cash,fee=fee,gross=gross,net=net,meta=meta,current=current,shares=shares,price=np.where(qty>0,p,np.nan))

def records(g,x,pred):
 t=g.t.values;y0=g.win.values;ix=np.arange(len(g))
 def bundle(i,k,s):
  a,b,z,n,ms=x[i,k,s].T
  return dict(t=t[i],k=k,u=1-s,y=np.where(s==0,y0[i],1-y0[i]),a=a,b=b,z=z,n=n,ms=ms)
 cols=[]
 for tick in range(14,300,30):
  a,b=x[:,tick,:,:2].transpose(2,0,1)
  score=np.where((a>0)&(a-b<=20),a+b,-1)
  s=score.argmax(1);i=ix[score.max(1)>0]
  cols.append(pd.DataFrame(bundle(i,np.full(len(i),tick),s[i])))
 fixed=pd.concat(cols,ignore_index=True)
 for lens,v in [('mid',(fixed.a+fixed.b)/2),('bid',fixed.b),('ask',fixed.a)]:
  yield lens,fixed.assign(c=(v//10).astype(int),q=v/1000).loc[v>=500].copy()
 del fixed
 rows=[]
 for c in range(50,100):
  h,k,s=first(x,c);i=ix[h];k=k[h];s=s[h]
  d=bundle(i,k,s)
  a,b,z,n,ms=x[i,k+2,s].T
  rate=g.rate.values[i];power=1 if pred else g.power.values[i]
  d.update(execute(a,z,c,d['y'],rate,power,pred))
  e=execute(x[i,k+1,s,0],x[i,k+1,s,2],c,d['y'],rate,power,pred)
  d.update(q=d['a']/1000,c=c,fast=e['net'],fastfills=e['fill'],arrival_n=n,arrival_ms=ms,arrival_width=a-b)
  rows.append(pd.DataFrame(d))
 f=pd.concat(rows,ignore_index=True);del rows
 for lens in ['touch','fill','tight_touch','tight_fill']:
  keep=np.ones(len(f),bool)
  if lens.startswith('tight'):keep &= f.a-f.b<=20
  if lens.endswith('fill'):
   keep &= f['fill']
   if lens.startswith('tight'):keep &= f.arrival_width<=20
  yield lens,f.loc[keep].copy()

def block_ids(days,size):
 ids=[];b=-1
 for j,d in enumerate(days):
  if not j or d!=days[j-1]+1 or used>=size:b+=1;used=0
  ids.append(b);used+=1
 return np.array(ids)
def frac(a,b):
 return np.divide(a,b,out=np.full_like(a,np.nan,dtype=float),where=b>0)
def holm(p):
 i=np.argsort(p);out=np.zeros(len(i))
 out[i]=np.minimum(1,np.maximum.accumulate(p[i]*np.arange(len(i),0,-1)))
 return out
def sign(v):
 n=(v!=0).sum(0);w=(v>0).sum(0)
 return holm(np.minimum(1,2*binom.cdf(np.minimum(w,n-w),n,.5)))
def boot(nums,den,days,size):
 group=block_ids(days,size);b=group.max()+1
 if b<2:return np.full((2,nums.shape[1]),np.nan)
 weights=np.random.default_rng(4131).multinomial(b,np.ones(b)/b,4000)[:,group].astype(float)
 y=frac(weights@nums,weights@den)
 present=np.zeros((b,den.shape[1]),bool)
 np.logical_or.at(present,group,den>0)
 keep=present.sum(0)>=2
 out=np.full((2,len(keep)),np.nan)
 if keep.any():out[:,keep]=np.nanquantile(y[:,keep],[.025,.975],axis=0)
 return out
def aggregate(name,lens,obs,t,one):
 f=obs.sort_values('k',kind='stable').drop_duplicates(['t','c']) if one else obs
 K=50 if one else 500
 col=(f.c-50 if one else f.c-50+f.bin_id*50).values
 assert not pd.DataFrame({'t':f.t.values,'col':col}).duplicated().any()
 days,ops=np.unique(t//86400,return_counts=True);j=np.searchsorted(days,f.t.values//86400)
 def mat(w=None):return np.bincount(j*K+col,weights=w,minlength=len(days)*K).reshape(len(days),K).astype(float)
 def total(w):return mat(w).sum(0)
 den=mat();N=den.sum(0);pay=mat(f.y);wins=total(f.y==1);W=frac(wins,N)
 q=frac(total(f.q),N);m=frac(pay.sum(0),N);res=mat(f.y-f.q)
 z=1.96;D=np.maximum(N,1)
 half=z*np.sqrt(W*(1-W)/D+z*z/(4*D**2))/(1+z*z/D)
 center=(W+z*z/2/D)/(1+z*z/D)
 rec=dict(source=name,lens=lens,cents=np.arange(K)%50+50,lo_sec=-1 if one else np.arange(K)//50*30,calendar=len(t),events=N,raw_rows=total(f.n),valid=N,active_days=(den>0).sum(0),low_n=N<30,coverage=N/len(t),up=total(f.u),down=N-total(f.u),wins=wins,losses=total(f.y==0),ties=total(f.y==.5),mean_quote=q,mean_bid=frac(total(f.b),1000*N),mean_ask=frac(total(f.a),1000*N),payment=m,win_rate=W,bias=m-q,brier=frac(total((f.y-f.q)**2),N),wilsonL=center-half,wilsonH=center+half,sign_holm=sign(res))
 rec['residual_rmse']=np.sqrt(rec['brier'])
 for size,prefix in [(1,'day'),(2,'pair')]:
  for x,v in [('pay',pay),('bias',res)]:
   rec[prefix+'_'+x+'L'],rec[prefix+'_'+x+'H']=boot(v,den,days,size)
 if lens in ['touch','tight_touch']:
  F=total(f['fill']);net=mat(f.net);allops=np.broadcast_to(ops[:,None],den.shape)
  rec.update(triggers=N,fills=F,miss=N-F,partial=total(f.partial),fill_ratio=frac(F,N),avg_price=frac(total(f.price.fillna(0)),F),avg_qty=frac(total(f.qty),F),avg_cost=frac(total(f.cash),F),total_fee=total(f.fee),gross_fill=frac(total(f.gross),F),net_fill=frac(total(f.net),F),net_trigger=frac(total(f.net),N),net_holm=sign(net),positive_days=(net>0).sum(0),negative_days=(net<0).sum(0),fast_fills=total(f.fastfills),arrival_raw=total(f.arrival_n))
  for x in ['gross','net','fast','meta','current','shares']:
   rec[x+'_event']=np.where(N>0,total(f[x])/len(t),np.nan)
  for size,prefix in [(1,'day'),(2,'pair')]:
   rec[prefix+'_netL'],rec[prefix+'_netH']=boot(net,allops*(N>0),days,size)
 if lens.endswith('fill'):
  rec['avg_price']=frac(total(f.price),N);rec['bias_paid']=m-rec['avg_price']
  rec['net_fill']=frac(total(f.net),N)
 d=pd.DataFrame(rec)
 d.loc[N==0,['sign_holm']+(['net_holm','total_fee'] if lens in ['touch','tight_touch'] else [])]=np.nan
 return d
def metric(y,p):
 p=np.clip(p,.001,.999)
 return np.mean((y-p)**2),np.mean(-y*np.log(p)-(1-y)*np.log1p(-p)),np.abs(np.bincount((10*p).astype(int),weights=y-p)).sum()/len(y)
def explore(name,lens,f,t,rows,daily,corr,bydate):
 days=np.unique(t//86400);f=f.copy();f['day']=f.t//86400
 f['res']=f.y-f.q
 for day,g in f.groupby('day'):
  daily.append([name,lens,str(pd.Timestamp(day*86400,unit='s').date()),len(g),g.t.nunique(),g.res.mean(),g.y.mean(),g.q.mean(),g.net.sum() if lens=='touch' else np.nan])
 if lens in ['mid','bid','ask']:
  w=f.pivot(index='t',columns='bin_id',values='res').reindex(columns=range(10))
  for j in range(9):
   pair=w[[j,j+1]].dropna()
   corr.append([name,lens,30*j,30*(j+1),len(pair),pair.iloc[:,0].corr(pair.iloc[:,1]) if len(pair)>=3 else np.nan])
 if len(days)<10:return
 edge=days[int(.6*len(days))]
 train=f[f.day<edge];test=f[f.day>=edge];u=test.copy()
 for cols,p in [(['c'],'r'),(['c','bin_id'],'rt')]:
  u=u.join(train.groupby(cols).y.mean().rename(p),on=cols)
 u=u.dropna(subset=['r','rt'])
 if u.empty:return
 assert train.t.max()<u.t.min()
 diff=(u.y-u.rt.clip(.001,.999))**2-(u.y-u.r.clip(.001,.999))**2
 denom=u.groupby('day').size();loss=diff.groupby(u.day).sum()
 for day,v in u.groupby('day'):
  bydate.append([name,lens,str(pd.Timestamp(day*86400,unit='s').date()),len(v),v.t.nunique(),*metric(v.y,v.r),*metric(v.y,v.rt),loss.loc[day]/len(v)])
 days2=days[days>=edge]
 def bounds(k):return boot(loss.reindex(days2,fill_value=0).values[:,None],denom.reindex(days2,fill_value=0).values[:,None],days2,k)[:,0]
 rows.append([name,lens,str(pd.Timestamp(edge*86400,unit='s').date()),len(test),len(u),u.t.nunique(),len(u)/len(test),*metric(u.y,u.r),*metric(u.y,u.rt),diff.mean(),*bounds(1),*bounds(2),len(loss),(loss<0).sum()])
def run(root):
 tables=[[],[]];qc=[];scores=[];daily=[];corr=[];bydate=[]
 for name in SOURCE:
  g,x,row=load(root,name);qc.append(row);print(row,flush=True)
  for lens,f in records(g,x,name=='pred'):
   f['bin_id']=(299-f.k)//30
   assert f.k.between(0,297).all() and f.bin_id.between(0,9).all()
   for one in (0,1):tables[one].append(aggregate(name,lens,f,g.t.values,one))
   explore(name,lens,f,g.t.values,scores,daily,corr,bydate)
  del x
 for i,fn in enumerate(['grid','curve']):
  df=pd.concat(tables[i],ignore_index=True)
  df['fee_basis']=np.where(df.lens.str.contains('fill|touch'),np.where(df.source=='pred','market_bps_shares','cash_007'),'none')
  df.to_csv(OUT/(fn+'.csv'),index=False,float_format='%.10g')
 for filename,rows,cols in [('scores_daily',bydate,'source lens day matched unique_events brier_r log_r ece_r brier_rt log_rt ece_rt diff'),('coverage',qc,'source events covered raw missing invalid conflict_seconds valid wide'),('daily',daily,'source lens day rows events bias pay quote sum_parameter_net'),('correlation',corr,'source lens first_sec second_sec shared_events correlation'),('scores',scores,'source lens split test_n matched unique_events coverage brier_r log_r ece_r brier_rt log_rt ece_rt diff dayL dayH pairL pairH days improved')]:
  pd.DataFrame(rows,columns=cols.split()).to_csv(OUT/(filename+'.csv'),index=False,float_format='%.10g')
if __name__=='__main__':run(Path(sys.argv[1]))
