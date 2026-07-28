# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 언어 규칙

- 답변은 항상 한국어로 할 것
- 코드 주석도 한국어로 작성할 것
- 커밋 메시지는 한국어로 작성할 것

## Project overview

사장 레이더 (Sajang Radar / "Owner Radar") detects small-business merchants whose sales are declining from
card-transaction data, diagnoses *why* (market-wide downturn vs. store-specific loss of regulars), and is
meant to connect the diagnosis to government small-business support programs and a drafted outreach message.

This is an early-stage prototype: `app.py`, `llm/draft.py`, `engine/matching.py`, and `data/fetch_public.py`
are all present but empty. There is no `.git` repo, no `requirements.txt`/`pyproject.toml`, and no test suite
yet — dependencies live only in the `venv/` that's already been created.

## Environment

- Python 3.13, virtualenv at `venv/` — activate with `source venv/bin/activate`.
- No dependency manifest exists. Installed packages (pandas, numpy, requests, python-dotenv, matplotlib,
  streamlit, plotly, altair, anthropic, uvicorn, pyarrow, ...) live only in `venv/`. If you add a new import,
  `pip install` it into this venv; there's nothing to sync against.
- `.env` (gitignored) holds `DATA_GO_KR_KEY`, a serviceKey for the 공공데이터포털(data.go.kr) 소상공인시장진흥공단
  상가업소 API, loaded via `python-dotenv`.
- `.gitignore` excludes `.env`, `venv/`, `data/merchants.csv` (~300MB, regenerable via
  `generate_synthetic.py`), and `data/raw/` (public-data dumps).

## Commands

All scripts assume the repo root as the working directory (they use relative paths like `data/merchants.csv`
and rely on Python adding the script's own folder to `sys.path` for same-directory imports).

- Regenerate synthetic transaction data: `python data/generate_synthetic.py` → writes `data/merchants.csv`.
- Run the rule-based diagnosis engine standalone: `python engine/diagnosis.py` (imports `indicators.py` from
  the same directory, reads `data/merchants.csv`, prints diagnosis + a peer-validation summary per persona).
- Inspect indicator computation alone: `python engine/indicators.py`.
- Recompute real-world closure/open rates: `python engine/diff.py` (reads `data/raw/*/..._서울_<period>.csv`,
  writes `data/seoul3_202503.csv`, `data/seoul3_202603.csv`, `data/diff_seoul3.csv`).
- Exploratory validation plots (need macOS `AppleGothic` font for Korean labels): `python data/check_synthetic.py`
  → `data/check.png`, `python data/check_market.py` → `data/check_market.png`.

## Architecture

Pipeline (implemented parts only): synthetic or real transaction data → `engine/indicators.py` computes
per-store trend metrics → `engine/diagnosis.py` runs threshold rules over those metrics → (not yet built)
`engine/matching.py` would map a diagnosis to specific support-program listings, `llm/draft.py` would draft
an outreach message, and `app.py` would serve all of this (streamlit/uvicorn are installed but unused so far).

### `engine/indicators.py` — `compute(df_all, store_id)`
Given the full transactions dataframe and one `store_id`, excludes `cancelled` rows, then compares the
**trailing 3 months** against the **same 3 months a year ago** (and against 6 months ago for the revisit
metric):
- `revenue_trend` — revenue now vs. same quarter last year.
- `revisit_trend` — change in revisit ratio (`1 - new_customer_ratio`) vs. 6 months ago. A customer is "new"
  on the date of their first-ever transaction with that `store_id`.
- `percentile_now` / `percentile_change` — the store's revenue percentile *within its peer group*, where the
  peer group is everything sharing the `store_id` prefix before `_peer` (e.g. `A_cafe` and `A_cafe_peer03`
  are peers). This is the stand-in for "같은 상권(commercial district)".
- `active_days_change`.

### `engine/diagnosis.py` — `diagnose(ind)`
`RULES` is an ordered list of `{name, level, conditions, programs, message}`. Each condition is
`(field, op, threshold, label)` checked against the indicators dict via the `OPS` dispatch (`<`, `>=`). A rule
fires only if *all* its conditions hit, and `diagnose()` returns every rule that fires (not just the first).
In practice the three rules' thresholds on `revenue_trend`/`percentile_change` are mutually exclusive, so at
most one fires per store:
- 정상 (normal): revenue roughly flat.
- 주의 / "시장 전체 침체" (market-wide decline): revenue down, but percentile and revisit rate hold up —
  i.e. everyone in the district is down together, so this store's competitive position hasn't slipped.
- 경보 / "내 가게 경쟁력 문제" (store-specific problem): revenue down *and* percentile *and* revisit rate all
  fall — the store is losing ground relative to its peers, not just riding a bad market.

`programs` is currently a flat list of program-name strings; there's no lookup against real program data yet
(that's presumably what `engine/matching.py` is for once it's implemented).

### `data/` — data preparation
- `generate_synthetic.py` fabricates card-transaction data for three persona stores (`A_cafe`, `B_bunsik`,
  `C_gogi`), each with ~30 synthetic "peers" in the same district, under three scripted scenarios
  (`market_decline`, `losing_regulars`, `normal`) so the diagnosis rules above can be validated against known
  ground truth. Peer market trends are separately scripted as `declining` or `stable` per persona group, which
  is what makes `A_cafe`'s revenue drop show up as a "market-wide" diagnosis while `B_bunsik`'s shows up as
  "store-specific" even though both personas have declining revenue. The comment `"실제 diff 데이터 기반 배치"`
  indicates persona (구/동/업종/시나리오) placement was chosen to match real closure patterns from `diff_seoul3.csv`.
- `raw/` holds two snapshots of the public SEMAS(소상공인시장진흥공단) 상가(상권)정보 dataset, one year apart
  (`202503`, `202603`), used by `engine/diff.py` to measure real store closures/openings by (시군구, 행정동,
  상권업종소분류) — i.e., real-world evidence for which districts/industries are actually declining.
- `check_synthetic.py` / `check_market.py` are throwaway plotting scripts to sanity-check that the synthetic
  data in `merchants.csv` behaves as each scenario intends, not part of the pipeline.
- `test_api.py` (repo root) is an ad hoc, uncommitted-to-any-module script probing the same data.go.kr
  상가업소 API directly — likely what `data/fetch_public.py` is meant to formalize.

## Domain vocabulary

- 상권 (sangkwon) — commercial district / trade area; the peer-grouping unit used throughout for "is this
  store underperforming its neighborhood, or is the whole neighborhood down."
- Real public dataset fields referenced in `engine/diff.py`: 시군구명 (city/district), 행정동명 (admin-level
  dong), 상권업종대분류명 / 상권업종소분류명 (business category, large/small), 상가업소번호 (the public
  dataset's store id — unrelated to the synthetic `store_id` used elsewhere).
