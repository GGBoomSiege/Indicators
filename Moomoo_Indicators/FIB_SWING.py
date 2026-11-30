
# ==========================================================
# FIB_SWING V4.1 - Multi-Swing Fibonacci
# 富途牛牛 Python
#
# V4.1 功能：
# 1. 保留 V3 原有 ATR + Deviation 摆动点识别
# 2. 高低点交替确认
# 3. 自动识别最近三个有效波段
# 4. 每组独立计算 Fibonacci 回撤与扩展
# 5. 历史 Fibonacci 水平线保留
# 6. 每组水平线从波段起点延伸至最新K线
# 7. 最多显示三组，共33条 Fibonacci 水平线
# ==========================================================

indicator('FIB_SWING', 'FIBs 自动斐波那契 V4.1', True)

from fta import smma
from ftool import iff, bars_count


# ==========================================================
# 一、用户参数
# ==========================================================

atr_length = input_parameter("ATR周期", 10)
deviation = input_parameter("Deviation", 3)
depth = input_parameter("Depth", 11)

radius = max(1, int(depth / 2))

# ------------------------------
# Fibonacci 分组显示开关
# ------------------------------

show_g1 = input_parameter("显示G1（最新波段）", True)
show_g2 = input_parameter("显示G2（第二波段）", True)
show_g3 = input_parameter("显示G3（第三波段）", True)


# ==========================================================
# 二、基础数据
# ==========================================================

c = close()
h = high()
l = low()

n = len(c)

bar_index = bars_count(c) - 1


# ==========================================================
# 三、ATR计算
# ==========================================================

prev_close = c.ref(1)

tr1 = h - l
tr2 = abs(h - prev_close)
tr3 = abs(l - prev_close)

tr = iff(
    tr1 >= tr2,
    iff(tr1 >= tr3, tr1, tr3),
    iff(tr2 >= tr3, tr2, tr3)
)

atr = smma(tr, atr_length, 1)


# ==========================================================
# 四、转换为Python列表
# ==========================================================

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
# 五、初始化摆动点
# ==========================================================

high_pivot = [0.0] * n
low_pivot = [0.0] * n

last_type = 0
last_price = 0.0
last_index = -1


# ==========================================================
# 六、摆动点识别（保持V3逻辑）
# ==========================================================

for i in range(radius, n - radius):

    confirm_index = i + radius

    current_high = high_values[i]
    current_low = low_values[i]

    left_high = max(
        high_values[i-radius:i]
    )

    right_high = max(
        high_values[i+1:i+radius+1]
    )

    left_low = min(
        low_values[i-radius:i]
    )

    right_low = min(
        low_values[i+1:i+radius+1]
    )

    is_high = ( current_high >= left_high and current_high > right_high )

    is_low = ( current_low <= left_low and current_low < right_low )

    if is_high and is_low:
        continue

    if not is_high and not is_low:
        continue

    if is_high:
        candidate_type = 1
        candidate_price = current_high
    else:
        candidate_type = -1
        candidate_price = current_low

    # ATR反转阈值
    current_close = close_values[confirm_index]
    current_atr = atr_values[confirm_index]

    if current_close > 0 and current_atr == current_atr:

        threshold = (
            current_atr / current_close * 100 * deviation
        )

    else:
        threshold = 0.0

    # 第一个摆动点
    if last_type == 0:

        if candidate_type == 1:
            high_pivot[i] = candidate_price
        else:
            low_pivot[i] = candidate_price

        last_type = candidate_type
        last_price = candidate_price
        last_index = i

        continue

    # 同方向：只保留更极端的极值
    if candidate_type == last_type:

        replace = False

        if candidate_type == 1:

            if candidate_price > last_price:
                replace = True

        else:

            if candidate_price < last_price:
                replace = True

        if replace:

            if last_type == 1:
                high_pivot[last_index] = 0.0
            else:
                low_pivot[last_index] = 0.0

            if candidate_type == 1:
                high_pivot[i] = candidate_price
            else:
                low_pivot[i] = candidate_price

            last_price = candidate_price
            last_index = i

        continue

    # 反方向：检查价格变化幅度
    if last_price > 0:

        swing_change = ( abs(candidate_price - last_price) / last_price * 100 )

    else:
        swing_change = 0.0

    if swing_change < threshold:
        continue

    # 确认新的反向摆动点
    if candidate_type == 1:
        high_pivot[i] = candidate_price
    else:
        low_pivot[i] = candidate_price

    last_type = candidate_type
    last_price = candidate_price
    last_index = i


