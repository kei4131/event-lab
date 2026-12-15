from study import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
a=pd.read_csv(out/'observed.csv')
b=pd.read_csv(out/'levels.csv')
fig,axs=plt.subplots(3,1,figsize=(11,11),layout='constrained')
for src,delay,screen,name,col in [('original',1,'base','V0','#926123'),('original',2,'joint','V0 + delay, spread and print checks','#5e6ba7'),('parallel',1,'base','Independent snapshots, same dates','#007670')]:
 s=a[(a['mode']=='B')&(a.source==src)&(a.delay==delay)&(a.screen==screen)]
 for ax,field in zip(axs,['ev','fills']):
  ax.plot(s.cents,s[field],color=col,label=name,lw=1.6,marker='.',ms=4)
for ax,title in zip(axs,['01   Net USD per calendar event · previously observed dates','02   Simulated fills per price · same 3,355 events','03   New dates · USD per event and pointwise 95% day intervals']):
 ax.grid(axis='y',alpha=.22);ax.spines[['top','right','left']].set_visible(False);ax.set_title(title,loc='left',fontweight='bold');ax.axhline(0,lw=.8,color='#24324b')
for ax in axs[:2]:
 ax.set_xticks([50,55,60,65,70,75,80,85,90,95,99]);ax.legend(frameon=False,fontsize=9,ncol=3);ax.set_xlabel('Limit (cents)')
for j,(src,label) in enumerate([('wh','47 dates · whodisidk'),('estrada','16 dates · estradax')]):
 s=b[(b.source==src)&(b.delay==2)]
 axs[2].errorbar(np.arange(10)+.2*j-.1,s.per_event,yerr=[s.per_event-s.eventL,s.eventH-s.per_event],fmt='o',capsize=4,label=label,color=['#007670','#5e6ba7'][j])
axs[2].set_xticks(range(10),sum(bands,[]));axs[2].legend(frameon=False,ncol=2);axs[2].set_xlabel('Frozen limits (cents) · Polymarket BTC 5m · simulated only')
fig.savefig(out/'diagnostic.png',dpi=150)
