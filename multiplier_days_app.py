from datetime import date, timedelta
import exchange_calendars as xcals
import pandas as pd
import streamlit as st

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
    next_month = month + 1
    next_year = year
    if next_month > 12:
        next_month = 1
        next_year = year + 1
    d_end = date(next_year, next_month, 1) - timedelta(days=1)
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
        "year": target_year,
        "month": target_month,
        "cycle_start": cycle_start,
        "cycle_end": cycle_end,
        "g1": group1,
        "g2": group2,
        "g3": group3
    }

def build_month_calendar_html(year, month, trade_set, g1_set, g2_set, g3_set):
    first = date(year, month, 1)
    # weekday()：0=周一,6=周日
    # 新排序：周日(0)、周一(1)、周二(2)、周三(3)、周四(4)、周五(5)、周六(6)
    first_pos = (first.weekday() + 1) % 7

    if month == 12:
        last_day = date(year+1, 1, 1) - timedelta(days=1)
    else:
        last_day = date(year, month+1, 1) - timedelta(days=1)
    last_d = last_day.day

    html = "<table style='width:100%;border-collapse:collapse;text-align:center;table-layout:fixed;'>"
    html += "<tr>"
    html += "<th style='border:1px solid #ccc;padding:6px;width:14.28%;'>周日</th>"
    html += "<th style='border:1px solid #ccc;padding:6px;width:14.28%;'>周一</th>"
    html += "<th style='border:1px solid #ccc;padding:6px;width:14.28%;'>周二</th>"
    html += "<th style='border:1px solid #ccc;padding:6px;width:14.28%;'>周三</th>"
    html += "<th style='border:1px solid #ccc;padding:6px;width:14.28%;'>周四</th>"
    html += "<th style='border:1px solid #ccc;padding:6px;width:14.28%;'>周五</th>"
    html += "<th style='border:1px solid #ccc;padding:6px;width:14.28%;'>周六</th>"
    html += "</tr>"

    current_day = 1
    html += "<tr>"
    # 月初空白格
    for _ in range(first_pos):
        html += "<td style='border:1px solid #ccc;padding:4px;width:14.28%;height:90px;vertical-align:middle;'></td>"

    while current_day <= last_d:
        dt = date(year, month, current_day)
        # 計算呢個日期喺新一行入面嘅位置
        pos = (dt.weekday() + 1) % 7
        if dt in g1_set:
            bg = "#b8d8ff"
            txt = f"{current_day}<br/><b>倍數日-1</b>"
        elif dt in g2_set:
            bg = "#ffddb8"
            txt = f"{current_day}<br/><b>倍數日-2</b>"
        elif dt in g3_set:
            bg = "#ffb8b8"
            txt = f"{current_day}<br/><b>倍數日-3<br/>(結算日)</b>"
        elif dt not in trade_set:
            bg = "#eeeeee"
            txt = f"{current_day}"
        else:
            bg = "#ffffff"
            txt = f"{current_day}"

        html += f"<td style='border:1px solid #ccc;padding:4px;width:14.28%;height:90px;vertical-align:middle;background:{bg};'>{txt}</td>"

        # ✅ 修正：pos == 6 代表係周六，一行最後一格，要換行
        if pos == 6:
            html += "</tr><tr>"

        current_day += 1

    # 補齊月底空白格
    last_dt = date(year, month, current_day - 1)
    last_pos = (last_dt.weekday() + 1) % 7
    remain = 6 - last_pos
    for _ in range(remain):
        html += "<td style='border:1px solid #ccc;padding:4px;width:14.28%;height:90px;vertical-align:middle;'></td>"

    html += "</tr></table>"
    return html

st.set_page_config(page_title="恆指期貨倍數日", layout="centered")
st.title("📈 恆指期貨倍數日")

col1, col2 = st.columns(2)
with col1:
    year = st.number_input("年份", min_value=2020, max_value=2035, value=2026, step=1)
with col2:
    month = st.number_input("月份", min_value=1, max_value=12, value=12, step=1)

if st.button("計算", type="primary"):
    res = calc_all_multiplier_days(int(year), int(month))
    g1_set = set(res["g1"])
    g2_set = set(res["g2"])
    g3_set = set(res["g3"])

    st.subheader(f"{res['year']} 年 {res['month']} 月 月曆")
    st.markdown("🔵 倍數日組1 | 🟠 倍數日組2 | 🔴 倍數日組3(結算日)")

    cal = xcals.get_calendar("XHKG")
    first_day = date(year, month, 1)
    if month == 12:
        month_end = date(year+1, 1, 1) - timedelta(days=1)
    else:
        month_end = date(year, month+1, 1) - timedelta(days=1)
    month_sessions = cal.sessions_in_range(first_day, month_end)
    month_trade_set = {d.date() for d in month_sessions}

    calendar_html = build_month_calendar_html(year, month, month_trade_set, g1_set, g2_set, g3_set)
    st.markdown(calendar_html, unsafe_allow_html=True)
