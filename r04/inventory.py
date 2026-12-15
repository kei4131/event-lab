"""Read-only evidence catalogue. Report fragments are retrieval aids, not normalized metrics."""
import sys,csv,subprocess,hashlib,re
from pathlib import Path
base=Path(sys.argv[1])
with open('sources.csv','w',newline='') as fh,open('assets.csv','w',newline='') as fa:
 s=csv.writer(fh,lineterminator='\n');a=csv.writer(fa,lineterminator='\n')
 s.writerow(['repo','sha','path','git_blob','bytes','functions_or_schema'])
 a.writerow(['repo','sha','stage_report','algorithm','features','target_horizon','data','sample','validation','economics','limits','conclusion'])
 for repo in ('crypto','crypto-research','crypto-trading','quant-math','quant-ai','quant-fusion'):
  p=base/repo
  def git(*args):return subprocess.check_output(['git','-C',p,*args])
  sha=git('rev-parse','HEAD').decode().strip()
  for entry in git('ls-tree','-rz','HEAD').decode().strip('\0').split('\0'):
   meta,k=entry.split('\t',1);f=p/k
   b=f.read_bytes();blob=meta.split()[-1]
   if hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()!=blob:b=git("cat-file","blob",blob)
   assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==blob
   ext=f.suffix.lower()
   v=b[:200000].decode('utf-8-sig','replace')
   schema=' '.join(re.findall(r'^(?:def|class) (\w+)',v,re.M)) if ext=='.py' else v.split('\n')[0][:160] if ext=='.csv' else ''
   s.writerow([repo,sha,k,blob,len(b),schema[:480]])
   if ext!='.md' or not re.search('SUMMARY|REPORT|README|CLOSE|RESULTS|ROUND|HANDOFF|CURRENT|EXPERIMENTS',f.name.upper()):continue
   lines=[re.sub(r'\[([^]]+)\]\([^)]+\)',r'\1',l).strip() for l in v.splitlines() if len(l)>12 and not l.startswith('#')]
   def pick(rx):return next((l[:155] for l in lines if re.search(rx,l,re.I)),'待查原件')
   a.writerow([repo,sha,k,*map(pick,['回归|模型|树|预测|GRU|MLP|动量|趋势|策略','特征|输入|因子|动量|波动|盘口|路径','小时|分钟|方向|周期|目标|期限','Binance|现货|永续|数据源|交易所','样本|事件|[0-9] 笔|[0-9]个','样本外|验证|Brier|AUC|滚动|外推','bp|成本|收益|净额','失效|不足|限制|泄露|泄漏|回撤|延迟|未通过','结论|不建议|暂停|保留|未通过|通过|冻结'])])
