from core import *
root=Path(sys.argv[1]);rows=[]
for name in ['wh','estrada']:
 g=pd.read_csv(root/'gamma.csv')
 if name=='wh':g=g[(g.t>=1774569600)&(g.t<1779667200)&~g.t.between(1774828800,1775865599)]
 else:g=g[g.t>=1795888800]
 assert len(g)==(13532 if name=='wh' else 4392)
 for block in np.array_split(g.t.values,12):
  a=db.sql(f"""select t,k,u,stamp,a,b,z from '{root}/{name}.parquet' where t between {block.min()} and {block.max()} and a>b and a<1000 and b>0 and z>0""").df()
  a=a[a.t.isin(block)]
  u=a[a.u].merge(a[~a.u],on=['t','k'],validate='1:1')
  diff=abs(u.stamp_x-u.stamp_y)
  cheap=u.a_x+u.a_y<1000;rich=u.b_x+u.b_y>1000
  fee=(u.a_x*(1000-u.a_x)+u.a_y*(1000-u.a_y))*.07/1000
  # Five paired shares, rounded per leg. No latency guarantee.
  after=((u.a_x+u.a_y)/1000*5+polyfee(np.full(len(u),500),u.a_x.values)+polyfee(np.full(len(u),500),u.a_y.values)<5-1e-10)&(u.z_x>=500)&(u.z_y>=500)
  key=u.t*1000+u.k
  for tag,ix in [('same',diff==0),('1-100',diff.between(1,100)),('over100',diff>100)]:
   rows.append([name,tag,sum(ix),sum(ix&cheap),sum(ix&rich),sum(ix&after),sum(ix&after&(key+1).isin(key[after])),sum(ix&after&(key+2).isin(key[after])),sum(ix&after&(key+1).isin(key[after])&(key+2).isin(key[after]))])
d=pd.DataFrame(rows,columns='source offset pairs cheap rich after5 next1 next2 all3'.split())
save(d.groupby(['source','offset'],as_index=False).sum(),'persistence')
# Actual latest public trade report received in the same decision second, not a fill confirmation.
p=root/'235/data/trades/*/*.parquet'
d=db.sql(f"""with tape as (select cast(split_part(slug,'-',4) as bigint) t,outcome='up' u,epoch_ms(recv::timestamptz) stamp,price,seq from '{p}' where coin='btc'),
 sec as (select t,u,stamp//1000-t k,arg_max(price,struct_pack(ms:=stamp,seq:=seq)) lastpx,count(*) prints from tape where stamp//1000-t in (44,78,198) group by all)
 select k,count(*) observed_seconds,sum(prints) messages,avg(lastpx) mean_trade,avg(b)/1000 mean_bid,avg(a)/1000 mean_ask,avg(abs(lastpx-(a+b)/2000)) abs_mid_gap,countif(lastpx<b/1000 or lastpx>a/1000) outside
 from sec join '{root}/estrada.parquet' using(t,k,u) where a>b and b>0 and a<1000 and z>0 group by k order by k""").df()
save(d,'trades')
