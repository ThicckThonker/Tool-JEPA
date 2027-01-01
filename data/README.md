# Tool-JEPA results guide

[Interactive study](https://thicckthonker.github.io/Tool-JEPA/) · [Manuscript overview](../README.md) · [Verification code](../verify.py)

## Which denominator should I use?

| Experiment | What stays fixed | What is counted |
|---|---|---|
| Controlled selection | Same four-stage JEPA available to all three policies, identical validation, uniformly averaged frequency ties | 990 questions × 3 models × 2 prompt conditions × 6 budgets = 35,640 cases per policy |
| Slot-limited acquisition | 990 questions × 3 models × 4 prompt conditions × 7 budgets | 83,160 requests per policy. The two policies generate 38,292 and 62,004 fallback calls. |
| Matched prediction | Identical unresolved calls, features, training splits, targets and readouts within a benchmark | 100,296 calls on 873 questions in 529 groups. A repeated call is not a new question. |
| CPU profiling | The five workload implementations, run in separate timing experiments | 11 predictors × 5 workloads × 3 trials = 165 measurements. No hosted call costs enter these estimates. |
| Reuse study | One representation per state before any question is revealed | 704 inventories × 4 questions, 200 arm states × 6, 200 load states × 4 = 4,816 questions on 1,104 states |

## Read the figures and tables

The four [vector figures](../docs/) are web adaptations. Figure 1 links the one-slot example to two distinct results. Figure 2 distinguishes the study populations. Figures 3 and 4 report the question-mix comparison and matched CPU profiles.

| Manuscript | Files | Interpretation |
|---|---|---|
| Tables 1, 7 and Figure 3 | [Replay](selection_replay.csv), [by benchmark](replay_domains.csv), [by slot limit](replay_slots.csv) | System accuracy in percent. F = frequency, D = direct LLM, A = selection guided by predicted questions. Suffix `_cover` measures whether the required operations are present. This alone need not yield an answer. `_invalid` records validation failures. |
| Tables 2, 10, 15 | [Reliability](reliability.csv), [paired intervals](reliability_intervals.csv), [breakdown by model](coverage_model.csv) | Precision = correct / returned. Coverage = returned / requests. Recall = correct / requests. Micro F1 = 2 × correct / (requests + returned). Terminal errors and abstentions are distinct. The frequency row of the model audit is one 27,720-request block. |
| Tables 3, 8, 12–13 | [Primary scores](accuracy.csv), [by domain](by_domain.csv), [policy results](policies.csv), [gaps](policy_gaps.csv), [paired changes](paired.csv) | Fallback accuracy uses calls only. The two policy gaps subtract frequency from direct LLM. Pooled accuracy weights each call equally. Macro accuracy averages four benchmark rates. |
| Tables 4, 9, 16–17 | [Forecasts](forecasts.csv), [decoder comparisons](load_decoder.csv), [property counts](properties.csv) | The same states can be scored individually or jointly. The comparison of load decoders holds the input codes fixed. |
| Tables 5, 11, 18–19 and Figure 4 | [All 22 choices](policy_outcomes.csv), [profiles](cpu_matched.csv), [workloads](cpu_workloads.csv), [trials](timing_trials.csv), [slot outcomes](slot_outcomes.csv), [slot costs](slot_cost.csv) | Join on predictor and policy. Each slot row of the cost file reports mean CPU per request under direct selection with four-stage JEPA. Combined calls and system accuracy pool both policies. |
| Table 20 | [Synthetic benchmark](cpu_profile.json) | These are separate synthetic controls. Do not substitute them for real workload timings. |
| Tables 21–22 | [Changes to inputs](paired.csv), [CLEVRER motion](clevrer_paired.csv), [by domain](by_domain.csv) | The pretrained condition retains SimPhysQA predictions. Text and motion changes affect different benchmarks. |
| Table 23 | [State scores](state_scores.csv), [diagnostics](diagnostics.csv), [properties](properties.csv) | All 126 conditions are selectable on the website. A model ID encodes width after `z` and reconstruction weight after `rec`. Linear controls use PCA initialization. |
| Table 24 | [Paired contrasts](paired_main.csv) | Subtract the second entry from the first. Pointwise 95% percentile intervals are conditional on fixed fits. Predictor pairs are the observed single-stage leaders in their families. |

### Reconstructing costs and outcomes

For a given policy and predictor, multiply each workload’s median CPU time per forecast by the number of calls for that policy. Sum over the five workloads and divide by 83,160 requests. Dividing the pooled total for both policies by 100,296 calls instead gives the matched cost per forecast. The website compares **mean forecast CPU time per incoming request** with an illustrative allowance. The slot-specific panel varies only the direct policy with four-stage JEPA. A feasible mean does not imply a per-request deadline.

The timing archive distinguishes process CPU time in microseconds from wall latency. The `rep` field identifies the run. The `median_us` and `p95_us` fields report wall latency. Fit times are in seconds and peak working sets in MiB. The direct four-stage JEPA range of 87.98–112.57 µs substitutes all trial minima or all maxima by workload. It is a sensitivity analysis, not a confidence interval.

The archived off gate suppresses predictor answers and ScienceWorld nearest-transition retrieval. In the on gate a wrong tool answer stands. For the illustrative utility comparison, give one unit to each correct answer, subtract κ per incorrect answer and assign zero to other outcomes. The difference in correct counts divided by the difference in wrong counts gives the penalty at which the policies tie.

### What can be reproduced?

Run `python verify.py` at the repository root with Python 3.12. The checks reconstruct scores, CPU estimates, decision thresholds and many reported contrasts from counts, and check the interactive data against the CSV files. Reported intervals, the model coverage audit and fixed-slot CPU means come from the manuscript and archived analyses. Regenerating the paired resamples requires the original groups. Replay contrasts use 10,000 draws with seed 4102. Predictor contrasts use 5,000 draws with seed 4103, and reliability uses 5,000 draws with seed 4101. Reliability intervals are frequency minus direct selection in points, except `utility_1`, which is in value units per request for κ = 1.

For state decoding, `true` uses an encoded reference and `forecast` uses a prediction. Native decoding uses the original reconstruction map, `probe` fits ridge on standardized codes and `raw` fits ridge without standardizing. Both ridge penalties are one. A joint success requires all answers on the state to be correct. The two latent predictors do not measure whether direct prediction is less suitable for reuse.
