import pandas as pd

def compute(df_all, store_id):
    df = df_all[~df_all.cancelled].copy()
    df["month"] = df.date.dt.to_period("M").astype(str)

    # 신규/재방문 판별
    first = df.groupby(["store_id", "card_id"]).date.transform("min")
    df["is_new"] = first == df.date

    # 가게×월 집계
    m = df.groupby(["store_id", "month"]).agg(
        revenue=("amount", "sum"),
        new_ratio=("is_new", "mean"),
        active_days=("date", "nunique"),
    ).reset_index()
    m["revisit_ratio"] = 1 - m.new_ratio

    # 상권 백분위 (같은 상권 그룹 안에서 순위)
    m["group"] = m.store_id.str.split("_peer").str[0]
    m["pct"] = m.groupby(["group", "month"]).revenue.rank(pct=True) * 100

    me = m[m.store_id == store_id].sort_values("month").reset_index(drop=True)
    recent, year_ago = me.tail(3), me.iloc[-15:-12]     # 최근 3개월 vs 전년 동기
    half_ago = me.iloc[-9:-6]                            # 6개월 전

    return {
        "store_id": store_id,
        "revenue_trend":     recent.revenue.mean() / year_ago.revenue.mean() - 1,
        "revisit_trend":     recent.revisit_ratio.mean() - half_ago.revisit_ratio.mean(),
        "percentile_now":    recent.pct.mean(),
        "percentile_change": recent.pct.mean() - year_ago.pct.mean(),
        "active_days_change": recent.active_days.mean() - year_ago.active_days.mean(),
        "monthly": me,      # 그래프용 원본
    }

if __name__ == "__main__":
    df = pd.read_csv("data/merchants.csv", parse_dates=["date"])
    for sid in ["A_cafe", "B_bunsik", "C_gogi"]:
        ind = compute(df, sid)
        print(f"\n{sid}")
        for k, v in ind.items():
            if k not in ("store_id", "monthly"):
                print(f"  {k:20s} {v:+.3f}")