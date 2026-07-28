import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
matplotlib.rcParams["font.family"] = "AppleGothic"
matplotlib.rcParams["axes.unicode_minus"] = False

df = pd.read_csv("data/merchants.csv", parse_dates=["date"])
df = df[~df.cancelled]
df["month"] = df.date.dt.to_period("M").astype(str)
df = df[df.month > "2024-10"]     # 불완전한 첫 달 제외

# 카드별 첫 등장일 → 신규/재방문 구분
first_seen = df.groupby(["store_id", "card_id"]).date.transform("min")
df["is_new"] = first_seen == df.date

g = df.groupby(["store_id", "month"])
m = g.agg(revenue=("amount", "sum"), new_ratio=("is_new", "mean")).reset_index()
m["revisit_ratio"] = 1 - m.new_ratio

fig, axes = plt.subplots(3, 1, figsize=(11, 10), sharex=True)
for ax, sid in zip(axes, ["A_cafe", "B_bunsik", "C_gogi"]):
    d = m[m.store_id == sid]
    ax.plot(d.month, d.revenue / d.revenue.iloc[0], marker="o", label="매출(정규화)")
    ax.plot(d.month, d.revisit_ratio / d.revisit_ratio.iloc[0], marker="s", label="재방문율(정규화)")
    ax.set_title(sid); ax.legend(); ax.grid(alpha=.3)
plt.xticks(rotation=45); plt.tight_layout()
plt.savefig("data/check.png", dpi=120)
print(m.pivot(index="month", columns="store_id", values="revisit_ratio").round(3))