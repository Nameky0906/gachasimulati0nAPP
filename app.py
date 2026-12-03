import random
import statistics
import streamlit as st

# ==================================================
# 頁面設定
# ==================================================
st.set_page_config(
    page_title="GACHA 卡池模擬器",
    page_icon="🎰",
    layout="wide"
)

st.title("🎰 GACHA 卡池模擬器")
st.caption("比較一般卡池與特殊卡池，估算達成 25 顆寶石所需成本。")

# ==================================================
# 模擬設定
# ==================================================
TARGET_GEMS = 25


def percentile(data, p):
    arr = sorted(data)
    index = max(0, min(len(arr) - 1, int(len(arr) * p + 0.999999) - 1))
    return arr[index]


# ==================================================
# 第一池：一般卡池
# ==================================================
def simulate_pool1(start_progress, current_gems):
    gems = current_gems
    paid = 0
    actual = 0
    free_queue = 0
    pity_miss = 0
    cycle_progress = start_progress
    free_count = 0
    physical_prize = 0

    while gems < TARGET_GEMS:
        if free_queue > 0:
            free_queue -= 1
        else:
            paid += 1

        actual += 1

        if pity_miss == 49:
            gems += 1
            pity_miss = 0
        else:
            r = random.random()

            if r < 0.025:
                gems += 1
                pity_miss = 0
            elif r < 0.0251:
                gems += 25
                pity_miss = 0
            elif r < 0.0281:
                physical_prize += 1
                pity_miss += 1
            elif r < 0.0381:
                free_queue += 3
                free_count += 1
                pity_miss += 1
            elif r < 0.0411:
                # 保留你目前程式中的額外規則：0.3% 中 5 顆寶石
                gems += 5
                pity_miss = 0
            else:
                pity_miss += 1

        cycle_progress += 1
        if cycle_progress == 20:
            gems += 1
        elif cycle_progress == 40:
            gems += 1
        elif cycle_progress == 60:
            gems += 2
            cycle_progress = 0

    return {
        "paid": paid,
        "actual": actual,
        "cost": paid,
        "free": free_count,
        "gems": gems,
        "physical_prize": physical_prize
    }


# ==================================================
# 第二池：特殊卡池
# ==================================================
def simulate_pool2():
    gems = 0
    paid = 0
    free_count = 0

    while gems < TARGET_GEMS:
        paid += 1

        if random.random() < 0.013:
            free_count += 1

        jackpot = random.random() < 0.001

        if paid == 100:
            gems += 1

        if jackpot:
            gems += 25
            break

        if paid == 120:
            gems += 25
            break

    cost = max(0, paid * 2 - free_count * 3)

    return {
        "paid": paid,
        "actual": paid,
        "cost": cost,
        "free": free_count,
        "gems": gems
    }


# ==================================================
# 統計
# ==================================================
def summarize(results, include_prize=False):
    paid = [x["paid"] for x in results]
    actual = [x["actual"] for x in results]
    cost = [x["cost"] for x in results]
    free = [x["free"] for x in results]

    summary = {
        "模擬次數": f"{len(results):,}",
        "平均付費抽數": f"{statistics.mean(paid):.2f}",
        "平均實際抽數": f"{statistics.mean(actual):.2f}",
        "平均成本等值": f"{statistics.mean(cost):.2f}",
        "平均免費觸發": f"{statistics.mean(free):.2f}",
        "P50": f"{percentile(cost, 0.50):.2f}",
        "P75": f"{percentile(cost, 0.75):.2f}",
        "P90": f"{percentile(cost, 0.90):.2f}",
        "P95": f"{percentile(cost, 0.95):.2f}",
        "P99": f"{percentile(cost, 0.99):.2f}",
        "模擬中最差成本": f"{max(cost):.2f}",
    }

    if include_prize:
        counts = [x["physical_prize"] for x in results]
        summary.update({
            "實體大獎每抽機率": "0.30%",
            "實體大獎平均次數": f"{statistics.mean(counts):.4f}",
            "實體大獎累積次數": f"{sum(counts):,}",
            "至少中一次實體大獎": f"{sum(x > 0 for x in counts) / len(counts) * 100:.2f}%"
        })

    return summary


