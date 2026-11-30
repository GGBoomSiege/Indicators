# ==========================================================
# FIBONACCI TIME ZONES
# 独立指标：Fibonacci Time Zones + ZigZag
# 未来时间线投射优化版
#
# 保留：
# 1. 原 ZigZag 算法
# 2. ATR deviation 过滤
# 3. Fibonacci 锚点和倍数
# 4. 最后一根K线 + 动态 ref 未来投射
# 5. 12组 Time Zones 竖线
#
# 精简：
# 1. 删除全部 TZ Label
# 2. 删除标签显示参数及相关条件计算
# ==========================================================

import math
from fbasic import *
from fdatetime import *
from fmath import *
from fplot import *
from fquote import *
from fta import *
from ftool import *

indicator("FIBTZ", "Fibonacci Time Zones", True)


# ==========================================================
# 参数
# ==========================================================

show_time_zones = input_parameter("显示 Fibonacci Time Zones", True)
tz_history = input_parameter("Time Zones历史组(0=最新,1=上一组,2=上两组)", 0)
tz_deviation = input_parameter("Time Zones Deviation", 3.0)
tz_depth = input_parameter("Time Zones Depth", 11)
show_zz_line = input_parameter("显示 ZigZag 结构线", False)
show_zz_swings = input_parameter("显示 ZigZag 摆动点", True)


# ==========================================================
# 行情与 ATR(10)
# ==========================================================

h = high()
l = low()
c = close()

n = len(c)
bar_index = bars_count(c) - 1

last_bar_cond = (c > 0) & (ref(c, -1) != ref(c, -1))
last_bar_index = n - 1

prev_close = c.ref(1)

tr1 = h - l
tr2 = abs(h - prev_close)
tr3 = abs(l - prev_close)

tr = iff(tr1 >= tr2, iff(tr1 >= tr3, tr1, tr3), iff(tr2 >= tr3, tr2, tr3))

atr = smma(tr, 10, 1)

high_values = []
low_values = []
close_values = []
atr_values = []

for i in range(n):
    high_values.append(float(h[i]))
    low_values.append(float(l[i]))
    close_values.append(float(c[i]))
    atr_values.append(float(atr[i]))


# ==========================================================
# Sequence工具函数
# ==========================================================


def build_sequence(values):

    result = c * math.nan

    for i in range(n):

        if values[i] is not None:
            result = iff(bar_index == i, float(values[i]), result)

    return result


def visible_sequence(sequence, enabled):

    if enabled:
        return sequence
    else:
        return c * math.nan


def visible_condition(condition, enabled):

    if enabled:
        return condition
    else:
        return condition & (bar_index == -999999)


# ==========================================================
# ZigZag独立摆动点引擎
# 算法保持不变
# ==========================================================

zz_radius = max(1, int(tz_depth / 2))

zz_pivots = []
zz_last_type = 0
zz_last_price = 0.0

for i in range(zz_radius, n - zz_radius):

    confirm_index = i + zz_radius

    candidate_high = high_values[i]
    candidate_low = low_values[i]

    is_high = True
    is_low = True

    for j in range(i - zz_radius, i + zz_radius + 1):

        if j == i:
            continue

        if high_values[j] > candidate_high:
            is_high = False

        if low_values[j] < candidate_low:
            is_low = False

        if not is_high and not is_low:
            break

    if is_high:

        candidate_type = 1
        candidate_price = candidate_high

    elif is_low:

        candidate_type = -1
        candidate_price = candidate_low

    else:
        continue

    current_close = close_values[confirm_index]
    current_atr = atr_values[confirm_index]

    if current_close > 0 and candidate_price > 0:

        threshold = current_atr / current_close * 100.0 * tz_deviation

    else:
        threshold = 0.0

    if zz_last_type == 0:

        zz_pivots.append((i, candidate_price, candidate_type))

        zz_last_type = candidate_type
        zz_last_price = candidate_price

        continue

    if candidate_type == zz_last_type:

        replace = (candidate_type == 1 and candidate_price > zz_last_price) or (
            candidate_type == -1 and candidate_price < zz_last_price
        )

        if replace:

            zz_pivots[-1] = (i, candidate_price, candidate_type)

            zz_last_price = candidate_price

        continue

    if candidate_price > 0:

        deviation = abs(100.0 * (candidate_price - zz_last_price) / candidate_price)

    else:
        deviation = 0.0

    if deviation <= threshold:
        continue

    zz_pivots.append((i, candidate_price, candidate_type))

    zz_last_type = candidate_type
    zz_last_price = candidate_price


# ==========================================================
# ZigZag折线序列
# ==========================================================

zz_line_values = [None] * n

if len(zz_pivots) >= 2:

    for p in range(len(zz_pivots) - 1):

        x1, y1, unused1 = zz_pivots[p]
        x2, y2, unused2 = zz_pivots[p + 1]

        if x2 <= x1:
            continue

        for k in range(x1, x2 + 1):

            ratio = (k - x1) / float(x2 - x1)

            zz_line_values[k] = y1 + (y2 - y1) * ratio


