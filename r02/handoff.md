# EV-01-R02 复现及交接

R02 为独立候选，未并入 main，不启动 R03。主 GPT 尚未独立全量下载、逐行审查等结项保留意见见 [正式归档](../EV01-CLOSE.md)。

|锚点|完整提交|
|---|---|
|event-lab main|31846fb823a9f13334dd5e5edfe7da7590fbfd98|
|event-data main|b7ce074c7eea55454a0f93f8a39c15fe9cf93290|
|研究冻结|d995c4588cd887120598c689433be513adbcaf3d|
|数据输入 inputs.sha|7d2309e3066523022c326f6fa717adf9946c3458|
|数据交付 data.sha|711d3fa08a4d5f1e79f75d0733b7a14cfa8df5a3|

在新目录检出研究候选，随后按最终交付消息的完整 SHA 固定 HEAD。Python 3.12，D 设为已校验缓存的绝对路径。数据重建按 event-data/r01 与 r02 的 README，不能对原缓存刷新动态接口。下列命令从含两仓库的父目录执行。PNG 字节也可能受字体或渲染环境影响，先复核底表。无需下单权限、付费 API、GPU 或账户。

```bash
git -C event-data checkout --detach "$(cat event-lab/r02/data.sha)"
git -C event-data merge-base --is-ancestor "$(cat event-lab/r02/inputs.sha)" HEAD
git -C event-lab merge-base --is-ancestor d995c4588cd887120598c689433be513adbcaf3d HEAD
M="$PWD/event-data/r02/inputs.sha256"
(cd "$D" && sha256sum -c "$M")
cd event-lab/r02
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1
python scan.py "$D"
python compare.py | diff - comparisons.log
python charts.py
python -m unittest -v
(cd ../r01 && python -m unittest -v)
git status --short
```

单元测试覆盖秒界、无前填、标签翻转不改变选边、Up 同秒优先、平价扣份、分块、Holm、格内去重与数量恒等、机会净额对账、顺序评分差。运行时检查时间戳与窗口、源内唯一键、预算、先后顺序。对五个来源各十个冻结参数与 R01 levels.csv 比对，另对旧窗 50 档 B 两秒账本逐档回归。开发时发现逐日差值计算遗漏了总评分相同的 [.001,.999] 裁剪，统一后再生成全部结果并增加差值恒等测试。两日块支付区间要求至少两个有数据的块。无新增报价变量或分组调整。

建议审查时优先核对缺档机制、单侧截面、消息时钟和零失败格的解释。已有历史、这次标签和短测均不能再作未知留出。若未来另获授权，应在观察新增经济数据前锁定平台与窗口、主指标、支持标准、天数与停止条件、结算异常处理、统计家族、费用及失联规则。保留一元对照，先判断时间增量与成交偏差是否跨日期稳定。目前只移交代码与历史证据。