# ==========================================================
# 七、提取全部有效摆动点
# ==========================================================

pivot_points = []

for i in range(n):

    if high_pivot[i] > 0:

        pivot_points.append(
            (i, high_pivot[i], 1)
        )

    elif low_pivot[i] > 0:

        pivot_points.append(
            (i, low_pivot[i], -1)
        )


# ==========================================================
# 八、提取最近三组有效波段
# ==========================================================

# offset:
# 0 = 最新波段
# 1 = 上一组波段
# 2 = 上上组波段

def get_swing_group(offset):

    if len(pivot_points) < offset + 2:

        return (
            False,
            0,
            0.0,
            0.0,
            0,
            [0.0] * 11
        )

    point_a = pivot_points[-(offset + 2)]
    point_b = pivot_points[-(offset + 1)]

    start_index = point_a[0]

    fib_a = point_a[1]
    fib_b = point_b[1]

    direction = 0

    if fib_b > fib_a:
        direction = 1

    elif fib_b < fib_a:
        direction = -1

    swing_range = abs(fib_b - fib_a)

    valid = ( swing_range > 0 and start_index < n )

    if not valid:

        return (
            False,
            start_index,
            fib_a,
            fib_b,
            direction,
            [0.0] * 11
        )

    # Fibonacci回撤
    fib_0 = fib_b

    fib_236 = fib_b + (fib_a - fib_b) * 0.236

    fib_382 = fib_b + (fib_a - fib_b) * 0.382

    fib_500 = fib_b + (fib_a - fib_b) * 0.500

    fib_618 = fib_b + (fib_a - fib_b) * 0.618

    fib_786 = fib_b + (fib_a - fib_b) * 0.786

    fib_1000 = fib_a

    # Fibonacci扩展
    fib_1272 = fib_a + (fib_b - fib_a) * 1.272

    fib_1618 = fib_a + (fib_b - fib_a) * 1.618

    fib_2000 = fib_a + (fib_b - fib_a) * 2.000

    fib_2618 = fib_a + (fib_b - fib_a) * 2.618

    levels = [
        fib_0,
        fib_236,
        fib_382,
        fib_500,
        fib_618,
        fib_786,
        fib_1000,
        fib_1272,
        fib_1618,
        fib_2000,
        fib_2618
    ]

    return (
        True,
        start_index,
        fib_a,
        fib_b,
        direction,
        levels
    )


# ==========================================================
# 九、获取三组波段数据
# ==========================================================

g1_valid, g1_start, g1_a, g1_b, g1_dir, g1_levels = get_swing_group(0)

g2_valid, g2_start, g2_a, g2_b, g2_dir, g2_levels = get_swing_group(1)

g3_valid, g3_start, g3_a, g3_b, g3_dir, g3_levels = get_swing_group(2)


# ==========================================================
# 十、Fibonacci水平线Sequence构建
# ==========================================================

def build_fib_line(level, start_index, valid):

    if not valid:
        return c * float('nan')

    result = c * float('nan')

    for i in range(start_index, n):

        result = iff(
            bar_index == i,
            level,
            result
        )

    return result


# ==========================================================
# 十一、第一组 Fibonacci（最新）
# ==========================================================

