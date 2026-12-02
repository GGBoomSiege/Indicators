from fta import sma, wma
from fmath import ln
from ftool import iff

indicator("AdaptiveTrendFinder_V1_6", "ATF V1.6", True)


# ==========================================
# 1. 参数设置
# ==========================================

period_mode = input_parameter("使用长期通道", False)

dev_multiplier = input_parameter("通道倍数", 2.0)

# 股票日线 = 252
# 股票周线 = 52
# 数字货币日线 = 365
# 不计算 CAGR = 0
annual_multiplier = input_parameter("年化周期数", 252)


# ==========================================
# 2. 数据预计算
# ==========================================

src = close()

log_src = ln(src)

log_src_sq = log_src * log_src


# ==========================================
# 3. 单周期优化计算函数
# ==========================================


def calc_dev(source, log_source, log_source_sq, length):

    # 基础统计量
    sum_y = sma(log_source, length) * length

    sum_yx = (length + 1) * sum_y - length * (length + 1) / 2.0 * wma(
        log_source, length
    )

    sum_y2 = sma(log_source_sq, length) * length

    # 回归斜率与截距
    average = sum_y / length

    variance_x = length * (length * length - 1) / 12.0

    cross_xy = sum_yx - (length + 1) * sum_y / 2.0

    slope = cross_xy / variance_x

    intercept = average - slope * (length - 1) / 2.0

    # 标准差与 Pearson R
    sum_dxx = sum_y2 - sum_y * sum_y / length

    sum_dev = sum_dxx - slope * cross_xy

    safe_sum_dev = iff(sum_dev > 0, sum_dev, 0.0)

    std_dev = (safe_sum_dev / (length - 1)) ** 0.5

    sum_dyy = slope * slope * variance_x

    divisor = sum_dxx * sum_dyy

    safe_divisor = iff(divisor > 0, divisor, 1.0)

    pearson_raw = slope * cross_xy / (safe_divisor**0.5)

    # 数据有效性
    valid_data = (source.ref(length - 1) > 0) & (sum_dxx > 0) & (divisor > 0)

    pearson_r = iff(valid_data, pearson_raw, -2.0)

    return std_dev, pearson_r, slope, intercept


# ==========================================
# 4. 生成候选周期
# ==========================================

periods = []

if period_mode:

    # 长期通道：300 ~ 1200，步长50
    for i in range(19):
        periods.append(300 + i * 50)

else:

    # 短期通道：20 ~ 200，步长10
    for i in range(19):
        periods.append(20 + i * 10)


# ==========================================
# 5. 自动寻找最高 Pearson R
# ==========================================

highest_pearson_r = src * 0 - 2.0

detected_period = src * 0

detected_std_dev = src * 0

detected_slope = src * 0

detected_intercept = src * 0

detected_start_close = src * 0


for length in periods:

    std_dev, pearson_r, slope, intercept = calc_dev(src, log_src, log_src_sq, length)

    better = pearson_r > highest_pearson_r

    highest_pearson_r = iff(better, pearson_r, highest_pearson_r)

    detected_period = iff(better, src * 0 + length, detected_period)

    detected_std_dev = iff(better, std_dev, detected_std_dev)

    detected_slope = iff(better, slope, detected_slope)

    detected_intercept = iff(better, intercept, detected_intercept)

    detected_start_close = iff(better, src.ref(length - 1), detected_start_close)


# ==========================================
# 6. 计算回归通道起点和终点
# ==========================================

valid_period = detected_period > 0

safe_period = iff(valid_period, detected_period, 1.0)


# 回归线起点
middle_start = 2.718281828459045 ** (
    detected_intercept + detected_slope * (safe_period - 1)
)


# 回归线终点
middle_end = 2.718281828459045**detected_intercept


# 通道偏移系数
channel_factor = 2.718281828459045 ** (dev_multiplier * detected_std_dev)


# 上下轨起点和终点
upper_start = middle_start * channel_factor

lower_start = middle_start / channel_factor

upper_end = middle_end * channel_factor

lower_end = middle_end / channel_factor


# 无有效周期时不绘制
middle_start = iff(valid_period, middle_start, 0.0)

middle_end = iff(valid_period, middle_end, 0.0)

upper_start = iff(valid_period, upper_start, 0.0)

lower_start = iff(valid_period, lower_start, 0.0)

upper_end = iff(valid_period, upper_end, 0.0)

lower_end = iff(valid_period, lower_end, 0.0)


# ==========================================
# 7. 趋势方向与 Signed Pearson R
# ==========================================

# 当前回归采用反向时间坐标：
# 最新K线 x = 0
# 历史K线 x = length - 1
#
# detected_slope < 0：上涨趋势
# detected_slope > 0：下跌趋势

signed_pearson_r = iff(detected_slope > 0, -highest_pearson_r, highest_pearson_r)


# 1  = 上涨
# -1 = 下跌
# 0  = 无有效趋势

