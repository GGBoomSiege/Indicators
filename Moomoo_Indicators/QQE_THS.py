# ==========================================================
# 顶底先机 + QQE MOD (0-Axis Resonance) V3.0
# Futu Python
#
# 第一轮优化：
# 1. 主次QQE参数相同时，共享RSI计算
# 2. 共享平滑RSI计算
# 3. 共享RSI ATR及其EMA计算
# 4. 主次QQE Factor仍独立计算
# 5. 参数不同时自动使用独立计算
#
# 保留：
# 1. THS顶底先机算法
# 2. QQE趋势线算法
# 3. QQE MOD三色能量柱
# 4. 布林带算法
# 5. 抄底逃顶信号
# 6. 全部绘图和输出接口
# ==========================================================

indicator("QQE_THS", "顶底先机 + QQE MOD", False)

from fta import ema, sma, smma, hhv, llv
from fmath import stdp
from ftool import iff, value_when
from fplot import plot_text

# ==========================================================
# 一、基础交叉判断
# ==========================================================


def cross_up(a, b):
    return (a > b) & (a.ref(1) <= b.ref(1))


def cross_down(a, b):
    return (a < b) & (a.ref(1) >= b.ref(1))


# ==========================================================
# 二、同花顺 SMA(x,n,1)
# ==========================================================


def sma_ths(x, n):

    return smma(x, n, 1)


# ==========================================================
# 三、RSI计算
# ==========================================================


def calc_rsi_series(src, n):

    diff = src - src.ref(1)

    up = iff(diff > 0, diff, 0)
    down = iff(diff < 0, -diff, 0)

    avg_up = smma(up, n, 1)
    avg_down = smma(down, n, 1)

    total = avg_up + avg_down

    rsi = iff(total > 0, 100.0 * avg_up / total, 50.0)

    return rsi


# ==========================================================
# 四、QQE基础组件计算
# V3.1：支持共享原始RSI
# ==========================================================


def calc_qqe_components_from_rsi(rsi, rsi_len, smooth_len):

    # 平滑RSI
    smoothed_rsi = ema(rsi, smooth_len)

    # RSI ATR
    atr_rsi = abs(smoothed_rsi - smoothed_rsi.ref(1))

    # Wilder长度
    wilders_len = rsi_len * 2 - 1

    # 平滑RSI ATR
    smoothed_atr_rsi = ema(atr_rsi, wilders_len)

    return smoothed_rsi, smoothed_atr_rsi


def calc_qqe_components(src, rsi_len, smooth_len):

    # 独立计算RSI
    rsi = calc_rsi_series(src, rsi_len)

    return calc_qqe_components_from_rsi(rsi, rsi_len, smooth_len)


# ==========================================================
# 五、根据QQE Factor计算独立趋势线
# ==========================================================


def build_qqe_trend(smoothed_rsi, smoothed_atr_rsi, qqe_factor):
    # 只计算一次动态趋势带宽度
    band_width = smoothed_atr_rsi * qqe_factor

    # 构建上下趋势带
    new_long = smoothed_rsi - band_width
    new_short = smoothed_rsi + band_width

    # 历史序列引用
    previous_rsi = smoothed_rsi.ref(1)

    previous_long = new_long.ref(1)
    previous_short = new_short.ref(1)

    previous_long_2 = previous_long.ref(1)
    previous_short_2 = previous_short.ref(1)

    # QQE 趋势交叉判断
    cross_short = (smoothed_rsi > previous_short) & (previous_rsi <= previous_short_2)

    cross_long = (smoothed_rsi < previous_long) & (previous_rsi >= previous_long_2)

    trend_event = cross_short | cross_long
    trend_value = iff(cross_short, 1, -1)

    trend_direction = value_when(trend_event, trend_value)

    qqe_trend_line = iff(trend_direction == 1, new_long, new_short)

    return qqe_trend_line


# ==========================================================
# 六、用户参数
# ==========================================================

