# R04 恢复与审查
R03 正式归档见 ../R03-CLOSE.md。研究 main eaf8c9e4ed1b02a9920212fab26287277169b53a，数据 main 69740cbbac4e6aea814134b0bd8dad8d80b821a5。R04 实验冻结 cb40efa7c84068eb997fd9826c0d085ea257369b，数据冻结见 inputs.sha，最终数据见 data.sha。最终候选按交付消息固定。只在 research/event-r04 和 research/data-r04，未合并。

在相邻的 event-lab 和 event-data 检出目录父层操作。使用 Python 3.12、实验仓 r02/requirements.txt、scikit-learn 1.8.0。D 为已按数据仓 r01 重建的历史缓存，B 为 r03/README.md 产生的 btc 目录。干净检出复用已核验缓存，未重下原始库。原始数据不随仓库分发。

```bash
set -eo pipefail
test "$(git -C event-data rev-parse HEAD)" = "$(cat event-lab/r04/data.sha)"
git -C event-data merge-base --is-ancestor "$(cat event-lab/r04/inputs.sha)" HEAD
(cd event-data/r04 && python audit.py "$D" "$B" | diff - audit.log)
cd event-lab/r04
export OPENBLAS_NUM_THREADS=1
python run.py "$D" "$B" | diff - run.log
python -m unittest -q
(cd ../r03 && python -m unittest -q)
(cd ../r02 && python -m unittest -q)
git diff --stat
```

独立复查历史来源时将六库按 history.md 对应 SHA 检出至同一父目录 O，在 r04 执行 python inventory.py "$O"。按 Git blob 验证源，额外 EVENT-01 分支单列，非主线清单。自动摘录仅用于定位，不代替原报告，未逐模型重跑历史。建议复核 M3 与 M2 的输入重叠、冬季极短时间覆盖、时钟与 TWAP 误差、动态模型的独立复验。没有前瞻验证或 GPU 资格。未启动 R05。