trend_direction = iff(valid_period, iff(detected_slope < 0, 1, -1), 0)


# ==========================================
# 8. 趋势强度分级
# ==========================================

# 1  = Extremely Weak
# 2  = Very Weak
# 3  = Weak
# 4  = Mostly Weak
# 5  = Somewhat Weak
# 6  = Moderately Weak
# 7  = Moderate
# 8  = Moderately Strong
# 9  = Mostly Strong
# 10 = Strong
# 11 = Very Strong
# 12 = Exceptionally Strong
# 13 = Ultra Strong
# 0  = 无有效数据

trend_strength_level = iff(
    highest_pearson_r < 0.2,
    1,
    iff(
        highest_pearson_r < 0.3,
        2,
        iff(
            highest_pearson_r < 0.4,
            3,
            iff(
                highest_pearson_r < 0.5,
                4,
                iff(
                    highest_pearson_r < 0.6,
                    5,
                    iff(
                        highest_pearson_r < 0.7,
                        6,
                        iff(
                            highest_pearson_r < 0.8,
                            7,
                            iff(
                                highest_pearson_r < 0.9,
                                8,
                                iff(
                                    highest_pearson_r < 0.92,
                                    9,
                                    iff(
                                        highest_pearson_r < 0.94,
                                        10,
                                        iff(
                                            highest_pearson_r < 0.96,
                                            11,
                                            iff(highest_pearson_r < 0.98, 12, 13),
                                        ),
                                    ),
                                ),
                            ),
                        ),
                    ),
                ),
            ),
        ),
    ),
)

# 无有效周期时强度为0
trend_strength_level = iff(valid_period, trend_strength_level, 0)


# ==========================================
# 9. 计算 CAGR
# ==========================================

# 保留原有 CAGR 计算，虽然不在统计面板显示

if annual_multiplier > 0:

    safe_start_close = iff(detected_start_close > 0, detected_start_close, 1.0)

    cagr_raw = (
        (src / safe_start_close) ** (annual_multiplier / safe_period) - 1.0
    ) * 100.0

    valid_cagr = valid_period & (detected_start_close > 0)

    cagr = iff(valid_cagr, cagr_raw, 0.0)

else:

    cagr = src * 0


# ==========================================
# 9.5 计算价格与 ATF Middle 的偏离程度
# ==========================================

safe_std_dev = iff(detected_std_dev > 0, detected_std_dev, 1.0)

# Z-Score
middle_deviation_z = (log_src - detected_intercept) / safe_std_dev

valid_deviation = valid_period & (detected_std_dev > 0)

middle_deviation_z = iff(valid_deviation, middle_deviation_z, 0.0)


# ==========================================
# 10. 固定回归通道绘制
# 使用最新K线的参数重建历史通道
# ==========================================

n = len(src)


# ------------------------------------------
# A. 初始化最新K线数据
# ------------------------------------------

latest_period = 0

latest_slope = 0.0

latest_intercept = 0.0

latest_std_dev = 0.0

latest_price = 0.0

latest_trend_direction = 0

latest_trend_strength = 0

latest_deviation_z = 0.0

# 最新K线文字显示条件
text_cond = src > src


# ------------------------------------------
# B. 一次性读取最新K线数据
# ------------------------------------------

for i in range(n):

    # 回归通道参数
    latest_period = int(detected_period[i])

    latest_slope = float(detected_slope[i])

    latest_intercept = float(detected_intercept[i])

    latest_std_dev = float(detected_std_dev[i])

    # 最新价格
    latest_price = float(src[i])

    # 统计面板数据
    latest_trend_direction = int(trend_direction[i])

    latest_trend_strength = int(trend_strength_level[i])

    latest_deviation_z = float(middle_deviation_z[i])

    # 仅在最新K线显示统计面板
    if i == n - 1:
        text_cond[i] = True


# ------------------------------------------
# C. 初始化三条绘图序列
# ------------------------------------------

middle_line = src * float("nan")

upper_line = src * float("nan")

lower_line = src * float("nan")


# ------------------------------------------
# D. 计算固定回归通道
# ------------------------------------------

if latest_period > 0:

    bar_index = n - 1

    start_index = bar_index - latest_period + 1

    channel_offset = dev_multiplier * latest_std_dev

    channel_factor = 2.718281828459045**channel_offset

    for i in range(n):

        if i >= start_index and i <= bar_index:

            # 最新K线 x=0
            # 历史K线 x=length-1
            x = bar_index - i

            middle_value = 2.718281828459045 ** (latest_intercept + latest_slope * x)

            upper_value = middle_value * channel_factor

            lower_value = middle_value / channel_factor

            middle_line[i] = middle_value

            upper_line[i] = upper_value

            lower_line[i] = lower_value


# ------------------------------------------
# E. 绘制正式回归通道
# ------------------------------------------

plot("ATF Middle", middle_line, color=Color.green, style=Line.line, linewidth=2)

