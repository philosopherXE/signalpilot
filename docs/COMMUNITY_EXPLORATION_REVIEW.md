# SignalPilot Community Exploration Review

## Review Object

- run_id: `20260606_014849_307003`
- report_id: `report_20260606_014849_live`
- preset: `community_exploration`
- actual_mode: `live`
- actual_ai_mode: `api`
- data_fallback_used: `false`
- ai_fallback_used: `false`
- api_fallback_count: `0`
- api_timeout_count: `0`
- api_success_rate: `1.0`
- debug_partial_run: `false`
- acceptance_success: `true`

This review uses a formal live/API community exploration run. It is not a fallback run and not a debug partial run.

## Source Coverage

Raw source input:

- RSS: 30
- Hacker News: 10
- Dev.to: 10

Processed signals:

- RSS: 10
- Hacker News: 10
- Dev.to: 10

Top signals:

- RSS: 5
- Hacker News: 0
- Dev.to: 0

The top signals are still dominated by `GitHub Blog AI`, even under `community_exploration`. The exploration preset succeeds at bringing HN and Dev.to into the processed set, but it does not automatically make those sources stronger than the official GitHub AI source.

## Evaluation Sample

Sample file:

```text
data/evaluation/community_exploration_evaluation_sample.csv
```

Evaluation summary:

```text
reports/evaluation_summary.md
data/generated/evaluation_summary.json
web/evaluation_summary.json
```

Sample coverage:

| Source type | Samples | Average relevance | Summary accuracy | Actionability | Human high |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hacker News | 3 | 3.0 | 3.33 | 3.67 | 0 |
| Dev.to | 3 | 3.67 | 3.67 | 4.33 | 0 |
| RSS | 2 | 5.0 | 4.0 | 5.0 | 2 |

Overall sample:

- evaluated signals: 8
- average relevance: 3.75
- average summary accuracy: 3.62
- average actionability: 4.25
- human priority distribution: high 2, medium 5, low 1
- should_have_entered_top=true: 6

## Hacker News Quality

HN quality remains mixed. `My Agent Skill for Test-Driven Development` is relevant enough to be a community weak-signal candidate, but `pg_durable` and `Mouseless` are more general developer tooling or productivity signals. They may be useful for a technical radar, but they are not strong enough to displace official AI coding product updates in the formal top signals.

Current judgement:

- HN should remain visible in community exploration.
- HN does not yet justify changing formal ranking or source weighting.
- HN content still needs manual review because many matches come from source configuration rather than article text.

## Dev.to Quality

Dev.to improved meaningfully under `community_exploration`. The sampled Dev.to items include model/runtime efficiency, local multimodal model direction, and AI agent drift risk. These are relevant community signals and some have concrete follow-up actions.

Current judgement:

- Dev.to is worth keeping in the exploration preset.
- Dev.to provides better community supplement value than it did under `ai_coding_tools`.
- Dev.to samples still require source-level fact checking before being promoted into a formal report section.

## RSS Control Quality

RSS/GitHub Blog AI remains the strongest source group. The sampled RSS items are highly relevant, action-oriented, and source-credible. This confirms that GitHub Blog AI dominance is not merely a ranking artifact.

## Product Decision

The evidence supports a cautious next step:

- Do not make `community_exploration` the default preset.
- Do not change `ai_coding_tools`.
- Do not change top-signal ranking.
- Consider a future, separate "community weak-signal supplement" section if the same pattern holds across more runs.

The supplement section should not compete with formal top signals. It should be clearly labeled as exploratory, lower-confidence, and manually reviewable.

## Risks

- Community sources have higher noise.
- HN relevance can be inflated by configured source topics rather than article text.
- Dev.to summaries often need original-source verification.
- Actionability is weaker than official-source signals.
- A supplement section could confuse users if it is not clearly separated from the formal daily report.

## Recommendation

Keep `community_exploration` independent for now, and use this review as evidence for a possible next iteration:

```text
Formal daily report + separate community weak-signal supplement
```

That should be implemented only as a labeled section, not as a ranking change.

## Step 34 Prototype

SignalPilot now has a small prototype for that labeled section:

```text
community_supplement
```

The prototype is deliberately conservative:

- It is generated only for `community_exploration`.
- It selects HN / Dev.to processed signals that did not enter `top_signals`.
- Each community source type is capped at 3 supplement items.
- It explains why each item is useful as a supplement and why it did not enter formal top signals.
- It is shown in Markdown and the dashboard as an exploration area, not as a ranking layer.

This keeps the product boundary clear: formal daily-report ranking remains unchanged, while community weak signals become visible for manual review and early trend watching.

## Step 35 Lightweight Review

The first supplement review used `community_supplement_review` on 6 items:

- Hacker News: 3
- Dev.to: 3
- worth_opening_original=yes: 4
- adds_new_perspective average: 3.83
- follow_up_useful average: 3.83

Conclusion: keep `community_supplement` as a stable optional section for `community_exploration`, but keep it outside formal `top_signals`. The supplement earns attention as an exploratory layer, not as a priority-ranking change.
