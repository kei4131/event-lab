"""Reproduce summary comparisons. Weight within lens by event-bin counts, never pool venues."""
import pandas as pd,numpy as np
from pathlib import Path
r=Path('results')
C,G,D,H=[pd.read_csv(r/(k+'.csv')) for k in ('curve','grid','daily','correlation')]
def series(df,s,l):
 return df[(df.source==s)&(df.lens==l)].set_index(['lo_sec','cents'])
for s in C.source.unique():
 print(s,'weighted calibration, paid gap, daily bias range, median adjacent correlation')
 for l in C.lens.unique():
  a=series(C,s,l);d=D[(D.source==s)&(D.lens==l)]
  vals=[(a[k]*a.events).sum(min_count=1)/a.events.sum() for k in ['bias','bias_paid']]
  print(l,*np.round(vals+[d.bias.min(),d.bias.max(),H[(H.source==s)&(H.lens==l)].correlation.median()],6))
 a=series(C,s,'touch')
 print('positive cents',a.index.get_level_values(1)[a.net_event>0].tolist())
 print('positive counts gross net fast current metadata shares',*((a[k+'_event']>0).sum() if a[k+'_event'].notna().any() else '-' for k in ['gross','net','fast','current','meta','shares']))
 a=series(G,s,'touch');f=series(G,s,'fill');pos=a.net_event>0
 h=pos&(a.net_holm<=.05)
 print('triggered, positive, positive with <30 fills, positive with Holm sign, same positive days majority, also positive lower day limit, also zero loss', (a.events>0).sum(),pos.sum(),(pos&(a.fills<30)).sum(),h.sum(),(h&(a.positive_days>a.negative_days)).sum(),(h&(a.day_netL>0)).sum(),(h&(a.day_netL>0)&(f.losses==0)).sum())
 if h.any():print(a[h&(a.day_netL>0)][['fills','positive_days','negative_days','day_netL','net_event']].to_string())
 if s in ('wh','estrada'):
  for l in ['mid','ask','touch','fill']:
   a=series(C,s,l)
   print(l,'cents, events, losses, payment, avg_price',[(i,int(a.loc[-1,i].events),int(a.loc[-1,i].losses),round(a.loc[-1,i].payment,5),round(a.loc[-1,i].avg_price,5)) for i in (50,75,90,95,98,99)])
for l in C.lens.unique():
 a=series(G,'wh',l);b=series(G,'estrada',l)
 m=(a.events>=30)&(b.events>=30)
 x,y=a.bias[m],b.bias[m]
 print(l,'common n>=30, bias correlation, same sign',len(x),round(x.corr(y),5),round((x*y>0).mean(),5))
 if l=='touch':
  m=(a.fills>=30)&(b.fills>=30)
  print('common fills>=30, positive spring, positive winter, both',m.sum(),(m&(a.net_event>0)).sum(),(m&(b.net_event>0)).sum(),(m&(a.net_event>0)&(b.net_event>0)).sum())