plot("ATF Upper", upper_line, color=Color.red, style=Line.line, linewidth=2)

plot("ATF Lower", lower_line, color=Color.blue, style=Line.line, linewidth=2)


# ==========================================
# 11. 输出统计参数
# 保留原有输出，兼容后续分析
# ==========================================

output_parameter(
    # 周期信息
    DETECTED_PERIOD=detected_period,
    # 趋势信息
    TREND_DIRECTION=trend_direction,
    TREND_STRENGTH_LEVEL=trend_strength_level,
    # 相关性
    HIGHEST_PEARSON_R=highest_pearson_r,
    SIGNED_PEARSON_R=signed_pearson_r,
    # 回归参数
    DETECTED_SLOPE=detected_slope,
    DETECTED_INTERCEPT=detected_intercept,
    DETECTED_STD_DEV=detected_std_dev,
    # CAGR
    CAGR_PERCENT=cagr,
    # Middle 偏离程度
    MIDDLE_DEVIATION_Z=middle_deviation_z,
    # 回归通道起点
    MIDDLE_START=middle_start,
    UPPER_START=upper_start,
    LOWER_START=lower_start,
    # 回归通道终点
    MIDDLE_END=middle_end,
    UPPER_END=upper_end,
    LOWER_END=lower_end,
)


# ==========================================
# 12. 精简动态统计面板
# 仅显示四项核心指标
# ==========================================


# ------------------------------------------
# A. 趋势方向转换
# ------------------------------------------

if latest_trend_direction == 1:

    direction_text = "UP"

elif latest_trend_direction == -1:

    direction_text = "DOWN"

else:

    direction_text = "NONE"


# ------------------------------------------
# B. 趋势强度转换
# ------------------------------------------

if latest_trend_strength == 0:

    strength_text = "No Data"

elif latest_trend_strength == 1:

    strength_text = "Extremely Weak"

elif latest_trend_strength == 2:

    strength_text = "Very Weak"

elif latest_trend_strength == 3:

    strength_text = "Weak"

elif latest_trend_strength == 4:

    strength_text = "Mostly Weak"

elif latest_trend_strength == 5:

    strength_text = "Somewhat Weak"

elif latest_trend_strength == 6:

    strength_text = "Moderately Weak"

elif latest_trend_strength == 7:

    strength_text = "Moderate"

elif latest_trend_strength == 8:

    strength_text = "Moderately Strong"

elif latest_trend_strength == 9:

    strength_text = "Mostly Strong"

elif latest_trend_strength == 10:

    strength_text = "Strong"

elif latest_trend_strength == 11:

    strength_text = "Very Strong"

elif latest_trend_strength == 12:

    strength_text = "Exceptionally Strong"

else:

    strength_text = "Ultra Strong"


# ------------------------------------------
# C. 拼接四项核心统计文字
# ------------------------------------------

period_text = "Period: " + str(latest_period)

direction_display = "Trend: " + direction_text

strength_display = strength_text

deviation_text = "Z: " + str(round(latest_deviation_z, 4))


# ------------------------------------------
# D. 根据趋势方向动态调整统计面板位置
# ------------------------------------------

offset_d = 100

# UP：右下角
if latest_trend_direction == 1:

    panel_offset_1 = -10 - offset_d
    panel_offset_2 = -30 - offset_d
    panel_offset_3 = -50 - offset_d
    panel_offset_4 = -70 - offset_d
    panel_offset_5 = -90 - offset_d

# DOWN / NONE：右上角
else:

    panel_offset_1 = 100 + offset_d
    panel_offset_2 = 80 + offset_d
    panel_offset_3 = 60 + offset_d
    panel_offset_4 = 40 + offset_d
    panel_offset_5 = 20 + offset_d


# ------------------------------------------
# E. 绘制精简统计面板
# ------------------------------------------

plot_text(
    "ATF PANEL 1",
    text_cond,
    latest_price,
    "ATF OUTPUT",
    color=Color.blue,
    size=2,
    offseth=50,
    offsetv=panel_offset_1,
    ref=0,
)

plot_text(
    "ATF PANEL 2",
    text_cond,
    latest_price,
    period_text,
    color=Color.blue,
    size=2,
    offseth=50,
    offsetv=panel_offset_2,
    ref=0,
)

plot_text(
    "ATF PANEL 3",
    text_cond,
    latest_price,
    direction_display,
    color=Color.blue,
    size=2,
    offseth=50,
    offsetv=panel_offset_3,
    ref=0,
)

plot_text(
    "ATF PANEL 4",
    text_cond,
    latest_price,
    strength_display,
    color=Color.blue,
    size=2,
    offseth=50,
    offsetv=panel_offset_4,
    ref=0,
)

plot_text(
    "ATF PANEL 5",
    text_cond,
    latest_price,
    deviation_text,
    color=Color.blue,
    size=2,
    offseth=50,
    offsetv=panel_offset_5,
    ref=0,
)
