import glob
import pandas as pd

def load_seoul(period, signgus, inds_lcls="음식"):
    path = glob.glob(f"data/raw/*_{period[:6]}31/*서울_{period}.csv")[0]
    df = pd.read_csv(path, low_memory=False)
    return df[(df["시군구명"].isin(signgus)) & (df["상권업종대분류명"] == inds_lcls)]

TARGETS = ["강남구", "마포구", "광진구"]
old = load_seoul("202503", TARGETS)
new = load_seoul("202603", TARGETS)

# 캐시 저장 (다음부터 빠르게)
old.to_csv("data/seoul3_202503.csv", index=False)
new.to_csv("data/seoul3_202603.csv", index=False)

# 구별 요약
for gu in TARGETS:
    o = set(old[old.시군구명 == gu]["상가업소번호"])
    n = set(new[new.시군구명 == gu]["상가업소번호"])
    print(f"{gu}: {len(o):,}곳 → {len(n):,}곳 / 폐업 {len(o-n):,} ({len(o-n)/len(o)*100:.1f}%) / 개업 {len(n-o):,}")

# 시군구 × 행정동 × 업종소분류별 집계
rows = []
for (gu, dong, inds), grp in old.groupby(["시군구명", "행정동명", "상권업종소분류명"]):
    o = set(grp["상가업소번호"])
    n = set(new[(new["시군구명"] == gu) & (new["행정동명"] == dong) &
                (new["상권업종소분류명"] == inds)]["상가업소번호"])
    if len(o) < 15:
        continue
    rows.append({
        "시군구": gu, "행정동": dong, "업종": inds,
        "기존점포": len(o), "폐업": len(o - n), "개업": len(n - o),
        "폐업률": round(len(o - n) / len(o) * 100, 1),
        "순증감": len(n) - len(o),
    })

res = pd.DataFrame(rows).sort_values("폐업률", ascending=False)
res.to_csv("data/diff_seoul3.csv", index=False)

for inds in ["카페", "김밥/만두/분식"]:
    print(f"\n=== {inds} ===")
    print(res[res.업종 == inds].head(10).to_string(index=False))

# 고깃집 업종명 확인용
print("\n=== 고기 관련 업종명 ===")
print(res[res.업종.str.contains("고기|육|구이|갈비", na=False)].업종.unique())