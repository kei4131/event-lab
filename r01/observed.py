from study import *
def observed(root,old):
 g=pd.read_csv(old/'labels.csv');g=g[g.t<1775853900];t=g.t.values
 x=build(old,'seconds',t)
 w=build(root,'wh',t)
 f=db.sql(f"from '{root}/cross.parquet'").df()
 match=np.zeros(x.shape[:3],bool)
 match[np.searchsorted(t,f.t),f.k,1-f.u.astype(int)]=f.matched
 rows=[];ii=np.arange(len(t))
 ref=pd.read_csv('../reports/scan.csv')
 for src,book in [('original',x),('parallel',w)]:
  for mode in 'ABC':
   for c in range(50,100):
    h,k,s=first(book,c)
    if mode=='A':h[:]=True;k[:]=0;s[:]=0
    r=c/100;qty=int(500/(r+(.07*r*(1-r) if mode=='B' else 0))+1e-8)
    ask,bid,_=book[ii,k,s].T
    for delay in ([1,2] if mode!='A' else [0]):
     at=k+delay
     a,b,z=book[ii,at,s].T
     if mode=='B':
      fill=h&(a>0)&(a<=c*10);px=a/1000;idx=at
     else:
      q=book[ii,slice(None),s,0]
      hit=(q>0)&(q<c*10)&(np.arange(300)>at[:,None])
      fill=h&(a>c*10)&hit.any(1);idx=hit.argmax(1);px=np.full(len(t),r)
      z=book[ii,idx,s,2]
     narrow=(ask-bid<=20)&(a-b<=20)&(book[ii,idx,s,0]-book[ii,idx,s,1]<=20)
     choices={'base':fill,'narrow':fill&narrow}
     if mode=='B' and src=='original':
      choices['print']=fill&match[ii,idx,s]
      choices['joint']=choices['print']&narrow
     for label,allow in choices.items():
      size=np.minimum(z,qty)*allow
      n=size/100;win=g.win.values==1-s;paid=px*n
      fee=polyfee(size,a) if mode=='B' else np.zeros(len(t))
      net=n*win-paid-fee
      assert np.all(paid+fee<=5.000005) and np.all(net[~allow]==0)
      rows.append([src,mode,delay,c,label,h.sum(),allow.sum(),(allow&win).sum(),(allow&(size<qty)).sum(),paid.sum(),fee.sum(),net.sum(),net.mean(),net.sum()/allow.sum() if allow.any() else np.nan, (allow&(ask-a>=100)).sum() if mode=='B' else None])
      if src=='original' and delay<=1 and label=='base':
       y=ref[(ref['mode']==mode)&(ref.delay==1)&(ref.phase=='all')&(ref.limit==r)&(ref.fee_rate==(.07 if mode=='B' else 0))].iloc[0]
       assert y.fills==allow.sum() and y.wins==(allow&win).sum() and y.signals==h.sum()
       assert abs(y.total-net.sum())<=.00001*max(1,y.fills)
       if mode=='B' and c==99:
        trace=pd.DataFrame(dict(t=t[allow],u=s[allow]==0,k=k[allow],arrival=at[allow],net=net[allow]))
        for key,prefix in [('k','signal'),('arrival','arrival')]:
         trace=trace.merge(f.rename(columns={j:prefix+'_'+j for j in f if j not in ['t','k','u']}|{'k':key}),on=['t','u',key],validate='one_to_one')
        trace.to_csv(out/'trace99.csv',index=False)
 pd.DataFrame(rows,columns='source mode delay cents screen signals fills wins partial paid fees net ev fill_ev improve10'.split()).to_csv(out/'observed.csv',index=False,float_format='%.10g')
if __name__=='__main__':observed(*map(Path,sys.argv[1:]))
