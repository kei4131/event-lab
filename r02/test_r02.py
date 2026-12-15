import unittest
from scan import *
def same(x,y):
 np.testing.assert_allclose(x,y,atol=1e-8,rtol=1e-7,equal_nan=True)
class Study(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.g=pd.read_csv('results/grid.csv');cls.c=pd.read_csv('results/curve.csv')
 def test_cells(self):
  for df,k in [(self.g,500),(self.c,50)]:
   self.assertEqual(len(df),6*7*k)
   self.assertFalse(df.duplicated(['source','lens','cents','lo_sec']).any())
   self.assertTrue((df.events<=df.calendar).all())
   same(df.up+df.down,df.events);same(df.events,df.wins+df.losses+df.ties)
   same(df.payment*df.events,(df.wins+df.ties/2).where(df.events>0))
   self.assertTrue(df.loc[df.events==0,['payment','net_event']].isna().all().all())
   for lens in ['touch','tight_touch']:
    d=df[df.lens==lens];f=df[df.lens==lens.replace('touch','fill')]
    if lens=='touch':same(d.fills,f.events)
    else:self.assertTrue((d.fills.values>=f.events.values).all())
    same(d.fills+d.miss,d.triggers)
    self.assertTrue((d.partial<=d.fills).all())
    same(d.net_fill.fillna(0)*d.fills,(d.net_event*d.calendar).fillna(0))
    a=d[(d.source!='pred')&(d.events>0)]
    same(a.gross_event-a.net_event,a.total_fee/a.calendar)
 def test_calendar(self):
  keys=['source','cents'];a=self.g.query("lens=='touch'").groupby(keys)
  b=self.c.query("lens=='touch'").set_index(keys).sort_index()
  for col in ['fills','triggers','partial','net_event','fast_event','total_fee']:
   same(a[col].sum(),b[col].fillna(0))
  for lens in ['mid','ask','bid']:
   d=self.g[self.g.lens==lens].groupby(['source','lo_sec'])
   self.assertTrue((d.events.sum()<=d.calendar.first()).all())
 def test_r01(self):
  t=self.c.query("lens=='touch'").set_index(['source','cents'])
  f=self.c.query("lens=='fill'").set_index(['source','cents'])
  r=pd.read_csv('../r01/results/levels.csv').query("delay==2 & source!='later'").set_index(['source','cents'])
  self.assertEqual(len(r),50)
  s=t.loc[r.index]
  same(s.triggers,r.signals);same(s.fills,r.fills);same(f.loc[r.index].wins,r.wins)
  same(s.total_fee,r.fee);same(s.gross_event*s.calendar,r.gross);same(s.net_event,r.per_event)
  same(s.shares_event,r.share_ev);same(s.meta_event,r.metadata_ev)
  old=pd.read_csv('../r01/results/observed.csv').query("mode=='B' & delay==2 & source=='parallel' & screen=='base'").set_index('cents')
  self.assertEqual(len(old),50);a=t.loc['old'].loc[old.index]
  same(a.partial,old.partial);same(a.fills,old.fills);same(a.net_event,old.ev);same(a.total_fee,old.fees)
 def test_clock(self):
  x=np.zeros((2,300,2,5),np.int32);x[:,14,:,:]=[510,490,300,1,999];x[0,16,0]=[500,490,300,1,999]
  x[0,298,1]=[810,800,200,1,1]
  g=pd.DataFrame(dict(t=[0,300],rate=[.05]*2,power=[1]*2,win=[0,1]))
  before=dict(records(g,x,False));g.win=1-g.win;after=dict(records(g,x,False))
  for lens in before:
   b=before[lens];same(b[['t','u','k','c']],after[lens][['t','u','k','c']])
   self.assertTrue((b.u==1).all())
  same(before['touch']['fill'],[False,True,False]);same(before['touch'].k,[16,14,14])
  self.assertEqual(len(before['mid']),2)
 def test_math(self):
  e=execute(np.array([500,0]),np.array([200,0]),50,np.array([.5,1]),np.array([.02,.02]),1,True)
  same(e['net'],[-.02,0]);same(e['fee'],[.02,0])
  same(holm(np.array([.02,.01,1.])),[.04,.03,1.]);same(block_ids([1,2,3,5,6],2),[0,0,1,2,2])
  s=pd.read_csv('results/scores.csv')
  same(s.brier_rt-s.brier_r,s['diff'])
if __name__=='__main__':unittest.main()
