from pathlib import Path
import numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
out=Path('reports')
data=pd.read_csv(out/'scan.csv')
eq=np.load(out/'equity.npz')
for model in 'BAC':
 f=data[(data['mode']==model)&(data.fee_rate==(.07 if model=='B' else 0))]
 g=f[(f.phase=='all')&(f.delay==1)]
 h=f[(f.phase=='all')&(f.delay==2)]
 navy='#162D43';teal='#007D74';red='#C14D33'
 plt.rcParams.update({'text.color':navy,'axes.labelcolor':navy,'axes.titleweight':'bold','axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,'xtick.color':navy,'ytick.color':navy})
 fig,axs=plt.subplots(4,2,figsize=(13,14));axs=axs.ravel()
 fig.subplots_adjust(left=.08,right=.97,top=.91,bottom=.07,hspace=.52,wspace=.22)
 fig.text(.08,.96,'EV-01   /   '+model+'     '+{'A':'Opening post-only','B':'Triggered buy with price protection','C':'Triggered post-only'}[model],size=20,weight='bold')
 fig.text(.08,.935,'BTC 5m   •   Polymarket   /   30 Mar – 10 Apr 2026 UTC   /   Sampled quotes, simulated fills   /   '+('Taker proxy 0.07' if model=='B' else 'No maker fee or rebate'),size=11)
 for i,(ax,title) in enumerate(zip(axs,['Win rate vs limit','Win rate minus limit','Fills per calendar event','USD per fill','USD per event','Net USD by limit','Net USD per event across periods','Cumulative USD by event'])):
  ax.set_title(title,loc='left',pad=9);ax.grid(axis='y',alpha=.25)
  if i<7:ax.set_xlim(.50,.99)
  if i<3:ax.yaxis.set_major_formatter(PercentFormatter(1))
  if i in [1,3,4,5,6,7]:ax.axhline(0,color=navy,lw=.7)
  if i in [0,1,2,3,4,5]:
   y=['win_rate','gap','q','net_ev','order_ev','total'][i]
   ax.plot(g.limit,g[y],color=teal,label='Base')
   if i==0:
    ax.fill_between(g.limit,g.win_lo,g.win_hi,color=teal,alpha=.13)
    ax.plot(g.limit,g.limit,'--',color=navy,label='Ideal break-even')
   elif i==3:ax.plot(g.limit,g.gross_ev,'--',color=navy,label='Gross')
   else:ax.plot(h.limit,h[y],color=red,lw=1.2,label='Stress')
  elif i==6:
   for phase,color in zip(['dev','val','test'],[navy,teal,red]):
    q=f[(f.delay==1)&(f.phase==phase)];ax.plot(q.limit,q.order_ev,label=phase,color=color)
  else:
   for j,color in zip([0,25,40,46,48],[navy,teal,red,'#7751A4','#BD851F']):
    ax.plot(eq[model+'1'][:,j],label=f'{.5+.01*j:.2f}',color=color,lw=1)
  ax.legend(fontsize=8,frameon=False,ncol=3,loc='best')
 fig.text(.08,.022,'Horizontal axis is the buy limit (USD), except bottom right (event index). Gaps indicate no fills. Shading shows pointwise Wilson intervals.',fontsize=10)
 fig.savefig(out/(model+'.png'),dpi=140);plt.close(fig)
