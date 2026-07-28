import pandas as pd
from indicators import compute

RULES = [
    {
        "name": "시장 전체 침체",
        "level": "주의",
        "conditions": [
            ("revenue_trend",     "<",  -0.15, "매출 추세"),
            ("percentile_change", ">=", -10,   "상권 내 백분위 유지"),
            ("revisit_trend",     ">=", -0.05, "재방문율 유지"),
        ],
        "programs": ["경영안정바우처", "정책자금_운전"],
        "message": "상권 전체가 어렵습니다. 가게 문제가 아니라 버티기 자금이 필요한 시점입니다.",
    },
    {
        "name": "내 가게 경쟁력 문제",
        "level": "경보",
        "conditions": [
            ("revenue_trend",     "<", -0.15,  "매출 추세"),
            ("percentile_change", "<", -10,    "상권 내 백분위 하락"),
            ("revisit_trend",     "<", -0.05,  "재방문율 하락"),
        ],
        "programs": ["컨설팅", "시설개선"],
        "message": "단골이 빠지고 있습니다. 매출 하락은 이미 몇 달 전에 예고됐습니다.",
    },
    {
        "name": "정상 운영",
        "level": "정상",
        "conditions": [
            ("revenue_trend", ">=", -0.05, "매출 안정"),
        ],
        "programs": ["자격이벤트알림"],
        "message": "안정적으로 운영 중입니다. 신규 지원사업만 알려드릴게요.",
    },
]

OPS = {
    "<":  lambda v, t: v < t,
    ">=": lambda v, t: v >= t,
}

def diagnose(ind):
    fired = []
    for rule in RULES:
        evidence = []
        for field, op, threshold, label in rule["conditions"]:
            val = ind[field]
            evidence.append({
                "label": label, "field": field,
                "value": round(val, 3), "op": op, "threshold": threshold,
                "hit": OPS[op](val, threshold),
            })
        if all(e["hit"] for e in evidence):
            fired.append({**rule, "evidence": evidence})
    return fired

if __name__ == "__main__":
    df = pd.read_csv("data/merchants.csv", parse_dates=["date"])
    for sid in ["A_cafe", "B_bunsik", "C_gogi"]:
        ind = compute(df, sid)
        results = diagnose(ind)
        print(f"\n{'='*50}\n{sid}")
        if not results:
            print("  발동한 룰 없음")
        for r in results:
            print(f"  [{r['level']}] {r['name']}")
            print(f"  → {r['message']}")
            for e in r["evidence"]:
                print(f"     · {e['label']}: {e['value']} ({e['op']} {e['threshold']}) ✓")
            print(f"  → 연결 공고: {', '.join(r['programs'])}")

            # 상권 동료 90곳 진단 분포
    from collections import Counter
    print(f"\n{'='*50}\n동료 90곳 검증")
    for group in ["A_cafe", "B_bunsik", "C_gogi"]:
        peers = [s for s in df.store_id.unique() if s.startswith(group + "_peer")]
        c = Counter()
        for sid in peers:
            r = diagnose(compute(df, sid))
            c[r[0]["name"] if r else "미발동"] += 1
        print(f"  {group} 상권: {dict(c)}")