G1_FIB_0 = build_fib_line(g1_levels[0], g1_start, g1_valid)
G1_FIB_236 = build_fib_line(g1_levels[1], g1_start, g1_valid)
G1_FIB_382 = build_fib_line(g1_levels[2], g1_start, g1_valid)
G1_FIB_500 = build_fib_line(g1_levels[3], g1_start, g1_valid)
G1_FIB_618 = build_fib_line(g1_levels[4], g1_start, g1_valid)
G1_FIB_786 = build_fib_line(g1_levels[5], g1_start, g1_valid)
G1_FIB_1000 = build_fib_line(g1_levels[6], g1_start, g1_valid)

G1_FIB_1272 = build_fib_line(g1_levels[7], g1_start, g1_valid)
G1_FIB_1618 = build_fib_line(g1_levels[8], g1_start, g1_valid)
G1_FIB_2000 = build_fib_line(g1_levels[9], g1_start, g1_valid)
G1_FIB_2618 = build_fib_line(g1_levels[10], g1_start, g1_valid)


# ==========================================================
# 十二、第二组 Fibonacci（上一组）
# ==========================================================

G2_FIB_0 = build_fib_line(g2_levels[0], g2_start, g2_valid)
G2_FIB_236 = build_fib_line(g2_levels[1], g2_start, g2_valid)
G2_FIB_382 = build_fib_line(g2_levels[2], g2_start, g2_valid)
G2_FIB_500 = build_fib_line(g2_levels[3], g2_start, g2_valid)
G2_FIB_618 = build_fib_line(g2_levels[4], g2_start, g2_valid)
G2_FIB_786 = build_fib_line(g2_levels[5], g2_start, g2_valid)
G2_FIB_1000 = build_fib_line(g2_levels[6], g2_start, g2_valid)

G2_FIB_1272 = build_fib_line(g2_levels[7], g2_start, g2_valid)
G2_FIB_1618 = build_fib_line(g2_levels[8], g2_start, g2_valid)
G2_FIB_2000 = build_fib_line(g2_levels[9], g2_start, g2_valid)
G2_FIB_2618 = build_fib_line(g2_levels[10], g2_start, g2_valid)


# ==========================================================
# 十三、第三组 Fibonacci（上上组）
# ==========================================================

G3_FIB_0 = build_fib_line(g3_levels[0], g3_start, g3_valid)
G3_FIB_236 = build_fib_line(g3_levels[1], g3_start, g3_valid)
G3_FIB_382 = build_fib_line(g3_levels[2], g3_start, g3_valid)
G3_FIB_500 = build_fib_line(g3_levels[3], g3_start, g3_valid)
G3_FIB_618 = build_fib_line(g3_levels[4], g3_start, g3_valid)
G3_FIB_786 = build_fib_line(g3_levels[5], g3_start, g3_valid)
G3_FIB_1000 = build_fib_line(g3_levels[6], g3_start, g3_valid)

G3_FIB_1272 = build_fib_line(g3_levels[7], g3_start, g3_valid)
G3_FIB_1618 = build_fib_line(g3_levels[8], g3_start, g3_valid)
G3_FIB_2000 = build_fib_line(g3_levels[9], g3_start, g3_valid)
G3_FIB_2618 = build_fib_line(g3_levels[10], g3_start, g3_valid)


# ==========================================================
# 十四、摆动点Sequence
# ==========================================================

high_result = c * float('nan')
low_result = c * float('nan')

for i in range(n):

    if high_pivot[i] > 0:

        high_result = iff(
            bar_index == i,
            high_pivot[i],
            high_result
        )

    if low_pivot[i] > 0:

        low_result = iff(
            bar_index == i,
            low_pivot[i],
            low_result
        )
        
# ==========================================================
# 十四.5、显示控制
# ==========================================================

# 构造布尔 Sequence
show_g1_seq = (c * 0) == (c * 0) if show_g1 else (c * 0) != (c * 0)
show_g2_seq = (c * 0) == (c * 0) if show_g2 else (c * 0) != (c * 0)
show_g3_seq = (c * 0) == (c * 0) if show_g3 else (c * 0) != (c * 0)

