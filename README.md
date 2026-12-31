# Tool-JEPA · Anticipatory simulation question answering

**Evaluating Direct and Latent Fallback Predictors in Budget-Constrained, Anticipatory Tool-Based Simulation Question Answering**

Yuxin Zi¹ · Ashraf Abdul-Muumin² · Tarun Kumar¹ · Suparna Bhattacharya¹ · Kaushik Roy² · Martin Foltin¹

¹ HPE Labs &nbsp; ² University of Alabama

[Project website](https://thicckthonker.github.io/Tool-JEPA/) · [Choose a tool](https://thicckthonker.github.io/Tool-JEPA/#experiment) · [Compare predictors](https://thicckthonker.github.io/Tool-JEPA/#results) · [Inspect forecasts](https://thicckthonker.github.io/Tool-JEPA/#forecast)

An agent observes a simulated scenario, commits to tools and only then sees the question. We study two resource constraints together. The **acquisition budget** limits the agent to at most *K* additions to its initial toolset. The **computational constraint** requires CPU-only feature extraction, training and inference for the local fallback predictors. A fallback already installed uses no additional slot. Acquiring it takes one slot. If the selected operations leave a question unresolved and the agent lacks a fallback, it abstains.

The CPU restriction applies to local prediction. We use hosted language models separately for acquisition and the original executor’s language responses. The fixed hardware requirement permits models with different fitting times and memory footprints.

[Explore the CPU profile](https://thicckthonker.github.io/Tool-JEPA/#compute) · [Inspect paired changes](data/paired.csv) · [Check the decoder comparison](data/load_decoder.csv)

## Reproduce the table comparisons

Use Python 3.9 or newer. The analysis uses only the standard library.

```bash
git clone https://github.com/ThicckThonker/Tool-JEPA.git
cd Tool-JEPA
python3 verify.py
```

The script checks the primary tables against the website, recomputes weighted means within rounding tolerance, identifies the best matched predictors, checks the Plancraft boosting changes and counts policy reversals. Expect 17 primary answerers, 100,296 calls, 1,104 futures and 11 policy reversals. It also checks the additional 11 matched variants, 126 combinations of task, representation, source and decoder, and the median CPU measurements. Open [docs/index.html](docs/index.html) locally for the offline explorer.

| Research question | How to read the evidence |
|---|---|
| Which predictor leads? | In [accuracy.csv](data/accuracy.csv), compare the five Single rows within each domain. The original pipelines differ in feature construction or targets. |
| Does the decoder matter? | In [forecasts.csv](data/forecasts.csv), compare native and matched linear readouts separately on true encodings and forecasts. |
| Can a forecast answer every question? | Compare Query and Future rows. For tethered load with standardized ridge, JEPA answers 273 of 800 questions correctly but completes only two of 200 four-question sets. |
| Does tool selection affect rankings? | The last two columns of accuracy.csv subtract frequency-based selection accuracy from direct language-model selection accuracy in percentage points. The policies leave different calls unresolved. |
| Does boosting help? | Subtract each single-stage score from its four-stage counterpart. Plancraft JEPA gains 2.75 points while the direct MLP loses 4.04 points. |

## Evaluation units

The matrix crosses two acquisition policies, three language models, four prompt variants and budgets of 0, 1, 2, 3, 4, 6 or 10 tools. Each of 990 questions appears in 168 settings. Of 166,320 question–setting pairs, 100,296 reach a fallback. Calls are repeated observations, so they should not be treated as independent questions.

| Domain | Questions | Fallback calls |
|---|---:|---:|
| Plancraft | 496 | 51,744 |
| ScienceWorld | 194 | 21,466 |
| CLEVRER | 200 | 23,652 |
| SimPhysQA | 100 | 3,434 |

Pooled accuracy weights calls equally. Macro accuracy averages the four domain percentages. All accuracy columns are percentages. The separate study covers 4,816 queries about 1,104 futures. Its delta and interval columns report matched JEPA minus matched PCA–MLP in percentage points, with 95% source-group bootstrap intervals. We report differences computed before rounding.

## What changes when we vary the representation?

We replay the same calls with 11 matched models. Frozen [all-MiniLM-L6-v2](https://huggingface.co/Xenova/all-MiniLM-L6-v2/tree/751bff37182d3f1213fa05d7196b954e230abad9) replaces signed text hashes. We pool 384-dimensional token outputs, normalize the vectors, and project them into a 64-dimensional basis fitted on development strings. The quantized ONNX file occupies 22,972,370 bytes. CLEVRER adds 32 components of motion from twelve observed frames. SimPhysQA retains the original numerical predictions. Changing the representation affects the inputs and the candidate targets. These comparisons hold the calls fixed.

| Four-stage JEPA | Primary accuracy | Revised features | Paired change in points [95% interval] |
|---|---:|---:|---:|
| Plancraft | 31.42% | 33.75% | +2.33 [−4.26, 8.80] |
| ScienceWorld | 61.98% | 50.43% | −11.54 [−18.90, −4.15] |
| CLEVRER | 21.24% | 35.25% | +14.01 [5.74, 22.12] |

On CLEVRER, pretrained text alone yields 27.73%. Adding motion changes accuracy by +7.53 points [−1.18, 16.38]. The interval for the combined change excludes zero, while the incremental motion interval includes it. Across all four domains, LLM selection leads on pooled calls for 9 of 11 matched variants and for none with equal domain weights. The primary comparison uses all 17 answerers.

| Evidence | Files |
|---|---|
| Domain counts and paired changes | [Domain scores](data/by_domain.csv), [paired comparisons](data/paired.csv), [motion control](data/clevrer_paired.csv) |
| Selection and coverage | [Policies](data/policies.csv), [policy gaps](data/policy_gaps.csv) |
| Latent width, linear initialization and reconstruction weight | [State scores](data/state_scores.csv), [encoder diagnostics](data/diagnostics.csv), [property counts](data/properties.csv) |
| Effects of decoding the same forecasts | [Paired load comparisons](data/load_decoder.csv) |

## Which answers can one forecast support?

For the controlled study, `true` supplies an encoded reference state and `forecast` supplies a predicted code. Model identifiers record latent width after `z` and the reconstruction weight after `rec`. The linear control initializes a trainable linear encoder and decoder with PCA and uses reconstruction weight four. For PCA, `rec0` marks the absence of this training loss. The native decoder uses each model’s reconstruction map. We fit separate ridge regressions on standardized (`probe`) or unscaled (`raw`) training codes, both with penalty one.

| Tethered-load forecast | PCA–MLP | JEPA | JEPA minus PCA–MLP |
|---|---:|---:|---:|
| Native | 36.12% | 26.50% | −9.625 pp |
| Standardized ridge | 18.88% | 34.12% | +15.250 pp |
| Unscaled ridge | 39.38% | 34.00% | −5.375 pp |

At width eight, standardized ridge recovers 16 positions, 61 swing angles, 9 angular velocities and 187 boundary indicators from 200 JEPA forecasts. Only two forecasts pass all four tests. The product of the four observed success rates is 0.103%. The observed excess is 0.90 percentage points with a 95% trajectory bootstrap interval of [−0.09, 2.37]. Each resample retains both horizons of a trajectory and recomputes the property rates. The interval includes zero.

## Measure local CPU costs

The original QA studies ran on CPU-only GitHub Codespaces. The following **separate microbenchmark** reproduces the dimensions and computations of the single-stage physical JEPA with synthetic normal inputs. It requires Python and NumPy. It runs without model credentials or experiment data.

```bash
python3 -m pip install numpy==2.3.5
python3 benchmark_cpu.py
```

| Workload | Parameters | Weight bytes | Fit (s) | Single forecast (µs) | Peak working set (MiB) |
|---|---:|---:|---:|---:|---:|
| Robotic arm | 6,936 | 55,488 | 0.345 | 25.6 | 31.35 |
| Tethered load | 6,940 | 55,520 | 0.354 | 25.8 | 31.55 |

[Benchmark code](benchmark_cpu.py) · [All ten measurements](data/cpu_profile.json)

We report medians across five fresh processes per task on an Intel Core i7-8700 running Windows, Python 3.12.16 and NumPy 2.3.5. We set numerical libraries to one thread. Each fit uses 150 examples, eleven frames, eight latent coordinates, 64 hidden units, 120 epochs and batches of 32. Each timing averages 10,000 single-example predictions with native decoding after 100 warm-ups. Peak memory includes the Python process. The timings exclude simulation, feature extraction, network calls and scoring. They measure the predictor on this processor and cannot establish end-to-end deployment latency. The original Codespace runs did not log separate per-model resource costs.

## Scope of this release

This package supports analysis of reported aggregates. The demo replays a fixed case. The repository excludes training data, fitted models, private logs and the original setting archive. Readers can recompute reported contrasts from counts and rerun the CPU benchmark. Regenerating individual QA predictions and bootstrap intervals requires the original simulation records and fitted models.

With an existing experiment export, run `python3 verify.py ICWM_2027_results.zip`. The optional check reads `matched_backup_by_setting.csv` and compares each named predictor’s domain scores, pooled and macro accuracy, and both policy gaps with the reported values. The required identifiers are dataset, model, prompt, budget, policy and gate. Each row also supplies calls and per-predictor correct counts.
