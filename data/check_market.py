import pandas as pd
import matplotlib, matplotlib.pyplot as plt
matplotlib.rcParams["font.family"] = "AppleGothic"
matplotlib.rcParams["axes.unicode_minus"] = False

df = pd.read_csv("data/merchants.csv", parse_dates=["date"])
df = df[~df.cancelled]
df["month"] = df.date.dt.to_period("M").astype(str)
df = df[df.month > "2024-10"]

# 가게×월 매출
rev = df.groupby(["store_id", "month"]).amount.sum().reset_index()
rev["group"] = rev.store_id.str.split("_peer").str[0]   # 소속 상권

# 각 월, 각 상권 안에서 백분위 계산
rev["pct"] = rev.groupby(["group", "month"]).amount.rank(pct=True) * 100

fig, axes = plt.subplots(3, 1, figsize=(11, 9), sharex=True)
for ax, sid in zip(axes, ["A_cafe", "B_bunsik", "C_gogi"]):
    peers = rev[(rev.group == sid) & (rev.store_id != sid)]
    mine = rev[rev.store_id == sid]
    # 상권 중앙 매출 vs 내 매출 (정규화)
    med = peers.groupby("month").amount.median()
    ax.plot(med.index, med / med.iloc[0], "--", color="gray", label="상권 중앙값")
    ax.plot(mine.month, mine.amount.values / mine.amount.values[0], "o-", label="내 매출")
    ax2 = ax.twinx()
    ax2.plot(mine.month, mine.pct, "s-", color="tab:red", alpha=.6, label="상권 백분위")
    ax2.set_ylim(0, 100); ax2.set_ylabel("백분위")
    ax.set_title(sid); ax.legend(loc="lower left"); ax2.legend(loc="lower right")
    ax.grid(alpha=.3)
plt.xticks(rotation=45); plt.tight_layout()
plt.savefig("data/check_market.png", dpi=120)

print(rev[rev.store_id.isin(["A_cafe","B_bunsik","C_gogi"])]
      .pivot(index="month", columns="store_id", values="pct").round(1))