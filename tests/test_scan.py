import unittest
from experiments.scan import *
class Check(unittest.TestCase):
 def test_replay(self):
  x=np.zeros((1,300,2,3),int)
  x[0,0,:,:]=[980,970,800]
  x[0,1,0]=[510,500,303]
  x[0,2,0]=[990,980,900]
  x[0,3,0]=[980,970,900]
  x[0,4,0]=[970,960,900]
  def get(mode,d=1):return next(replay(x,mode,d))[:,48]
  self.assertEqual(get('A')[4],0)
  self.assertEqual(get('B')[2],0)
  self.assertAlmostEqual(get('B')[3],.51)
  self.assertAlmostEqual(get('B')[4],3.03)
  self.assertEqual(get('B',2)[4],0)
  self.assertEqual(get('C')[4],0)
  self.assertAlmostEqual(get('C',2)[4],4.5)
  x[0,4,0]=0
  self.assertEqual(get('C',2)[4],0)
 def test_cash(self):
  _,fee,_,net=cash(np.array([.5,.5]),np.array([5,5]),np.array([1,0]),.05)
  np.testing.assert_allclose(net,[2.4375,-2.5625])
  self.assertEqual(sign(np.ones(3)),.125)
  self.assertAlmostEqual(ci(5,10)[0],.23659,4)
 def test_output(self):
  if not (out/'scan.csv').exists():self.skipTest('run scan first')
  a=pd.read_csv(out/'scan.csv');assert len(a)==1500
  assert (a.fills==a.wins+a.losses).all() and (a.fills<=a.signals).all()
  np.testing.assert_allclose(a.total,a.order_ev*a.events,atol=1e-7)
  np.testing.assert_allclose(a.total+a.fees,a.gross_ev.fillna(0)*a.fills,atol=1e-6)
  m=pd.read_csv(out/'mapping.csv');assert len(m)==500 and m.limit.nunique()==50
  e=np.load(out/'equity.npz')
  for key in e.files:
   if key=='t':continue
   z=a[(a['mode']==key[0])&(a.delay==int(key[1]))&(a.phase=='all')&(a.fee_rate==(.07 if key[0]=='B' else 0))]
   np.testing.assert_allclose(e[key][-1],z.total,atol=1e-6)
   np.testing.assert_array_equal(z.events,a[(a['mode']==key[0])&(a.delay==int(key[1]))&(a.phase!='all')].groupby('limit').events.sum())
 def test_time_and_lock(self):
  if not (out/'scan.csv').exists():self.skipTest('run scan first')
  a=pd.read_csv(out/'scan.csv')
  b=a[(a['mode']=='B')&(a.delay==1)&(a.fee_rate==.07)]
  z=b.pivot(index='limit',columns='phase',values='order_ev')
  starts=np.where(np.diff(np.r_[False,z.dev>0,False]))[0].reshape(-1,2)
  selected=[x for i,j in starts if j-i>=3 and (x:=z.iloc[i:j]).val.mean()>0]
  locked=json.loads((out/'locked.json').read_text())
  np.testing.assert_allclose(locked,[[x.index.min(),x.index.max(),x.dev.mean(),x.val.mean()] for x in selected],atol=1e-8)
  t=np.load(out/'equity.npz')['t']
  assert np.all(np.diff(t)==300) and t[0]==cfg['first'] and t[-1]+300==cfg['end_exclusive']
  assert (b.groupby('phase').events.first().to_dict()==dict(all=3355,dev=1666,val=864,test=825))
