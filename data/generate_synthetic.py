import numpy as np
import pandas as pd

# ── 페르소나 3개 (실제 diff 데이터 기반 배치) ──────────────────
PERSONAS = {
    "A_cafe":   {"gu": "마포구", "dong": "서강동", "inds": "카페",
                 "scenario": "market_decline",  "base_tx": 85, "avg_price": 6500},
    "B_bunsik": {"gu": "광진구", "dong": "구의3동", "inds": "김밥/만두/분식",
                 "scenario": "losing_regulars", "base_tx": 60, "avg_price": 9000},
    "C_gogi":   {"gu": "강남구", "dong": "삼성2동", "inds": "소고기 구이/찜",
                 "scenario": "normal",          "base_tx": 40, "avg_price": 38000},
}

# 상권 동료 가게: 그 동네 전체가 어떤 상황인지
#   declining = 상권 전체 하락 (A가 여기 속함 → A의 백분위는 유지됨)
#   stable    = 상권 안정 (B가 여기 속함 → B만 혼자 빠지니 백분위 하락)
MARKETS = {
    "A_cafe":   {"trend": "declining", "n_peers": 30},
    "B_bunsik": {"trend": "stable",    "n_peers": 30},
    "C_gogi":   {"trend": "stable",    "n_peers": 30},
}

def generate_store(store_id, cfg, months=18, seed=42, market_decay=None):
    rng = np.random.default_rng(seed)
    dates = pd.date_range(end="2026-03-31", periods=months * 30, freq="D")
    regulars = [f"R{store_id}_{i:04d}" for i in range(80)]
    rows = []

    for i, d in enumerate(dates):
        t = i / len(dates)
        decay, regular_ratio = 1.0, 0.45
        sc = cfg["scenario"]

        if sc == "market_decline" and t > 0.70:
            decay = 1 - 0.35 * (t - 0.70) / 0.30
        elif sc == "losing_regulars":
            if t > 0.55:
                regular_ratio = 0.45 - 0.30 * (t - 0.55) / 0.45
            if t > 0.70:
                decay = 1 - 0.30 * (t - 0.70) / 0.30
        elif sc == "peer" and market_decay:
            decay = market_decay(t, rng)

        weekday = 1.25 if d.weekday() >= 4 else 1.0
        season = 1 + 0.12 * np.sin(2 * np.pi * d.dayofyear / 365)
        n_tx = max(0, int(rng.poisson(cfg["base_tx"] * weekday * season * decay)))

        closed_p = 0.02 + (0.10 * max(0, t - 0.75) if sc in ("market_decline", "losing_regulars") else 0)
        if rng.random() < closed_p:
            continue

        for _ in range(n_tx):
            card = (rng.choice(regulars) if rng.random() < regular_ratio
                    else f"N{rng.integers(1e6):06d}")
            hour = int(np.clip(rng.choice([12, 13, 18, 19], p=[.3, .2, .25, .25])
                               + rng.normal(0, 1.2), 8, 22))
            amount = int(rng.lognormal(np.log(cfg["avg_price"]), 0.35) // 100 * 100)
            rows.append([store_id, cfg["gu"], cfg["dong"], cfg["inds"],
                         d.date(), hour, card, amount, rng.random() < 0.015])

    return pd.DataFrame(rows, columns=["store_id", "gu", "dong", "inds",
                                       "date", "hour", "card_id", "amount", "cancelled"])

# 상권 추세 함수
def declining_market(t, rng):
    """상권 전체 하락 — 가게마다 강도는 조금씩 다름"""
    strength = 0.25 + rng.random() * 0.20      # 25~45% 하락
    return 1 - strength * max(0, t - 0.70) / 0.30

def stable_market(t, rng):
    """상권 안정 — 가게마다 ±10% 랜덤 워크"""
    return 1 + rng.normal(0, 0.03)

if __name__ == "__main__":
    dfs, seed = [], 0

    for sid, cfg in PERSONAS.items():
        seed += 1
        dfs.append(generate_store(sid, cfg, seed=seed))          # 본인
        mkt = MARKETS[sid]
        decay_fn = declining_market if mkt["trend"] == "declining" else stable_market
        peer_cfg = {**cfg, "scenario": "peer"}
        for k in range(mkt["n_peers"]):                          # 상권 동료 30곳
            seed += 1
            pcfg = {**peer_cfg,
                    "base_tx": int(cfg["base_tx"] * (0.5 + np.random.default_rng(seed).random())),
                    "avg_price": int(cfg["avg_price"] * (0.8 + np.random.default_rng(seed + 999).random() * 0.4))}
            dfs.append(generate_store(f"{sid}_peer{k:02d}", pcfg, seed=seed, market_decay=decay_fn))

    df = pd.concat(dfs)
    df.to_csv("data/merchants.csv", index=False)

    n_stores = df.store_id.nunique()
    print(f"총 {n_stores}개 가게 / 거래 {len(df):,}건")
    print(df[df.store_id.isin(PERSONAS)].groupby("store_id")
            .agg(거래수=("amount", "size"), 총매출=("amount", "sum")))