# 或者更简洁的写法（如果上面不行再试这个）：
# show_g1_seq = c == c if show_g1 else c != c

# G1 显示控制
G1_FIB_0_SHOW    = iff(show_g1_seq, G1_FIB_0,    c * float('nan'))
G1_FIB_236_SHOW  = iff(show_g1_seq, G1_FIB_236,  c * float('nan'))
G1_FIB_382_SHOW  = iff(show_g1_seq, G1_FIB_382,  c * float('nan'))
G1_FIB_500_SHOW  = iff(show_g1_seq, G1_FIB_500,  c * float('nan'))
G1_FIB_618_SHOW  = iff(show_g1_seq, G1_FIB_618,  c * float('nan'))
G1_FIB_786_SHOW  = iff(show_g1_seq, G1_FIB_786,  c * float('nan'))
G1_FIB_1000_SHOW = iff(show_g1_seq, G1_FIB_1000, c * float('nan'))
G1_FIB_1272_SHOW = iff(show_g1_seq, G1_FIB_1272, c * float('nan'))
G1_FIB_1618_SHOW = iff(show_g1_seq, G1_FIB_1618, c * float('nan'))
G1_FIB_2000_SHOW = iff(show_g1_seq, G1_FIB_2000, c * float('nan'))
G1_FIB_2618_SHOW = iff(show_g1_seq, G1_FIB_2618, c * float('nan'))

# G2 显示控制
G2_FIB_0_SHOW    = iff(show_g2_seq, G2_FIB_0,    c * float('nan'))
G2_FIB_236_SHOW  = iff(show_g2_seq, G2_FIB_236,  c * float('nan'))
G2_FIB_382_SHOW  = iff(show_g2_seq, G2_FIB_382,  c * float('nan'))
G2_FIB_500_SHOW  = iff(show_g2_seq, G2_FIB_500,  c * float('nan'))
G2_FIB_618_SHOW  = iff(show_g2_seq, G2_FIB_618,  c * float('nan'))
G2_FIB_786_SHOW  = iff(show_g2_seq, G2_FIB_786,  c * float('nan'))
G2_FIB_1000_SHOW = iff(show_g2_seq, G2_FIB_1000, c * float('nan'))
G2_FIB_1272_SHOW = iff(show_g2_seq, G2_FIB_1272, c * float('nan'))
G2_FIB_1618_SHOW = iff(show_g2_seq, G2_FIB_1618, c * float('nan'))
G2_FIB_2000_SHOW = iff(show_g2_seq, G2_FIB_2000, c * float('nan'))
G2_FIB_2618_SHOW = iff(show_g2_seq, G2_FIB_2618, c * float('nan'))

# G3 显示控制
G3_FIB_0_SHOW    = iff(show_g3_seq, G3_FIB_0,    c * float('nan'))
G3_FIB_236_SHOW  = iff(show_g3_seq, G3_FIB_236,  c * float('nan'))
G3_FIB_382_SHOW  = iff(show_g3_seq, G3_FIB_382,  c * float('nan'))
G3_FIB_500_SHOW  = iff(show_g3_seq, G3_FIB_500,  c * float('nan'))
G3_FIB_618_SHOW  = iff(show_g3_seq, G3_FIB_618,  c * float('nan'))
G3_FIB_786_SHOW  = iff(show_g3_seq, G3_FIB_786,  c * float('nan'))
G3_FIB_1000_SHOW = iff(show_g3_seq, G3_FIB_1000, c * float('nan'))
G3_FIB_1272_SHOW = iff(show_g3_seq, G3_FIB_1272, c * float('nan'))
G3_FIB_1618_SHOW = iff(show_g3_seq, G3_FIB_1618, c * float('nan'))
G3_FIB_2000_SHOW = iff(show_g3_seq, G3_FIB_2000, c * float('nan'))
G3_FIB_2618_SHOW = iff(show_g3_seq, G3_FIB_2618, c * float('nan'))


