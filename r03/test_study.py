import unittest
from cash import *
def close(a,b):np.testing.assert_allclose(a,b,atol=1e-8,rtol=1e-7)
class Checks(unittest.TestCase):
 def test_sales(self):
  q=np.array([499,500,600,500]);b=np.array([700,500,0,500])
  n,c=sale(q,b,np.array([800,300,0,900]));close(n,[0,300,0,500])
  close(tally(np.array([1,1,0,0]),q,np.full(4,500),0,b,n,c),[2.495,.9475,-3,-.0875])
 def test_limit(self):
  a=np.array([500,500,500,500]);z=np.array([10000,42,10000,10000])
  _,_,n,fee=buy(np.array([5.,5.,1.,5.]),a,np.array([510,499,500,0]),z)
  close(n,[0,42,0,0]);self.assertGreater(fee[1],0)
  r=np.random.default_rng(10);l=r.integers(1,1000,100000);v=r.random(len(l))*50
  req,_,_,_=buy(v,l,l,np.full(len(l),999999))
  self.assertTrue(np.all(req*l/1e5+polyfee(req,l)<=v+1e-9))
 def test_no_future(self):
  a=pd.DataFrame(dict(c=[60]*3,tau=[15,15,15],t=[0,300,1000],y=[0,1,1]))
  for label in (0,1):
   a.loc[2,'y']=label
   b=fitted(a,a.t<1000,a.t>=1000)
   close(b.one,[.5]);close(b.two,[.5])
  self.assertAlmostEqual(ndtr(0),.5)
 def test_ledger(self):
  terms=pd.read_csv(out/'terms.csv')
  for src in ['wh','estrada']:
   v=pd.read_csv(out/('ledger_'+src+'.csv'))
   self.assertTrue(v.t.is_unique and v.t.is_monotonic_increasing)
   w=v.qty>0
   self.assertTrue((v.loc[w,'ask']<=v.loc[w,'limit']).all())
   for h in [0,30,150]:
    k=str(h)
    b,n,fee=[v[l+k] for l in ['bid','sold','fee']] if h else (0,0,0)
    if h:self.assertTrue((n<=v['size'+k]).all() and (n<=v.qty).all())
    net=v['net'+k if h else 'hold']
    actual=(v.qty-n)*v.y.fillna(0)/100-v.qty*v.ask/1e5-v.entryfee+n*b/1e5-fee
    close(actual,net);close(net.mean(),terms.loc[(terms.source==src)&(terms.horizon==h),'mean'].item())
 def test_risk(self):
  v=pd.read_csv(out/'paths.csv')
  for _,f in v.groupby(['source','horizon','budget']):
   close(50+f.net.cumsum(),f.wealth)
   self.assertTrue((f.wealth>=0).all() and (f.net[f.skipped>0]==0).all())
 def test_pairs(self):
  x=pd.read_csv(out/'pairs.csv');p=pd.read_csv(out/'persistence.csv')
  c=pd.read_csv('../r02/results/coverage.csv').set_index('source')
  for src,f in x[x.valid==True].groupby('source'):
   self.assertEqual(f.conflict.sum(),c.at[src,'conflict_seconds'])
   if src!='pred':self.assertEqual(f.n.sum(),p[p.source==src].pairs.sum())
 def test_matching(self):
  a=pd.read_csv(out/'matched.csv');d=pd.read_csv(out/'inference.csv')
  self.assertEqual(len(d),8)
  for s,b in a[(a.delay==2)&a.narrow.isna()].groupby('source'):
   x=pd.read_csv('../r02/results/curve.csv').query("source==@s and lens=='touch'").sort_values('cents')
   close(x.fills,b.fills);close(x.miss,b.misses)
   if s!='pred':close((b.num.sum()/b.weight.sum()),d.query("source==@s and test=='E'").estimate.item())
 def test_scores(self):
  a=pd.read_csv(out/'scores.csv');d=pd.read_csv(out/'inference.csv')
  for s in ['wh','estrada']:
   v=a.query("source==@s and role=='proxy' and stratum=='all'").set_index('model')
   self.assertEqual(v.rows.nunique(),1)
   close(v.at['normal','brier']-v.at['mid','brier'],d.query("source==@s and test=='B'").estimate.item())
if __name__=='__main__':unittest.main()
