import unittest
from run import *
class Check(unittest.TestCase):
 def test_math(self):
  np.testing.assert_allclose(var(np.array([0.,30.,60.,120.])),[0,2.5,20,80])
  for h in [15,60,150]:
   v=np.linspace(max(0,h-60),h,800,endpoint=False)+min(60,h)/1600
   self.assertAlmostEqual(np.minimum.outer(v,v).mean()*(min(h,60)/60)**2,var(np.array(h)),places=4)
 def test_clock(self):
  px=pd.DataFrame(dict(px=np.arange(1000)+500.,rv=.01,sigma=.02))
  f=pd.DataFrame(dict(t=[500],u=[1],k=[284],q=[.55],a=[560]))
  def result():
   px['total']=px.px.cumsum();px['avg']=px.px.rolling(60).mean()
   return design(f,px,True)[features]
  v=result();px.loc[784:,'px']=1
  pd.testing.assert_frame_equal(v,result())
 def test_scores(self):
  s=pd.read_csv(out/'scores.csv')
  for name,n in [('wh',37059),('estrada',8901)]:
   f=pd.read_csv(out/('pred_'+name+'.csv'))
   self.assertEqual(len(f),n);self.assertFalse(f.duplicated(['t','k']).any())
   for _,r in s.query("source==@name and axis=='all'").iterrows():
    np.testing.assert_allclose(metric(f.y,f[r.model]),[r.brier,r.logloss,r.ece],atol=1e-8)
 def test_gate(self):
  t=pd.read_csv(out/'tests.csv');self.assertEqual(len(t),22)
  np.testing.assert_allclose(holm(t.p.values),t.holm,atol=1e-8)
  self.assertFalse((t[t.model.isin(['M4','M5','M6','M7'])].groupby(['source','model']).dayH.max()<0).any())
 def test_selection(self):
  for _,g in pd.read_csv(out/'selection.csv').groupby(['source','target','model']):
   v=g.set_index('state')
   self.assertEqual(v.at['all','rows'],v.at['fill','rows']+v.at['miss','rows'])