# ==========================================================
# 十五、绘制摆动点
# ==========================================================

plot(
    'Swing High',
    high_result,
    color=Color.hex('FF1744'),
    linewidth=2
)

plot(
    'Swing Low',
    low_result,
    color=Color.hex('00C853'),
    linewidth=2
)


# ==========================================================
# 十六、绘制第一组 Fibonacci（最新）
# ==========================================================

plot('G1 FIB 0', G1_FIB_0_SHOW, color=Color.hex('787b86'), linewidth=2)
plot('G1 FIB 0.236', G1_FIB_236_SHOW, color=Color.hex('f44336'), linewidth=2)
plot('G1 FIB 0.382', G1_FIB_382_SHOW, color=Color.hex('81c784'), linewidth=2)
plot('G1 FIB 0.5', G1_FIB_500_SHOW, color=Color.hex('4caf50'), linewidth=2)
plot('G1 FIB 0.618', G1_FIB_618_SHOW, color=Color.hex('009688'), linewidth=2)
plot('G1 FIB 0.786', G1_FIB_786_SHOW, color=Color.hex('64b5f6'), linewidth=2)
plot('G1 FIB 1.0', G1_FIB_1000_SHOW, color=Color.hex('787b86'), linewidth=2)

plot('G1 EXT 1.272', G1_FIB_1272_SHOW, color=Color.hex('81c784'), linewidth=2)
plot('G1 EXT 1.618', G1_FIB_1618_SHOW, color=Color.hex('2196f3'), linewidth=2)
plot('G1 EXT 2.0', G1_FIB_2000_SHOW, color=Color.hex('f44336'), linewidth=2)
plot('G1 EXT 2.618', G1_FIB_2618_SHOW, color=Color.hex('f44336'), linewidth=2)


# ==========================================================
# 十七、绘制第二组 Fibonacci（上一组）
# ==========================================================

plot('G2 FIB 0', G2_FIB_0_SHOW, color=Color.hex('787b86'), linewidth=1)
plot('G2 FIB 0.236', G2_FIB_236_SHOW, color=Color.hex('f44336'), linewidth=1)
plot('G2 FIB 0.382', G2_FIB_382_SHOW, color=Color.hex('81c784'), linewidth=1)
plot('G2 FIB 0.5', G2_FIB_500_SHOW, color=Color.hex('4caf50'), linewidth=1)
plot('G2 FIB 0.618', G2_FIB_618_SHOW, color=Color.hex('009688'), linewidth=1)
plot('G2 FIB 0.786', G2_FIB_786_SHOW, color=Color.hex('64b5f6'), linewidth=1)
plot('G2 FIB 1.0', G2_FIB_1000_SHOW, color=Color.hex('787b86'), linewidth=1)

plot('G2 EXT 1.272', G2_FIB_1272_SHOW, color=Color.hex('81c784'), linewidth=1)
plot('G2 EXT 1.618', G2_FIB_1618_SHOW, color=Color.hex('2196f3'), linewidth=1)
plot('G2 EXT 2.0', G2_FIB_2000_SHOW, color=Color.hex('f44336'), linewidth=1)
plot('G2 EXT 2.618', G2_FIB_2618_SHOW, color=Color.hex('f44336'), linewidth=1)


# ==========================================================
# 十八、绘制第三组 Fibonacci（上上组）
# ==========================================================

