import unittest
from experiment import *
class Checks(unittest.TestCase):
 def test_clock(self):
  t=1000000
  px=pd.DataFrame(dict(px=np.arange(800)+10000.,sigma=.001,rv=.01,avg=10000.,total=np.arange(800)*10000.),index=np.arange(t-400,t+400))
  g=pd.DataFrame(dict(t=[t,t+86400]))
  f=pd.DataFrame(dict(t=[t],k=[270],u=[1],q=[.6],a=[600]))
  x=np.zeros((2,300,2,5),int);x[0,:,0]=[600,580,300,1,850]
  m,c,_=matrix(x,g,f,px,True)
  self.assertEqual(set(c[3])&set(c[4]),{0,1})
  self.assertEqual(set(c[7]),set(c[5])|set(c[6]))
  px.loc[t+270:]=0;x[:,271:]=0
  np.testing.assert_array_equal(m,matrix(x,g,f,px,True)[0])
  self.assertAlmostEqual(m[0,-1],30/60)
 def test_status(self):
  x=np.zeros((4,300,2,5),int)
  x[:,299,1,:3]=[[0,0,0],[501,490,500],[500,480,50],[500,490,1200]]
  args=(pd.DataFrame(dict(c=[50]*4)),x,np.arange(4),np.full(4,297),1,2)
  self.assertEqual(outcome(*args,False)[1].tolist(),['unknown','away','partial','full'])
  self.assertEqual(outcome(*args,True)[1][2],'minimum')
 def test_coverage(self):
  a=pd.read_csv('results/coverage.csv').query("part=='all'")
  b=pd.read_csv('results/states.csv').groupby(['source','h']).rows.sum()
  self.assertEqual(len(a),18)
  for r in a.itertuples():
   self.assertEqual(r.rows,b[r.source,r.h])
   self.assertAlmostEqual(r.obsfill*r.visible/r.rows,r.fill,8)
 def test_stats(self):
  s=pd.read_csv('results/scores.csv')
  self.assertTrue(s.mse.notna().all())
  self.assertTrue(s.query("target not in ['move','abs']").logloss.between(0,7).all())
  k=['source','h','target']
  self.assertTrue((s.groupby(k).rows.nunique()==1).all())
  a=pd.read_csv('results/tests.csv')
  d=pd.read_csv('results/daily.csv').set_index(k+['model']).sort_index()
  self.assertEqual(len(a),144)
  for r in a.itertuples():
   key=(r.source,r.h,r.target)
   b=d.loc[key+('M'+str(r.model),)]
   e=d.loc[key+('M'+str(r.ref),)]
   diff=b.sum_loss.values-e.sum_loss.values
   self.assertAlmostEqual(diff.sum()/b.rows.sum(),r.delta,8)
   self.assertEqual(sum(diff<0),r.improved)
  for p,adjusted in zip(a.p,a.holm):
   self.assertAlmostEqual(min(1,max(q*(a.p>=q).sum() for q in a.p.unique() if q<=p)),adjusted,7)