ZZ_LINE = build_sequence(zz_line_values)

plot(
    "ZigZag",
    visible_sequence(ZZ_LINE, show_zz_line),
    color=Color.hex("#C77A08"),
    linewidth=2,
)


# ==========================================================
# ZigZag摆动点
# ==========================================================

zz_high_values = [None] * n
zz_low_values = [None] * n

for point in zz_pivots:

    if point[2] == 1:

        zz_high_values[point[0]] = point[1]

    else:

        zz_low_values[point[0]] = point[1]


zz_high_condition = bar_index == -999999
zz_low_condition = bar_index == -999999

for i in range(n):

    if zz_high_values[i] is not None:

        zz_high_condition = zz_high_condition | (bar_index == i)

    if zz_low_values[i] is not None:

        zz_low_condition = zz_low_condition | (bar_index == i)


ZZ_HIGH = build_sequence(zz_high_values)
ZZ_LOW = build_sequence(zz_low_values)

plot_text(
    "ZigZag High",
    visible_condition(zz_high_condition, show_zz_swings),
    ZZ_HIGH,
    "▼",
    Color.hex("#D4A5A5"),
    2,
)

plot_text(
    "ZigZag Low",
    visible_condition(zz_low_condition, show_zz_swings),
    ZZ_LOW,
    "▲",
    Color.hex("#8FAADC"),
    2,
)


# ==========================================================
# Fibonacci Time Zones
# 锚点算法保持不变
# ==========================================================

tz_levels = [-1, 0, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89]

tz_reference = 0

tz_mid_index = -1
tz_end_index = -1

tz_mid_price = 0.0
tz_end_price = 0.0

if len(zz_pivots) >= 2:

    segment_index = len(zz_pivots) - 2 - int(tz_history)

    if segment_index >= 0:

        tz_mid_index = zz_pivots[segment_index][0]
        tz_mid_price = zz_pivots[segment_index][1]

        tz_end_index = zz_pivots[segment_index + 1][0]
        tz_end_price = zz_pivots[segment_index + 1][1]

        tz_reference = int(round(tz_end_index - tz_mid_index))


# ==========================================================
# 构建全图高度范围
# ==========================================================

if n > 0:

    chart_max_price = max(high_values)
    chart_min_price = min(low_values)

    chart_price_range = chart_max_price - chart_min_price

    if chart_price_range <= 0:

        chart_price_range = max(abs(chart_max_price), 1.0) * 0.02

    chart_padding = chart_price_range * 0.02

    tz_plot_top = chart_max_price + chart_padding

    tz_plot_bottom = chart_min_price - chart_padding

else:

    tz_plot_top = 1.0
    tz_plot_bottom = 0.0


tz_plot_top_seq = c * 0 + tz_plot_top
tz_plot_bottom_seq = c * 0 + tz_plot_bottom


# ==========================================================
# Time Zones绘图参数
# ==========================================================

TZ_LINE_WIDTH = 0.1
TZ_LINE_EMPTY = False
TZ_LINE_DASHED = False
TZ_LINE_COLOR = Color.hex("#2196F3")


# ==========================================================
# 动态计算各级Time Zones目标位置
# ==========================================================

tz_target_0 = tz_mid_index + tz_reference * (-1)
tz_target_1 = tz_mid_index + tz_reference * 0
tz_target_2 = tz_mid_index + tz_reference * 1
tz_target_3 = tz_mid_index + tz_reference * 2
tz_target_4 = tz_mid_index + tz_reference * 3
tz_target_5 = tz_mid_index + tz_reference * 5
tz_target_6 = tz_mid_index + tz_reference * 8
tz_target_7 = tz_mid_index + tz_reference * 13
tz_target_8 = tz_mid_index + tz_reference * 21
tz_target_9 = tz_mid_index + tz_reference * 34
tz_target_10 = tz_mid_index + tz_reference * 55
tz_target_11 = tz_mid_index + tz_reference * 89


# ==========================================================
# 动态计算绘图偏移量
# ==========================================================

tz_offset_0 = int(tz_target_0 - last_bar_index)
tz_offset_1 = int(tz_target_1 - last_bar_index)
tz_offset_2 = int(tz_target_2 - last_bar_index)
tz_offset_3 = int(tz_target_3 - last_bar_index)
tz_offset_4 = int(tz_target_4 - last_bar_index)
tz_offset_5 = int(tz_target_5 - last_bar_index)
tz_offset_6 = int(tz_target_6 - last_bar_index)
tz_offset_7 = int(tz_target_7 - last_bar_index)
tz_offset_8 = int(tz_target_8 - last_bar_index)
tz_offset_9 = int(tz_target_9 - last_bar_index)
tz_offset_10 = int(tz_target_10 - last_bar_index)
tz_offset_11 = int(tz_target_11 - last_bar_index)


# ==========================================================
# TZ -1
# ==========================================================

plot_stickline(
    "TZ -1",
    visible_condition(last_bar_cond, show_time_zones and tz_reference > 0),
    tz_plot_bottom_seq,
    tz_plot_top_seq,
    TZ_LINE_WIDTH,
    TZ_LINE_EMPTY,
    TZ_LINE_DASHED,
    TZ_LINE_COLOR,
    tz_offset_0,
)


