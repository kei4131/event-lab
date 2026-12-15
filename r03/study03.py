from core import *
from cash import ledger,liquidity

def pairs(root,name,t,rows):
 src=root/(name+'.parquet')
 # Work before the R02 two-sided consistency mask. Pair on observed seconds only.
 for ids in np.array_split(t,6 if name=='wh' else 1):
  df=db.sql(f"""with b as (select t,k,u,a,b,z,stamp from '{src}' where t between {ids.min()} and {ids.max()} and t in (select * from unnest({ids.tolist()}))),
 c as (select x.t,x.k,abs(x.stamp-y.stamp) lagms,x.a+y.a asks,x.b+y.b bids,
 x.z>=500 and y.z>=500 as depth,
 x.a>x.b and x.b>0 and x.a<1000 and x.z>0 and y.a>y.b and y.b>0 and y.a<1000 and y.z>0 as valid,
 (x.a*(1000-x.a)+y.a*(1000-y.a))*.07/1000 as fee
 from b x join b y using(t,k) where x.u and not y.u)
 select t//86400 as day,valid,lagms<=100 as sync,depth,count(*) n,countif(asks<1000) cheap,countif(bids>1000) rich,countif(asks<1000 or bids>1000) conflict,
 countif(asks+fee<1000) after07,avg(asks)/1000 ask_sum,avg(bids)/1000 bid_sum,avg(lagms) ms
 from c group by all order by all""").df()
  df['source']=name
  rows.append(df)
def selection(name,g,x,touch,sel,days,cells):
 pred=name=='pred';idx=np.searchsorted(g.t,touch.t)
 for lag in [1,2]:
  a,b,z,n,_=x[idx,touch.k.values+lag,1-touch.u.values].T
  r=touch.c.values/100
  request=(500/(r+(0 if pred else .07)*r*(1-r))+1e-8).astype(int)
  qty=np.minimum(z,request)
  ok=(a>0)&(a<=touch.c.values*10)
  if pred:ok &= qty*a>=100000
  assert np.array_equal(ok,touch['fill' if lag==2 else 'fastfills'].values)
  f=pd.DataFrame(dict(day=touch.t.values//86400,t=touch.t.values,c=touch.c.values,
   narrow=(touch.a-touch.b).values<=20,enough=touch.z.values>=request,
   state=np.where(ok,'fill',np.where(a==0,'missing',np.where(a>10*touch.c.values,'away','minimum'))),
   y=touch.y.values,q=touch.q.values,arr=np.where(a>0,a/1000,np.nan),fill=ok))
  f['move']=f.arr-f.q
  for axes in [['state'],['narrow','enough','state']]:
   tab=f.groupby(axes,as_index=False).agg(n=('t','size'),events=('t','nunique'),price=('q','mean'),arrival=('arr','mean'),move=('move','mean'),payment=('y','mean'))
   tab['source']=name;tab['delay']=lag;sel.append(tab)
  for strata in [[],['narrow','enough']]:
   key=['day','c']+strata
   m=f.groupby(key+['fill']).y.agg(['sum','size']).unstack().fillna(0)
   n=m['size'];pay=m['sum']/n
   c=pd.DataFrame(dict(misses=n[False],fills=n[True],miss_y=pay[False],fill_y=pay[True]))
   c['delta']=c.fill_y-c.miss_y
   c['weight']=(c.misses+c.fills).where(c.delta.notna(),0)
   c=c.reset_index()
   if not strata and lag==2 and not pred:
    for day,b in c.groupby('day'):
     days.append([name,'E',day,(b.delta*b.weight).sum(),b.weight.sum()])
   u=c.assign(num=c.delta*c.weight).groupby(['c']+strata,as_index=False)[['num','weight','misses','fills']].sum()
   u['source']=name;u['delay']=lag;cells.append(u)

def common(g,x):
 # Always compare Up, never the direction with the higher retrospective payout.
 t=g.t.values;k=np.arange(14,300,30)
 a,b,z,n,ms=x[:,k,0,:].transpose(2,0,1)
 f=pd.DataFrame(dict(t=np.repeat(t,len(k)),k=np.tile(k,len(t)),ask=a.ravel()/1000,bid=b.ravel()/1000,ms=ms.ravel(),up=np.repeat(g.win.values,len(k))))
 return f[f.t.between(1796774400,1796860799)&(f.ask>0)&(f.ask-f.bid<=.02000001)]
def main(root,data,sizedir):
 btc={s:read(data/(s+'.parquet')).set_index('sec').sort_index() for s in ['spot','pm','pred']}
 sizes=read(sizedir/'*.parquet').set_index(['t','k','u'])
 assert sizes.index.is_unique
 scores=[];days=[];quality=[];motion=[];terms=[];liq=[];sel=[];cells=[];pairsout=[];cross={}
 for name in ['wh','estrada','pred']:
  g,x,a=load(root,name);print(a,flush=True)
  pairs(root,name,g.t.values,pairsout)
  it=records(g,x,name=='pred');lens,mid=next(it);assert lens=='mid'
  pricing(name,g,mid,btc,scores,days,quality)
  liquidity(name,x,liq)
  if name!='wh':cross[name]=common(g,x)
  if name!='pred':ledger(name,g,x,mid,sizes,motion,terms,days)
  for lens,f in it:
   if lens=='touch':
    selection(name,g,x,f,sel,days,cells);break
  del it,x,f
 a=cross['estrada'].merge(cross['pred'],on=['t','k'],suffixes=('_pm','_pf'),validate='1:1')
 a['sync']=(a.ms_pm-a.ms_pf).abs()<=100
 a['gap']=(a.ask_pm+a.bid_pm-a.ask_pf-a.bid_pf)/2
 a['abs_gap']=a.gap.abs();a['disagree']=a.up_pm!=a.up_pf
 save(a.groupby('sync',as_index=False).agg(n=('t','size'),events=('t','nunique'),diff=('gap','mean'),absdiff=('abs_gap','mean'),label_gap=('disagree','mean')),'cross')
 print('aligned labels',len(g),sum(g.win.values!=pd.read_csv(root/'gamma.csv').query('1796774400<=t<1796860800').win.values))
 save(pd.concat(sel),'selection');save(pd.concat(cells),'matched')
 save(pd.concat(pairsout),'pairs')
 table(scores,'source role stratum model rows events brier logloss ece gap abs_gap','scores')
 table(quality,'source role edge raw train test matched events sigma_median','support')
 table(motion,'source horizon band signals paired rise fall p05 p50 p95 drawdown reversal bid_move ask_move','motion')
 table(terms,'source horizon calendar signals filled partial_buy sold partial_sell small_position missing_bid buyfee sellfee gross after05 mean sd tail4 p05_fill winner loser sold_y residual_y','terms')
 table(liq,'source tau events both valid_side spread median_size enough5','liquidity')
 d=pd.DataFrame(days,columns='source test day num den'.split())
 save(d,'daily');inference(d)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
