# SignalPilot Formal Acceptance Batch

- Total runs: 3
- Successful runs: 3
- Failed runs: 0
- Acceptance batch success: `True`
- Stable source concentration: `True`
- Concentration run count: 3
- HN processed but no top runs: 3
- Dev.to zero processed runs: 3
- HN entered top signals in any run: `False`
- Dev.to had processed signals in any run: `False`
- Should adjust source_weighting now: `False`
- Recommendation: Continue source-stratified manual evaluation before changing source_weighting. If HN/Dev.to samples prove strong across multiple accepted runs, consider a small source diversity weight.

## Warnings and Evidence

- Top signals show stable source concentration across at least two runs.
- Hacker News had processed signals in multiple runs but did not enter top signals.
- Dev.to had zero processed signals in every run; the preset may filter Dev.to strongly or current Dev.to quality is low.

## Runs

| Run | Acceptance | Mode | AI | Processed | Dominant source | Top concentration | HN processed/top | Dev.to processed/top | API success | API elapsed | Warnings |
| --- | --- | --- | --- | ---: | --- | ---: | --- | --- | ---: | ---: | ---: |
| `20260605_132915_757679` | True | live | api | 25 | GitHub Blog AI | 1.0 | 10/0 | 0/0 | 1.0 | 160.049 | 0 |
| `20260605_133218_229872` | True | live | api | 25 | GitHub Blog AI | 1.0 | 10/0 | 0/0 | 1.0 | 164.638 | 0 |
| `20260605_133519_363081` | True | live | api | 25 | GitHub Blog AI | 1.0 | 10/0 | 0/0 | 1.0 | 164.81 | 1 |

## Manual Evaluation Reminder

- If source concentration persists, the next step is source-stratified manual evaluation, not automatic ranking changes.
- Recent source-stratified results can be compared against this batch, but this file does not fabricate human scores.
- Do not treat fallback or debug partial runs as formal acceptance evidence.