# ==========================================================
# TZ 0
# ==========================================================

plot_stickline(
    "TZ 0",
    visible_condition(last_bar_cond, show_time_zones and tz_reference > 0),
    tz_plot_bottom_seq,
    tz_plot_top_seq,
    TZ_LINE_WIDTH,
    TZ_LINE_EMPTY,
    TZ_LINE_DASHED,
    TZ_LINE_COLOR,
    tz_offset_1,
)


# ==========================================================
# TZ 1
# ==========================================================

plot_stickline(
    "TZ 1",
    visible_condition(last_bar_cond, show_time_zones and tz_reference > 0),
    tz_plot_bottom_seq,
    tz_plot_top_seq,
    TZ_LINE_WIDTH,
    TZ_LINE_EMPTY,
    TZ_LINE_DASHED,
    TZ_LINE_COLOR,
    tz_offset_2,
)


# ==========================================================
# TZ 2
# ==========================================================

plot_stickline(
    "TZ 2",
    visible_condition(last_bar_cond, show_time_zones and tz_reference > 0),
    tz_plot_bottom_seq,
    tz_plot_top_seq,
    TZ_LINE_WIDTH,
    TZ_LINE_EMPTY,
    TZ_LINE_DASHED,
    TZ_LINE_COLOR,
    tz_offset_3,
)


# ==========================================================
# TZ 3
# ==========================================================

plot_stickline(
    "TZ 3",
    visible_condition(last_bar_cond, show_time_zones and tz_reference > 0),
    tz_plot_bottom_seq,
    tz_plot_top_seq,
    TZ_LINE_WIDTH,
    TZ_LINE_EMPTY,
    TZ_LINE_DASHED,
    TZ_LINE_COLOR,
    tz_offset_4,
)


# ==========================================================
# TZ 5
# ==========================================================

plot_stickline(
    "TZ 5",
    visible_condition(last_bar_cond, show_time_zones and tz_reference > 0),
    tz_plot_bottom_seq,
    tz_plot_top_seq,
    TZ_LINE_WIDTH,
    TZ_LINE_EMPTY,
    TZ_LINE_DASHED,
    TZ_LINE_COLOR,
    tz_offset_5,
)


# ==========================================================
# TZ 8
# ==========================================================

plot_stickline(
    "TZ 8",
    visible_condition(last_bar_cond, show_time_zones and tz_reference > 0),
    tz_plot_bottom_seq,
    tz_plot_top_seq,
    TZ_LINE_WIDTH,
    TZ_LINE_EMPTY,
    TZ_LINE_DASHED,
    TZ_LINE_COLOR,
    tz_offset_6,
)


# ==========================================================
# TZ 13
# ==========================================================

plot_stickline(
    "TZ 13",
    visible_condition(last_bar_cond, show_time_zones and tz_reference > 0),
    tz_plot_bottom_seq,
    tz_plot_top_seq,
    TZ_LINE_WIDTH,
    TZ_LINE_EMPTY,
    TZ_LINE_DASHED,
    TZ_LINE_COLOR,
    tz_offset_7,
)


# ==========================================================
# TZ 21
# ==========================================================

plot_stickline(
    "TZ 21",
    visible_condition(last_bar_cond, show_time_zones and tz_reference > 0),
    tz_plot_bottom_seq,
    tz_plot_top_seq,
    TZ_LINE_WIDTH,
    TZ_LINE_EMPTY,
    TZ_LINE_DASHED,
    TZ_LINE_COLOR,
    tz_offset_8,
)


# ==========================================================
# TZ 34
# ==========================================================

plot_stickline(
    "TZ 34",
    visible_condition(last_bar_cond, show_time_zones and tz_reference > 0),
    tz_plot_bottom_seq,
    tz_plot_top_seq,
    TZ_LINE_WIDTH,
    TZ_LINE_EMPTY,
    TZ_LINE_DASHED,
    TZ_LINE_COLOR,
    tz_offset_9,
)


# ==========================================================
# TZ 55
# ==========================================================

plot_stickline(
    "TZ 55",
    visible_condition(last_bar_cond, show_time_zones and tz_reference > 0),
    tz_plot_bottom_seq,
    tz_plot_top_seq,
    TZ_LINE_WIDTH,
    TZ_LINE_EMPTY,
    TZ_LINE_DASHED,
    TZ_LINE_COLOR,
    tz_offset_10,
)


# ==========================================================
# TZ 89
# ==========================================================

plot_stickline(
    "TZ 89",
    visible_condition(last_bar_cond, show_time_zones and tz_reference > 0),
    tz_plot_bottom_seq,
    tz_plot_top_seq,
    TZ_LINE_WIDTH,
    TZ_LINE_EMPTY,
    TZ_LINE_DASHED,
    TZ_LINE_COLOR,
    tz_offset_11,
)


# ==========================================================
# END - Fibonacci Time Zones
# ==========================================================