# ==================================================
# 網頁操作介面
# ==================================================
with st.sidebar:
    st.header("模擬設定")
    start_progress = st.number_input(
        "一般卡池目前循環進度（0～59）",
        min_value=0, max_value=59, value=0, step=1
    )
    current_gems = st.number_input(
        "一般卡池目前持有寶石數量",
        min_value=0, value=0, step=1
    )
    simulations = st.select_slider(
        "模擬次數",
        options=[1000, 5000, 10000, 50000, 100000],
        value=10000,
        format_func=lambda x: f"{x:,} 次"
    )
    seed_mode = st.selectbox(
        "亂數模式",
        ["每次隨機", "固定 Seed（方便重現）"]
    )
    seed_value = 20261203
    if seed_mode == "固定 Seed（方便重現）":
        seed_value = st.number_input("Seed", min_value=0, value=20261203, step=1)

    run_button = st.button("開始模擬", type="primary", use_container_width=True)

st.info(
    "一般卡池依照側邊欄的循環進度與現有寶石開始；特殊卡池則每次從 0 顆寶石、0 抽開始。"
)

if run_button:
    if seed_mode == "固定 Seed（方便重現）":
        random.seed(int(seed_value))
    else:
        random.seed()

    with st.spinner("正在進行模擬，請稍候..."):
        pool1_results = [
            simulate_pool1(int(start_progress), int(current_gems))
            for _ in range(int(simulations))
        ]
        pool2_results = [
            simulate_pool2()
            for _ in range(int(simulations))
        ]

        data1 = summarize(pool1_results, include_prize=True)
        data2 = summarize(pool2_results, include_prize=False)

    st.success("模擬完成！")

    st.subheader("兩種卡池結果比較")
    left, right = st.columns(2, gap="large")

    with left:
        st.markdown("### 🟦 第一池：一般卡池")
        st.metric("平均成本等值", data1["平均成本等值"])
        st.metric("P75 成本", data1["P75"])
        st.metric("P95 成本", data1["P95"])
        st.dataframe(
            [{"統計項目": k, "結果": v} for k, v in data1.items()],
            hide_index=True,
            use_container_width=True
        )

    with right:
        st.markdown("### 🟪 第二池：特殊卡池")
        st.metric("平均成本等值", data2["平均成本等值"])
        st.metric("P75 成本", data2["P75"])
        st.metric("P95 成本", data2["P95"])
        st.dataframe(
            [{"統計項目": k, "結果": v} for k, v in data2.items()],
            hide_index=True,
            use_container_width=True
        )

    st.subheader("成本分布比較")
    comparison_rows = []
    for label, key in [
        ("平均成本等值", "平均成本等值"),
        ("P50", "P50"),
        ("P75", "P75"),
        ("P90", "P90"),
        ("P95", "P95"),
        ("P99", "P99"),
        ("模擬中最差成本", "模擬中最差成本"),
    ]:
        comparison_rows.append({
            "統計項目": label,
            "一般卡池": float(data1[key]),
            "特殊卡池": float(data2[key])
        })

    st.dataframe(comparison_rows, hide_index=True, use_container_width=True)

    st.caption(
        "注意：目前保留你貼上的一般卡池規則，包括額外的 0.3% 中 5 顆寶石事件。"
        "若這不是實際規則，請先修改程式再部署。"
    )

else:
    st.markdown("### 使用方式")
    st.write("1. 在左側設定一般卡池起始進度與目前寶石數。")
    st.write("2. 選擇模擬次數與亂數模式。")
    st.write("3. 按下「開始模擬」，即可比較兩個卡池。")
