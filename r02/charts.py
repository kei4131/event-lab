from scan import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.ticker import PercentFormatter
C=pd.read_csv(OUT/'curve.csv');G=pd.read_csv(OUT/'grid.csv')
labels=dict(wh='Spring · 47 dates',estrada='Winter · 16 dates',q12='October · 1 day',q188='August · 1 hour',old='V0 window · independent source',pred='Predict.fun · 1 day')
palette={'mid':'#08576d','ask':'#2a9893','touch':'#90542d','fill':'#c54538'}
plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,'text.color':'#172f44','axes.titleweight':'bold','axes.titlelocation':'left','font.size':10})
def gridplot(ax,f,key,title,low='events'):
 v=f[key].to_numpy().reshape(10,50)
 n=f[low].to_numpy().reshape(10,50)
 if key in ['bias','net_event']:
  mx=max(.001,np.nanmax(abs(v)));kw=dict(cmap='RdBu',norm=TwoSlopeNorm(0,-mx,mx))
 elif key=='payment':kw=dict(cmap='viridis',vmin=0,vmax=1)
 else:kw=dict(cmap='Blues',vmin=0)
 ax.set_facecolor('#e5e8e9')
 im=ax.imshow(np.where(n>0,v,np.nan),origin='lower',extent=(49.5,99.5,0,300),aspect='auto',interpolation='none',**kw)
 y,x=np.where((n>0)&(n<30)&np.isfinite(v))
 ax.scatter(50+x,15+y*30,s=3,c='#111111',edgecolors='white',linewidth=.3)
 ax.set_yticks(range(0,301,60));ax.set_ylabel('Seconds left');ax.set_title(title)
 ax.figure.colorbar(im,ax=ax,fraction=.045,pad=.02)
for name in SOURCE:
 fig,axs=plt.subplots(4,2,figsize=(15,15))
 fig.subplots_adjust(top=.919,bottom=.064,hspace=.42,wspace=.23,left=.065,right=.968)
 fig.text(.065,.964,'EV-01   /   R02     '+('Polymarket   /   ' if name!='pred' else '')+labels[name],fontsize=20,weight='bold')
 fig.text(.065,.937,'BTC 5m    ·    Historical diagnostics    /    Horizontal axis: cents    /    Grey: no observation    /    Dots on heatmaps: 1–29 events or fills    /    No interpolation')
 a,b,c,d,e,f,g,h=axs.ravel()
 for ax in (a,b,g,h):
  ax.grid(axis='y',alpha=.23);ax.set_xlim(49.5,99.5);ax.yaxis.set_major_formatter(PercentFormatter(1))
 for l,col in palette.items():
  u=C[(C.source==name)&(C.lens==l)]
  for ax,key in [(a,'payment'),(b,'bias')]:
   ax.plot(u.cents,u[key],lw=1.55,color=col,label=l)
   lo=u.events<30;ax.scatter(u.cents[lo],u[key][lo],s=12,facecolors='none',edgecolors=col)
 a.plot([50,99],[.50,.99],ls='--',color='#64748b',lw=.95)
 a.set_title('01   Mean settlement by quote or trigger');b.set_title('02   Mean settlement minus observed quote')
 b.axhline(0,color='grey',lw=.8)
 m=G[(G.source==name)&(G.lens=='mid')];t=G[(G.source==name)&(G.lens=='touch')]
 gridplot(c,m,'payment','03   Fixed-time midpoint  /  mean settlement')
 gridplot(d,m,'bias','04   Fixed-time midpoint  /  calibration gap')
 gridplot(e,m,'events','05   Fixed-time midpoint  /  unique events')
 gridplot(f,t,'net_event','06   First touch  /  net per event, USD equivalent','triggers')
 # Overlay low fill warning for cells with many triggers but few actual fills
 small=t[(t.triggers>=30)&(t.fills<30)]
 f.scatter(small.cents,small.lo_sec+15,s=3,c='black',edgecolors='white',linewidth=.3)
 for k,col in zip([0,120,270],['#b04432','#11746d','#37458a']):
  s=m[m.lo_sec==k];g.plot(s.cents,s.payment,label=f'{k}–{k+30}s',color=col)
  small=s.events<30;g.scatter(s.cents[small],s.payment[small],s=12,facecolors='none',edgecolors=col)
 for src,col in [('wh','#08576d'),('estrada','#c54538'),('old','#8d7e6f')]:
  u=C[(C.source==src)&(C.lens=='mid')];h.plot(u.cents,u.bias,label=src,color=col)
 g.set_title('07   Fixed-time midpoint  /  selected time slices')
 h.set_title('08   Polymarket sources only  /  midpoint gap')
 h.axhline(0,lw=.8,color='grey')
 for ax in [a,b,g,h]:ax.legend(frameon=False,ncol=4,fontsize=9)
 fig.text(.065,.018,'First-touch fills use the trigger bin. Open circles: fewer than 30 observations. Zero from unfilled triggers is included. Each colour scale is local to its panel.')
 fig.savefig(OUT/(name+'.png'),dpi=125);plt.close(fig)

# Inspect quote selection without imposing identical eligible sets across lenses.
for name in SOURCE:
 fig,axes=plt.subplots(3,3,figsize=(17,11))
 fig.subplots_adjust(left=.055,right=.967,top=.903,bottom=.078,hspace=.4,wspace=.34)
 fig.text(.055,.958,'EV-01   /   R02     '+('Polymarket   /   ' if name!='pred' else '')+labels[name],fontsize=18,weight='bold')
 fig.text(.055,.93,'Horizontal axis in cents    /    Fixed ask uses spread ≤ 2¢    /    Touch and fill use first trigger bin    /    Grey: empty    /    Dot: 1–29 events')
 for row,(l,title) in enumerate([('ask','Fixed ask'),('touch','First touch'),('fill','Simulated fills')]):
  u=G[(G.source==name)&(G.lens==l)]
  for col,(key,sub) in enumerate([('payment','mean payment'),('bias','quote gap'),('events','event count')]):
   gridplot(axes[row,col],u,key,title+'   /   '+sub)
 fig.text(.055,.023,'Settlement minus the observed ask at sampling or trigger. Colour scales are local. Same-event observations in different cells are dependent.')
 fig.savefig(OUT/(name+'_selection.png'),dpi=115);plt.close(fig)
