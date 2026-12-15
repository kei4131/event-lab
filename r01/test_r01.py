import unittest,json
from study import *
class Check(unittest.TestCase):
 def test_resolution(self):
  net,fee=predict_cash(np.array([5.,5.,5.,0]),np.array([.9,.9,.9,0]),np.array([1.,.5,0,1]),.02)
  np.testing.assert_allclose(net,[5-.01/.9-4.5,(5-.01/.9)/2-4.5,-4.5,0])
  np.testing.assert_allclose(fee,[.01,.01,.01,0])
 def test_fee_rounding(self):
  # V0 uses floating np.round (ties to even), R01 fixes a deterministic half-up convention.
  self.assertEqual(np.round(8.51*.50*.07*.50,5),.14892)
  self.assertEqual(polyfee(np.array([851]),np.array([500]))[0],.14893)
  for q in [500,851,9,0]:
   for px in range(1,1000):
    p=Decimal(px)/1000
    fee=(Decimal(q)/100*Decimal('.07')*p*(1-p)).quantize(Decimal('.00001'),rounding=ROUND_HALF_UP)
    self.assertEqual(float(fee),polyfee(np.array([q]),np.array([px]))[0])
 def test_clock(self):
  x=np.zeros((3,300,2,3),int)
  x[0,297,1]=[760,750,500];x[0,298,1]=[740,730,400]
  x[1,298,0]=[760,750,500];x[2,0,:]=[760,750,500];x[2,2,0]=[750,740,321]
  h,k,s,a,b,z,f=observe(x,76,2)
  self.assertEqual(s.tolist(),[1,0,0]);self.assertEqual(f.tolist(),[False,False,True])
  self.assertTrue(observe(x,76,1)[-1][0]);self.assertFalse(h[1]);self.assertEqual(z[2],321)
  x[2,299]=[1,0,0]
  np.testing.assert_array_equal(observe(x,76,2)[-1],f)
 def test_old(self):
  v=pd.read_csv('../reports/scan.csv')
  v=v[(v.delay==1)&(v.phase=='all')&(((v['mode']=='B')&(v.fee_rate==.07))|(v['mode']!='B'))].copy()
  v['cents']=(v.limit*100).round().astype(int)
  o=pd.read_csv(out/'observed.csv')
  m=o[(o.source=='original')&(o.delay<=1)&(o.screen=='base')].merge(v,on=['mode','cents'])
  self.assertEqual(len(m),150)
  for col in ['fills','wins','signals','partial']:np.testing.assert_array_equal(m[col+'_x'],m[col+'_y'])
  self.assertLessEqual((m.net-m.total).abs().max(),.000101)
  np.testing.assert_allclose(m.net+m.fees_x,m.total+m.fees_y,atol=1e-6)
  tr=pd.read_csv(out/'trace99.csv')
  self.assertTrue(tr.t.is_unique and len(tr)==1139 and (tr.arrival_stamp>tr.signal_stamp).all())
  self.assertEqual((tr.arrival_a<800).sum(),945)
  self.assertEqual(((tr.signal_b==10)&(tr.arrival_a<800)).sum(),945)
 def test_groups(self):
  b=pd.read_csv(out/'bands.csv');g=pd.read_csv(out/'levels.csv')
  self.assertEqual(len(g),120);self.assertEqual(len(b),24)
  for x in b.itertuples():
   z=g[(g.source==x.source)&(g.delay==x.delay)&g.cents.isin(bands[int(x.lower==86)])]
   self.assertAlmostEqual(z.per_event.mean(),x.ev,8)
   self.assertLessEqual(x.unique_filled,x.events)
   self.assertEqual(z.fills.sum(),x.parameter_fills)
   if x.days==1:self.assertTrue(np.isnan(x.L))
  a=pd.read_csv(out/'corroboration.csv')
  for x in a.itertuples():
   z=g[(g.source==x.source)&(g.delay==2)&(g.cents==x.c)]
   self.assertEqual(x.fills,z.fills.item());self.assertLessEqual(x.prints,x.fills)
if __name__=='__main__':unittest.main()
