# 审计与恢复

## 版本链

|项目|event-lab|event-data|
|---|---|---|
|正式归档 main|ebc5bb165b04ee60013bbde1da6d54928f7e0336|c0b02a8810f26fc7d7a1c2ed63b0468ac66753f9|
|R03 冻结|a40aac7ecd1c2a6b3df3f77ddb5e8244744b8e62|0990b3b1356399c928a6cacb4d482022c5197608|
|候选|research/event-r03，按交付消息固定完整提交|research/data-r03，6e2f9f72f1a3b6e499d80ccdb2a579287938b6c1|

[归档审查及保留意见](../R02-CLOSE.md) · [研究协议](protocol.md)。输入与交付数据分别绑定 inputs.sha 和 data.sha。两次归档均保留原分支和文件。数据在研究结论前已被项目观察，新增交易所对齐为探索用途，禁止将任何后段当作未知验证。研究仓的经济表以全日历为分母，概率表按共同支持计，风险表是独立账户，不能合并比较一个最佳利润。

## 推断约定

[日期分子分母](results/daily.csv) 与 [区间及校正结果](results/inference.csv)。day 为 UTC Unix 日。B 统计交易所距离减市场中点的 Brier，C30、C150 统计退出减结算的每事件净额，E 统计成交减未成交的同日同档支付差。以全部日期分子和除以分母和。冻结的八项双侧日符号检验去除零日后作精确二项检验，再 Holm 校正。该检验只检验正负日倾向，日间相关会限制解释。95% 区间按整日 2000 次重抽，另用连续两日非重叠块，断日重开、余日单列，seed 4131。重抽保持同场的重复观测，不将其当独立标签；区间是逐比较描述，不是同时置信带，也不含估算训练均值的不确定性。C 信号、退出与账户均按一事件一次。E 各档首次触发，聚类保留依赖。单日 Predict、分组与账户路径不做多次显著性挖掘。

## 核验与开发记录

数据端先检查老仓冻结与七项输入摘要。旧 1547 个文件的 inventory 和 quality 与原日志比对通过。BTC 交易所压缩文件和供应方摘要均已核对。退出买量单独重提，提取后使用 67570 个唯一键的本地表。干净检出按同一原始缓存重建 BTC 表并核对买量摘要，未重新下载全库或再解压一遍 17 GB 的 170 原档。普通 BTC/USD 与冬季官方规则不符的失败结果保留在数据仓 btc.log；观察到题面指定 TWAP 后，按原协议使用对应流。无结果后调参。

首次比例预算计算被预算断言拦截，费用半入可能使理论可买量超预算几个微美元。现按信号限价检查舍入后最大支付，必要时减 .01 份，非根据结果调仓。修正后重新生成全量账本，以 10 万组预算边界、实际路径和逐笔恒等式复核。双向审计专门保留 valid 缺值，测试只纳入明确有效的行。所有未成交、无效、缺失与负结果保留。旧仓与本轮测试共 29 项（实验 5+5+8，数据 5+6）。全新检出分别运行脚本，全部研究 CSV 与图表重新生成后工作树干净。云端短测无 Windows 实机或长期验收，原始接收日志未上传。

## 复现命令

Python 3.12，使用 event-lab/r02/requirements.txt 与数据仓说明。先把两个仓库检出到彼此相邻的目录并分别固定完整 SHA。D 是 R01 缓存，N 下含按数据仓 r03/README.md 构建的 raw、btc、sizes 目录。在父目录执行。

```bash
set -eo pipefail
test "$(git -C event-data rev-parse HEAD)" = "$(cat event-lab/r03/data.sha)"
git -C event-data merge-base --is-ancestor "$(cat event-lab/r03/inputs.sha)" HEAD
git -C event-lab merge-base --is-ancestor a40aac7ecd1c2a6b3df3f77ddb5e8244744b8e62 HEAD
M="$PWD/event-data/r02/inputs.sha256"
(cd "$D" && sha256sum -c "$M")
(cd event-data/r03 && python verify03.py "$N/raw" "$N/btc" "$N/sizes" && python -m unittest -v)
(cd event-data/r02 && python -m unittest -v)
cd event-lab/r03
export OPENBLAS_NUM_THREADS=1
python study03.py "$D" "$N/btc" "$N/sizes"
python micro.py "$D"
python risk.py
python figures.py
python -m unittest -v
(cd ../r01 && python -m unittest -v)
(cd ../r02 && python -m unittest -v)
git status --short
```

若动态图表渲染环境不同，先核对 CSV。公告目录依平台实时更新，不应用新输出覆盖冻结清单。建议主 GPT 独立检查时首先复核跨季规则差异、接收与采样时钟、最小委托和部分退出、支付选择差与价格移动的区别。将来如获授权，先锁定独立采集与检验计划、缺失规则及预算上限，保持零交易。本轮未启动 R04。
