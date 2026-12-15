"""Presence diagnostic only. No trade is used to decide whether to trigger."""
from study import *
def check(r):
 rows=[]
 for src in ['pred','estrada']:
  if src=='pred':
   g=pd.read_csv(r/'predict.csv')
   sql=f"select t,u,stamp//1000-t k,a from '{r}/predict_trades.parquet'"
  else:
   g=pd.read_csv(r/'gamma.csv');g=g[g.t>=stamp('11-28 18:00')]
   sql=f"""select right(slug,10)::bigint t,outcome='up' u,epoch_ms(recv::timestamptz)//1000-right(slug,10)::bigint k,round(price*1000)::int a from '{r}/235/data/trades/*/*.parquet' where coin='btc' and taker_side='buy'"""
  t=g.t.values;x=build(r,src,t);fills=[]
  for c in sum(bands,[]):
   h,k,s,a,b,z,f=observe(x,c,2)
   qty=np.minimum(z,int(500/(c/100+(0 if src=='pred' else .07)*(c/100)*(1-c/100))+1e-8))
   if src=='pred':f &= qty*a>=100000
   fills.append(pd.DataFrame(dict(t=t[f],u=s[f]==0,k=k[f]+2,a=a[f],c=c)))
  fills=pd.concat(fills);db.register('fills',fills)
  z=db.sql(f"select c,count(*) prints from fills semi join ({sql}) tr using(t,u,k,a) group by c").df()
  b=fills.groupby('c').size().rename('fills').reset_index().merge(z,how='left').fillna(0)
  b['source']=src;rows.append(b)
 pd.concat(rows).to_csv(out/'corroboration.csv',index=False)
if __name__=='__main__':check(Path(sys.argv[1]))
