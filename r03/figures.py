from core import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,'text.color':'#17354b','axes.titleweight':'bold','axes.titlelocation':'left','font.size':10})
score,terms,paths,matched=[pd.read_csv(out/(s+'.csv')) for s in ('scores','terms','paths','matched')]
fig,axes=plt.subplots(3,2,figsize=(14,12))
fig.subplots_adjust(top=.90,bottom=.092,hspace=.42,wspace=.23)
fig.text(.09,.957,'Event Lab     /     R03     ·     BTC five-minute contracts',fontsize=21,weight='bold')
fig.text(.09,.928,'Polymarket   /   Historical simulation   /   Spring and winter use different settlement rules. Only jointly observed evaluation records enter Brier scores.')
blue='#146c76';red='#b44b30';gold='#ba7e13'
for col,(name,title) in enumerate([('wh','Spring'),('estrada','Winter')]):
 a,b,c=axes[:,col]
 f=score[(score.source==name)&(score.role=='proxy')&score.stratum.str.endswith('s')].copy()
 f['tau']=f.stratum.str[:-1].astype(int)
 for model,label,color in [('mid','Market midpoint',blue),('normal','Spot distance',red)]:
  u=f[f.model==model].sort_values('tau',ascending=False)
  a.plot(u.tau,u.brier,'o-',color=color,label=label,ms=4)
 a.set_ylim(0,.34);a.invert_xaxis();a.set_xlabel('Seconds remaining');a.set_title(title+'    /    Brier score by time left');a.legend(frameon=False)
 for i,(h,label,color) in enumerate([(0,'Hold',blue),(30,'30 s',red),(150,'150 s',gold)]):
  v=terms[(terms.source==name)&(terms.horizon==h)].iloc[0]
  b.barh(i,v['mean'],color=color,height=.56)
  b.plot(v.gross,i,'o',ms=7,color='#142e47',label='Before fees' if not i else None)
  b.text(v['mean']-.004,i,f"{v['mean']:.3f}",va='center',ha='right',fontsize=10)
 b.set_xlim(-.32,.01);b.set_yticks([0,1,2],['Hold','30 s','150 s']);b.legend(frameon=False,loc='upper left')
 b.set_title('Net per calendar event   /   USD, $5 budget');b.invert_yaxis()
 m=matched[(matched.source==name)&matched.narrow.isna()]
 for lag,color in [(1,blue),(2,red)]:
  u=m[m.delay==lag];c.plot(u.c,u.num/u.weight,color=color,label=f'{lag} s lag')
 c.axhline(0,color='#899494',lw=.8);c.yaxis.set_major_formatter(PercentFormatter(1))
 c.set_ylim(-.17,.08);c.set_xlabel('First-touch ask bin (cents)');c.legend(frameon=False,ncol=2,loc='lower left')
 c.set_title('Settlement gap   /   filled minus missed')
 for ax in [a,b,c]:ax.grid(axis='y',alpha=.16)
fig.text(.09,.025,'Common support within each source. Bars include baseline taker fees. Settlement gaps compare outcomes within date and quote bin.')
fig.savefig(out/'overview.png',dpi=135);plt.close(fig)
fig,ax=plt.subplots(2,2,figsize=(13,8.4));fig.subplots_adjust(top=.86,bottom=.13,hspace=.42,wspace=.21)
fig.text(.10,.945,'Virtual cash paths    /    $50 opening balance',fontsize=21,weight='bold')
fig.text(.10,.90,'Observed chronological order, no replenishment. Each panel shows the full calendar. Flat sections can reflect minimum order constraints.')
for i,name in enumerate(['wh','estrada']):
 for j,mode in enumerate(['fixed','fraction']):
  a=ax[i,j]
  for h,label,color in [(0,'Hold',blue),(30,'30 s',red),(150,'150 s',gold)]:
   v=paths[(paths.source==name)&(paths.horizon==h)&(paths.budget==mode)]
   a.plot(np.r_[50,v.wealth],label=label,color=color,lw=1)
  a.set_title(('Winter' if i else 'Spring')+'    /    '+('Fixed $5' if not j else '10% budget'))
  a.set_xlabel('Calendar event');a.set_ylim(0,110);a.set_ylabel('USD');a.legend(frameon=False,ncol=3,loc='upper right');a.grid(axis='y',alpha=.18)
fig.text(.10,.032,'Simulated execution only. Same-window settlement credit is optimistic. A balance above zero does not ensure a feasible next order.')
fig.savefig(out/'paths.png',dpi=130)
