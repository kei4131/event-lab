# 审查与重放
[R04 结项](../R04-CLOSE.md)。研究 main 0f454f663f17fd02283982fec823de9c994dbe80，数据 main 9dfbcce6352a940aad06b3a02c3cd028d7d1e360。候选分支 research/event-r05 与 research/data-r05，实验锁 5740a1440a5e1a149bf2ecac59cacf37ea9110e6，数据锁和最终版分别见 inputs.sha 和 data.sha。研究代码只读复用 904c77ef4a1fa55e84a5125103dc4f0c9a187f8d 中 r01/study、r02/scan、r03/core、r04/run。原始来源与 SHA 继承 r04/handoff、数据仓 r05/README。未用新历史仓代码。

按交付 SHA 检出相邻目录。Python 3.12，r02/requirements.txt 及 scikit-learn 1.8.0。D、B、Q 绝对路径按数据仓说明准备，数据不随代码发布，远端原始文件可能变化。以下命令在共同父目录运行。重复实验使用同一已核验缓存，仅证明可重算。

```bash
set -eo pipefail
test "$(git -C event-data rev-parse HEAD)" = "$(cat event-lab/r05/data.sha)"
git -C event-data merge-base --is-ancestor "$(cat event-lab/r05/inputs.sha)" HEAD
git -C event-lab merge-base --is-ancestor 5740a1440a5e1a149bf2ecac59cacf37ea9110e6 HEAD
(cd event-data/r05 && python ../r04/audit.py "$D" "$B" | diff - ../r04/audit.log && python quality.py "$Q" | diff - quality.log)
for d in r02 r03 r04; do (cd event-lab/$d && python -m unittest -q); done
(cd event-lab/r04 && OPENBLAS_NUM_THREADS=1 python run.py "$D" "$B" | diff - run.log)
cd event-lab/r05
python regression.py | diff - regression.log
bash replay.sh "$D" "$B"
python clockcheck.py "$D" "$Q" | diff - clock.log
python -m unittest -q
git diff --exit-code -- ../r04/results results
```

## 表口径
coverage 为全历史和测试，excluded 为整个面板因到期排除数，test 行也重复列全期排除数。groups 与 states 为全期描述，side 1 为 Up，0 为 Down；tau 为剩余秒整除 30，band 切点 .60/.75/.90/.95。autocorr 为同侧过去和未来等长卖价差相关，reverse 分母为过去非零变化且两端有效。depth 为卖量变化份数。无行的状态无命中，停牌不可识别。
scores 为测试，mse 在概率目标即 Brier，bias 为预测减实际，accuracy 为三向符号一致或概率≥.5 分类，abs 的符号不作方向解读。rise 是严格上涨，update 是卖价发生净变动，available 是到达有效。只反映秒尾，区间内撤换不可辨。价格水平预测等于卖价加 move，误差相同，不裁剪连续回归。概率裁剪前检查有限性，clip_rate 统计越过裁剪线的比例。ECE 用 10 个等宽桶。
choice 分组有重叠，miss 含未知。y 是全样本模型在不同结果集合上的预测，conditional 是独立的历史成交条件模型。daily 按 UTC 纪元日累计平方损失，tests 模型减参照，负值为改善。所有辅助分组与树均不参与资格选择。clockcheck 仅为事后暴露计数。
