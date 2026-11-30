from datetime import date
from calendar import monthrange
import exchange_calendars as xcals
import pandas as pd
import streamlit as st

# ========== 原有計算函數，完全不變 ==========
def split_segments(total_trade_days: int):
    base = total_trade_days // 3
    rem = total_trade_days % 3
    if rem == 0:
        return [base, base, base]
    elif rem == 1:
        return [base + 1, base, base]
    else:
        return [base + 1, base + 1, base]

def get_settlement_day(cal, year: int, month: int) -> date:
    d_start = date(year, month, 1)
    _, last_day = monthrange(year, month)
    d_end = date(year, month, last_day)
    trades = cal.sessions_in_range(d_start, d_end)
    last_trade = trades[-1]
    settlement_ts = cal.previous_session(last_trade)
    return settlement_ts.date()

def get_offset_trade_day(cal, ref_date: date, n: int) -> date:
    ts = pd.Timestamp(ref_date)
    idx = cal.sessions.get_loc(ts)
    target_ts = cal.sessions[idx + n]
    return target_ts.date()

def calc_all_multiplier_days(target_year: int, target_month: int):
    cal = xcals.get_calendar("XHKG")
    if target_month == 1:
        prev_y, prev_m = target_year - 1, 12
    else:
        prev_y, prev_m = target_year, target_month - 1

    cycle_start = get_settlement_day(cal, prev_y, prev_m)
    cycle_end = get_settlement_day(cal, target_year, target_month)
    trade_days_ts = cal.sessions_in_range(cycle_start, cycle_end)
    trade_days = [d.date() for d in trade_days_ts]

    T = len(trade_days)
    s1, s2, s3 = split_segments(T)
    seg2_last_idx = s1 + s2 - 1

    group1 = [
        trade_days[seg2_last_idx - 1],
        trade_days[seg2_last_idx],
        trade_days[seg2_last_idx + 1]
    ]
    group2 = [
        get_offset_trade_day(cal, cycle_end, -2),
        get_offset_trade_day(cal, cycle_end, -1)
    ]
    group3 = [cycle_end]

    return {
        "target_month": f"{target_year}-{target_month:02d}",
        "cycle_start(上月结算日)": cycle_start,
        "cycle_end(当月结算日)": cycle_end,
        "total_trade_count": T,
        "segment_split": [s1, s2, s3],
        "group1_倍数日(3日)": group1,
        "group2_倍数日(2日)": group2,
        "group3_倍数日(1日)": group3
    }

# ========== Streamlit UI ==========
st.set_page_config(page_title="恒指期指倍數日計算器", layout="centered")
st.title("📈 恒指期指倍數日計算器")
st.subheader("規則：結算日 = 當月最後交易日的前一個交易日")

col1, col2 = st.columns(2)
with col1:
    year = st.number_input("輸入年份", min_value=2020, max_value=2035, value=2026, step=1)
with col2:
    month = st.number_input("輸入月份", min_value=1, max_value=12, value=11, step=1)

if st.button("開始計算", type="primary"):
    with st.spinner("正在計算交易日..."):
        res = calc_all_multiplier_days(int(year), int(month))

    st.success("✅ 計算完成")
    st.markdown("### 結果")
    for k, v in res.items():
        st.markdown(f"- **{k}**: {v}")

    # 轉成表格方便複製
    df_data = []
    for name, days in [("Group1 (3日)", res["group1_倍数日(3日)"]),
                       ("Group2 (2日)", res["group2_倍数日(2日)"]),
                       ("Group3 (1日)", res["group3_倍数日(1日)"])]:
        for d in days:
            df_data.append({"組別": name, "倍數日": d})
    df = pd.DataFrame(df_data)
    st.dataframe(df, use_container_width=True)