if __name__ == "__main__":

    # ------------------------------
    # THS顶底先机参数
    # ------------------------------

    ths_length = input_parameter("顶底计算周期", 36)
    ths_wave_length = input_parameter("波平滑周期", 3)
    ths_seg_length = input_parameter("段平滑周期", 3)

    # ------------------------------
    # Primary QQE
    # ------------------------------

    rsi_len_1 = input_parameter("主RSI周期", 6)
    rsi_smooth_1 = input_parameter("主RSI平滑", 5)
    qqe_factor_1 = input_parameter("主QQE因子", 3.0)
    threshold_1 = input_parameter("主阈值", 3.0)

    # ------------------------------
    # Secondary QQE
    # ------------------------------

    rsi_len_2 = input_parameter("次RSI周期", 6)
    rsi_smooth_2 = input_parameter("次RSI平滑", 5)
    qqe_factor_2 = input_parameter("次QQE因子", 1.61)
    threshold_2 = input_parameter("次阈值", 3.0)

    # ------------------------------
    # Bollinger Bands
    # ------------------------------

    bb_len = input_parameter("布林带周期", 50)
    bb_mult = input_parameter("布林带倍数", 0.35)

    # ------------------------------
    # THS信号阈值
    # ------------------------------

    bottom_level = input_parameter("抄底阈值", -20)
    top_level = input_parameter("逃顶阈值", 20)

    src = close()

    # ======================================================
    # 七、同花顺顶底先机计算
    # ======================================================

    lowest_price = llv(low(), ths_length)

    highest_price = hhv(high(), ths_length)

    price_range = highest_price - lowest_price

    var1 = iff(price_range > 0, (src - lowest_price) / price_range * 100, 50)

    # 同花顺三次递归SMA
    var2 = sma_ths(var1, ths_wave_length)

    var3 = sma_ths(var2, ths_wave_length)

    var4 = sma_ths(var3, ths_seg_length)

    # 零轴化
    ths_wave = var3 - 50
    ths_seg = var4 - 50

    # ======================================================
    # 八、顶底信号
    # ======================================================

    bottom_signal = cross_up(ths_wave, ths_seg) & (ths_wave < bottom_level)

    top_signal = cross_down(ths_wave, ths_seg) & (ths_wave > top_level)

    # ======================================================
    # 九、Primary / Secondary QQE
    # V3.1：进一步共享RSI计算
    # ======================================================

    # ------------------------------------------------------
    # 情况1：主次RSI周期相同
    # ------------------------------------------------------

    if rsi_len_1 == rsi_len_2:

        # 原始RSI只计算一次
        shared_rsi = calc_rsi_series(src, rsi_len_1)

        # ----------------------------------------------
        # 情况1A：平滑周期也相同
        # ----------------------------------------------

        if rsi_smooth_1 == rsi_smooth_2:

            shared_smoothed_rsi, shared_smoothed_atr_rsi = calc_qqe_components_from_rsi(
                shared_rsi, rsi_len_1, rsi_smooth_1
            )

            primary_rsi = shared_smoothed_rsi
            secondary_rsi = shared_smoothed_rsi

            primary_trend = build_qqe_trend(
                shared_smoothed_rsi, shared_smoothed_atr_rsi, qqe_factor_1
            )

            secondary_trend = build_qqe_trend(
                shared_smoothed_rsi, shared_smoothed_atr_rsi, qqe_factor_2
            )

        # ----------------------------------------------
        # 情况1B：平滑周期不同
        # ----------------------------------------------

        else:

            # 共享原始RSI，分别计算平滑RSI和ATR
            primary_smoothed_rsi, primary_smoothed_atr_rsi = (
                calc_qqe_components_from_rsi(shared_rsi, rsi_len_1, rsi_smooth_1)
            )

            secondary_smoothed_rsi, secondary_smoothed_atr_rsi = (
                calc_qqe_components_from_rsi(shared_rsi, rsi_len_2, rsi_smooth_2)
            )

            primary_rsi = primary_smoothed_rsi
            secondary_rsi = secondary_smoothed_rsi

            primary_trend = build_qqe_trend(
                primary_smoothed_rsi, primary_smoothed_atr_rsi, qqe_factor_1
            )

            secondary_trend = build_qqe_trend(
                secondary_smoothed_rsi, secondary_smoothed_atr_rsi, qqe_factor_2
            )

    # ------------------------------------------------------
    # 情况2：主次RSI周期不同
    # ------------------------------------------------------

    else:

        # 两套QQE完全独立计算
        primary_smoothed_rsi, primary_smoothed_atr_rsi = calc_qqe_components(
            src, rsi_len_1, rsi_smooth_1
        )

        secondary_smoothed_rsi, secondary_smoothed_atr_rsi = calc_qqe_components(
            src, rsi_len_2, rsi_smooth_2
        )

        primary_rsi = primary_smoothed_rsi
        secondary_rsi = secondary_smoothed_rsi

        primary_trend = build_qqe_trend(
            primary_smoothed_rsi, primary_smoothed_atr_rsi, qqe_factor_1
        )

        secondary_trend = build_qqe_trend(
            secondary_smoothed_rsi, secondary_smoothed_atr_rsi, qqe_factor_2
        )

    # ======================================================
    # 十、Primary QQE布林带
    # ======================================================

    primary_shifted = primary_trend - 50.0

    bb_basis = sma(primary_shifted, bb_len)

    bb_dev = stdp(primary_shifted, bb_len) * bb_mult

    bb_upper = bb_basis + bb_dev
    bb_lower = bb_basis - bb_dev

    # ======================================================
    # 十一、QQE能量柱
    # ======================================================

    sec_rsi_shifted = secondary_rsi - 50.0

    pri_rsi_shifted = primary_rsi - 50.0

    # 蓝色信号
    qqe_up = (sec_rsi_shifted > threshold_2) & (pri_rsi_shifted > bb_upper)

    # 红色信号
    qqe_down = (sec_rsi_shifted < -threshold_2) & (pri_rsi_shifted < bb_lower)

    # 灰色基础柱
    qqe_base = ~(qqe_up | qqe_down)

    # 三色柱体
    qqe_hist_color = iff(
        qqe_up,
        Color.hex("00C3FF"),
        iff(qqe_down, Color.hex("FF0062"), Color.hex("707070")),
    )

    # 保持原版：始终绘制次级RSI柱体
    qqe_hist = sec_rsi_shifted

    # ======================================================
    # 十二、绘图：THS顶底先机
    # ======================================================

    plot("THS Wave", ths_wave, color=Color.hex("2962FF"), linewidth=2)

    plot("THS Segment", ths_seg, color=Color.hex("FF9800"), linewidth=2)

    # ======================================================
    # 十三、绘图：QQE MOD
    # ======================================================

    plot(
        "QQE MOD Histogram",
        qqe_hist,
        color=qqe_hist_color,
        style=Line.histogram,
        linewidth=6,
    )

    # ======================================================
    # 十四、零轴及参考线
    # ======================================================

    plot_hline("Zero Axis", 0)

    plot_hline("Upper 30", 30)

    plot_hline("Lower -30", -30)

    # ======================================================
    # 十五、抄底 / 逃顶文字标记
    # ======================================================

    plot_text("Bottom Label", bottom_signal, -35, "抄底", Color.hex("00C853"), 2)

    plot_text("Top Label", top_signal, 35, "逃顶", Color.hex("FF1744"), 2)

    # ======================================================
    # 十六、信号输出
    # ======================================================

    output_parameter(
        THS_WAVE=ths_wave,
        THS_SEG=ths_seg,
        BOTTOM_SIGNAL=bottom_signal,
        TOP_SIGNAL=top_signal,
        PRIMARY_RSI=primary_rsi,
        SECONDARY_RSI=secondary_rsi,
        PRIMARY_TREND=primary_trend,
        SECONDARY_TREND=secondary_trend,
        BB_UPPER=bb_upper,
        BB_LOWER=bb_lower,
        QQE_UP=qqe_up,
        QQE_DOWN=qqe_down,
        QQE_BASE=qqe_base,
    )
