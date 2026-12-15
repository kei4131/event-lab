# event-lab

Event Lab 独立事件合约研究。检验固定 5 美元限价下的条件胜率和期望。先研究策略，再考虑软件。

只用免费公开数据，禁止账户、实盘和付费服务。Git 仅保存代码、小样本、清单与衍生结果。

## EV-01 复现

见 research/EV01.md 与 freeze.json。按 handoff/data.sha 检出 kei4131/event-data，按其 README 生成相邻的 ../cache。Python 3.12，安装该仓 requirements.txt 和 matplotlib==3.10.8。项目根目录执行

```
OPENBLAS_NUM_THREADS=1 python experiments/scan.py ../cache
python experiments/plot.py
python -m unittest discover -s tests
```

reports 下 scan.csv 为全量统计，mapping.csv 为目标价映射，equity.npz 包含时间 t（UTC 秒）与 A1…C2 六个事件×50 数组，列从 0.50 到 0.99，均为累计美元。daily.csv 为分日现金流，correlation.csv 为 B 同事件净额相关，intervals.csv 为开发候选，locked.json 为通过验证的区间。A/B/C.png 为无平滑实证图。详见 reports/RESULTS.md。
