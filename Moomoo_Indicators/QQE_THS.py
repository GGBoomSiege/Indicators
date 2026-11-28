
# ==========================================================
# 顶底先机 + QQE MOD (0-Axis Resonance) V2
# Futu Python
# ==========================================================

indicator('QQE_THS', '顶底先机 + QQE MOD', False)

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
    # 使用 Wilder 递归平滑实现同花顺 SMA(x,n,1)
    return smma(x, n, 1)


# ==========================================================
# 三、RSI 计算
# ==========================================================

def calc_rsi_series(src, n):

    diff = src - src.ref(1)

    up = iff(diff > 0, diff, 0)
    down = iff(diff < 0, -diff, 0)

    avg_up = smma(up, n, 1)
    avg_down = smma(down, n, 1)

    total = avg_up + avg_down

    rsi = iff(
        total > 0,
        100.0 * avg_up / total,
        50.0
    )

    return rsi


# ==========================================================
# 四、QQE 计算
# ==========================================================

def calc_qqe(src, rsi_len, smooth_len, qqe_factor):

    wilders_len = rsi_len * 2 - 1

    # RSI
    rsi = calc_rsi_series(src, rsi_len)

    # 平滑 RSI
    smoothed_rsi = ema(rsi, smooth_len)

    # RSI ATR
    atr_rsi = abs(
        smoothed_rsi - smoothed_rsi.ref(1)
    )

    smoothed_atr_rsi = ema(
        atr_rsi,
        wilders_len
    )

    dynamic_atr_rsi = smoothed_atr_rsi * qqe_factor

    # 原始 QQE 上下轨
    new_long = smoothed_rsi - dynamic_atr_rsi
    new_short = smoothed_rsi + dynamic_atr_rsi

    # 前一根 K 线的上下轨
    prev_long = new_long.ref(1)
    prev_short = new_short.ref(1)

    # 趋势交叉
    cross_short = cross_up(
        smoothed_rsi,
        prev_short
    )

    cross_long = cross_down(
        smoothed_rsi,
        prev_long
    )

    # 趋势状态
    trend_event = cross_short | cross_long

    trend_value = iff(
        cross_short,
        1,
        -1
    )

    trend_direction = value_when(
        trend_event,
        trend_value
    )

    qqe_trend_line = iff(
        trend_direction == 1,
        new_long,
        new_short
    )

    return qqe_trend_line, smoothed_rsi


# ==========================================================
# 五、用户参数
# ==========================================================

if __name__ == '__main__':

    # ------------------------------
    # THS 顶底先机参数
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
    # THS 信号阈值
    # ------------------------------

    bottom_level = input_parameter("抄底阈值", -20)
    top_level = input_parameter("逃顶阈值", 20)


    src = close()


    # ======================================================
    # 六、同花顺顶底先机计算
    # ======================================================

    lowest_price = llv(
        low(),
        ths_length
    )

    highest_price = hhv(
        high(),
        ths_length
    )

    price_range = highest_price - lowest_price

    var1 = iff(
        price_range > 0,
        (src - lowest_price) / price_range * 100,
        50
    )

    # 同花顺三次递归 SMA
    var2 = sma_ths(var1, ths_wave_length)

    var3 = sma_ths(var2, ths_wave_length)

    var4 = sma_ths(var3, ths_seg_length)

    # 零轴化
    ths_wave = var3 - 50
    ths_seg = var4 - 50


    # ======================================================
    # 七、顶底信号
    # ======================================================

    # 抄底：波上穿段，且波低于负阈值
    bottom_signal = (cross_up(ths_wave, ths_seg)&(ths_wave < bottom_level))

    # 逃顶：波下穿段，且波高于正阈值
    top_signal = (cross_down(ths_wave, ths_seg)&(ths_wave > top_level))


    # ======================================================
    # 八、Primary QQE
    # ======================================================

    primary_trend, primary_rsi = calc_qqe(
        src,
        rsi_len_1,
        rsi_smooth_1,
        qqe_factor_1
    )


    # ======================================================
    # 九、Secondary QQE
    # ======================================================

    secondary_trend, secondary_rsi = calc_qqe(
        src,
        rsi_len_2,
        rsi_smooth_2,
        qqe_factor_2
    )


    # ======================================================
    # 十、Primary QQE 布林带
    # ======================================================

    primary_shifted = primary_trend - 50.0

    bb_basis = sma(
        primary_shifted,
        bb_len
    )

    bb_dev = stdp(
        primary_shifted,
        bb_len
    ) * bb_mult

    bb_upper = bb_basis + bb_dev
    bb_lower = bb_basis - bb_dev


    # ======================================================
    # 十一、QQE 能量柱
    # ======================================================

    sec_rsi_shifted = secondary_rsi - 50.0

    pri_rsi_shifted = primary_rsi - 50.0

    # 蓝色信号
    qqe_up = ((sec_rsi_shifted > threshold_2)&(pri_rsi_shifted > bb_upper))

    # 红色信号
    qqe_down = ((sec_rsi_shifted < -threshold_2)&(pri_rsi_shifted < bb_lower))

    # 灰色基础柱
    qqe_base = ~(qqe_up | qqe_down)

    # 三色柱体
    qqe_hist_color = iff(
        qqe_up,
        Color.hex('00C3FF'),
        iff(
            qqe_down,
            Color.hex('FF0062'),
            Color.hex('707070')
        )
    )

    # 严格按照 TradingView 原版，始终绘制次级 RSI 柱体
    qqe_hist = sec_rsi_shifted


    # ======================================================
    # 十二、绘图：THS 顶底先机
    # ======================================================

    plot(
        'THS Wave',
        ths_wave,
        color=Color.hex('2962FF'),
        linewidth=2
    )

    plot(
        'THS Segment',
        ths_seg,
        color=Color.hex('FF9800'),
        linewidth=2
    )


    # ======================================================
    # 十三、绘图：QQE MOD
    # ======================================================

    plot(
        'QQE MOD Histogram',
        qqe_hist,
        color=qqe_hist_color,
        style=Line.histogram,
        linewidth=6
    )


    # ======================================================
    # 十四、零轴及参考线
    # ======================================================

    plot_hline('Zero Axis', 0)

    plot_hline('Upper 30', 30)

    plot_hline('Lower -30', -30)



    # ======================================================
    # 十五、抄底 / 逃顶文字标记
    # ======================================================



    # 抄底标记：绿色，显示在 -35 位置
    plot_text(
        'Bottom Label',
        bottom_signal,
        -35,
        '抄底',
        Color.hex('00C853'),
        2
    )

    # 逃顶标记：红色，显示在 +35 位置
    plot_text(
        'Top Label',
        top_signal,
        35,
        '逃顶',
        Color.hex('FF1744'),
        2
    )


    # ======================================================
    # 十五、信号输出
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
        QQE_BASE=qqe_base
    )