plot('G3 FIB 0', G3_FIB_0_SHOW, color=Color.hex('787b86'), linewidth=1)
plot('G3 FIB 0.236', G3_FIB_236_SHOW, color=Color.hex('f44336'), linewidth=1)
plot('G3 FIB 0.382', G3_FIB_382_SHOW, color=Color.hex('81c784'), linewidth=1)
plot('G3 FIB 0.5', G3_FIB_500_SHOW, color=Color.hex('4caf50'), linewidth=1)
plot('G3 FIB 0.618', G3_FIB_618_SHOW, color=Color.hex('009688'), linewidth=1)
plot('G3 FIB 0.786', G3_FIB_786_SHOW, color=Color.hex('64b5f6'), linewidth=1)
plot('G3 FIB 1.0', G3_FIB_1000_SHOW, color=Color.hex('787b86'), linewidth=1)

plot('G3 EXT 1.272', G3_FIB_1272_SHOW, color=Color.hex('81c784'), linewidth=1)
plot('G3 EXT 1.618', G3_FIB_1618_SHOW, color=Color.hex('2196f3'), linewidth=1)
plot('G3 EXT 2.0', G3_FIB_2000_SHOW, color=Color.hex('f44336'), linewidth=1)
plot('G3 EXT 2.618', G3_FIB_2618_SHOW, color=Color.hex('f44336'), linewidth=1)


# ==========================================================
# 十九、输出参数
# ==========================================================

# 摆动点
swing_high_series = high_result
swing_low_series = low_result

# 第一组波段参数
g1_a_series = c * 0 + g1_a
g1_b_series = c * 0 + g1_b
g1_direction_series = c * 0 + g1_dir

# 第二组波段参数
g2_a_series = c * 0 + g2_a
g2_b_series = c * 0 + g2_b
g2_direction_series = c * 0 + g2_dir

# 第三组波段参数
g3_a_series = c * 0 + g3_a
g3_b_series = c * 0 + g3_b
g3_direction_series = c * 0 + g3_dir

output_parameter(

    SWING_HIGH=swing_high_series,
    SWING_LOW=swing_low_series,

    G1_SWING_A=g1_a_series,
    G1_SWING_B=g1_b_series,
    G1_DIRECTION=g1_direction_series,

    G2_SWING_A=g2_a_series,
    G2_SWING_B=g2_b_series,
    G2_DIRECTION=g2_direction_series,

    G3_SWING_A=g3_a_series,
    G3_SWING_B=g3_b_series,
    G3_DIRECTION=g3_direction_series,

    G1_FIB_0=G1_FIB_0,
    G1_FIB_236=G1_FIB_236,
    G1_FIB_382=G1_FIB_382,
    G1_FIB_500=G1_FIB_500,
    G1_FIB_618=G1_FIB_618,
    G1_FIB_786=G1_FIB_786,
    G1_FIB_1000=G1_FIB_1000,
    G1_FIB_1272=G1_FIB_1272,
    G1_FIB_1618=G1_FIB_1618,
    G1_FIB_2000=G1_FIB_2000,
    G1_FIB_2618=G1_FIB_2618,

    G2_FIB_0=G2_FIB_0,
    G2_FIB_236=G2_FIB_236,
    G2_FIB_382=G2_FIB_382,
    G2_FIB_500=G2_FIB_500,
    G2_FIB_618=G2_FIB_618,
    G2_FIB_786=G2_FIB_786,
    G2_FIB_1000=G2_FIB_1000,
    G2_FIB_1272=G2_FIB_1272,
    G2_FIB_1618=G2_FIB_1618,
    G2_FIB_2000=G2_FIB_2000,
    G2_FIB_2618=G2_FIB_2618,

    G3_FIB_0=G3_FIB_0,
    G3_FIB_236=G3_FIB_236,
    G3_FIB_382=G3_FIB_382,
    G3_FIB_500=G3_FIB_500,
    G3_FIB_618=G3_FIB_618,
    G3_FIB_786=G3_FIB_786,
    G3_FIB_1000=G3_FIB_1000,
    G3_FIB_1272=G3_FIB_1272,
    G3_FIB_1618=G3_FIB_1618,
    G3_FIB_2000=G3_FIB_2000,
    G3_FIB_2618=G3_FIB_2618,

    ATR=atr
)
