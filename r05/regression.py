import pandas as pd
d=pd.read_csv('../r04/results/dynamic_days.csv')
s=pd.read_csv('../r04/results/selection.csv').query("state=='all'")
for (src,t),a in d.groupby(['source','target']):
 b=a.pivot(index='day',columns='model',values='mse')
 print(src,t,*s[(s.source==src)&(s.target==t)].mse,sum(b.plus<b.market),len(b))
