# scan.csv 口径

mode、delay 指预注册 A/B/C 及 1 基础、2 压力。A 到达首秒不变。phase 为 dev/val/test/all，费用敏感性仅 all。limit 是合法上限，target=5/limit 是无摩擦回收，break_even 是理想概率。avg_price 和 avg_stake 是各笔成交价和不含费投入的算术均值。

events 是日历独立事件，signals 是 A 计划或 B/C 触发，submitted 是 A/C 接受或 B 尝试，fills 含部分，partial 为其中不足计划量的次数。q=fills/events，fill_signal、fill_order 分别以 signals、submitted 为分母。cancelled_or_missed=signals−fills 含拒绝、缺失与未成交；no_signal 另计。wins/losses 按结算方向，win_rate 和 gap 为胜率及相对理想偏差。

avg_gain/avg_loss 用带符号净现金流。gross_ev、net_ev 按成交，order_ev 按全部日历机会。total 是净额，roi 分母为价款加费用，fees 和 other_cost 为总额。sd 为成交净额样本标准差，loss_run 只数已成交序列，drawdown 为含初始零的累计美元回撤。win、ev、order 的 lo/hi 是逐点 95% 界，空值表示无分母等不可估情形。sign_p50 为同一面板逐档正日检验乘 50 后截到 1，不覆盖多个面板。days 含零日，max_day_losses 为单日最多失败笔数，worst_day 为单日最低净额。所有金额为美元等值。
