"""No leverage. The two budgets share identical event order and eligibility logic."""
from cash import *
def run(src,h,mode,stage,f,ids):
 n=ids.shape[1]
 w=np.full(n,50.);peak=w.copy();dd=np.zeros(n);ls=dd.copy();longest=dd.copy()
 fills=dd.copy();skip=dd.copy();gain=dd.copy();loss=dd.copy();top=dd.copy();bad=dd.copy()
 trace=[];no_cash=dd.copy();under_size=dd.copy()
 fixed=mode=='fixed'
 if f is not None:
  col=lambda k:f[k].fillna(0).values
  a,l,z,y=[col(k) for k in ['ask','limit','depth','y']]
  if h:bid,size=col('bid'+str(h)),col('size'+str(h))
 for j,ix in enumerate(ids):
  budget=np.minimum(w,5.) if fixed else .1*w
  if f is None:
   blocked=budget<5;no_cash+=blocked;v=np.where(blocked,0,budget*ix);used=~blocked
  else:
   valid=ix>=0
   req,eligible,q,fee=buy(budget,l[ix],a[ix],z[ix])
   blocked=valid&(l[ix]>0)&(~eligible | (fixed&(w<5)))
   no_cash+=valid&(l[ix]>0)&fixed&(w<5)
   under_size+=valid&(l[ix]>0)&~eligible
   q=np.where(valid&~blocked,q,0);fee=np.where(q>0,fee,0)
   b=bid[ix] if h else 0
   s,c=sale(q,b,size[ix]) if h else (0,0)
   v=tally(y[ix],q,a[ix],fee,b,s,c)
   used=q>0
   if stage=='actual' and fixed and w[0]>=5:
    assert abs(v[0]-f.at[j,'net'+str(h) if h else 'hold'])<1e-7
  w=np.round(w+v,8)
  assert min(w)>=-1e-7
  peak=np.maximum(peak,w);dd=np.maximum(dd,1-w/peak)
  ls=np.where(used,np.where(v<0,ls+1,0),ls);longest=np.maximum(longest,ls)
  skip+=blocked;fills+=used
  gain+=np.maximum(v,0);loss+=np.maximum(-v,0);top=np.maximum(top,v)
  bad+=np.where(v<=-4,-v,0)
  if stage=='actual':trace.append([src,h,mode,f.at[j,'t'],v[0],w[0],int(blocked[0])])
 assert np.allclose(w,50+gain-loss,atol=1e-6)
 ratio=lambda a,b:np.divide(a,b,out=np.full(n,np.nan),where=b>0)
 return dict(source=src,horizon=h,budget=mode,stage=stage,paths=n,mean=w.mean(),q05=np.quantile(w,.05),median=np.median(w),q95=np.quantile(w,.95),below_start=np.mean(w<50),ever_skip=np.mean(skip>0),ever_budget_floor=np.mean(no_cash>0),ever_under_size=np.mean(under_size>0),skip_mean=skip.mean(),zero=np.mean(w<=0),fills_mean=fills.mean(),dd_med=np.median(dd),dd95=np.quantile(dd,.95),streak50=np.median(longest),streak95=np.quantile(longest,.95),top_gain_fraction=np.nanmean(ratio(top,gain)),tail_loss_fraction=np.nanmean(ratio(bad,loss))),trace
def main():
 scenarios=[];paths=[]
 for src in ['wh','estrada']:
  f=pd.read_csv(out/('ledger_'+src+'.csv'))
  dates=[b.index.values for _,b in f.groupby(f.t//86400)]
  pad=np.full((len(dates),288),-1,int)
  for j,x in enumerate(dates):pad[j,:len(x)]=x
  order=np.random.default_rng(4131).integers(0,len(dates),(len(dates),1000))
  ids=pad[order].transpose(0,2,1).reshape(-1,1000)
  for h in [0,30,150]:
   for mode in ['fixed','fraction']:
    for stage,m in [('actual',np.arange(len(f))[:,None]),('day_boot',ids)]:
     row,trace=run(src,h,mode,stage,f,m);scenarios.append(row);paths.extend(trace)
  print(src,flush=True)
 save(scenarios,'risk')
 table(paths,'source horizon budget t net wealth skipped','paths')
 synthetic=np.where(np.random.default_rng(94131).random((300,1000))<.49,1,-1)
 save([run('iid49',0,mode,'synthetic',None,synthetic)[0] for mode in ['fixed','fraction']],'theory')
if __name__=='__main__':main()
