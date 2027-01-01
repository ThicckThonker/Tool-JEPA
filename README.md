# Evaluating Direct and Latent Fallback Predictors in Budget-Constrained, Anticipatory Tool-Based Simulation Question Answering

Yuxin Zi¹ · Ashraf Abdul-Muumin² · Tarun Kumar¹ · Suparna Bhattacharya¹ · Kaushik Roy² · Martin Foltin¹

¹ HPE Labs &nbsp; ² University of Alabama

[Project page](https://thicckthonker.github.io/Tool-JEPA/) · [Acquisition protocol](https://thicckthonker.github.io/Tool-JEPA/#experiment) · [Controlled replay](https://thicckthonker.github.io/Tool-JEPA/#selection) · [Interactive figures](https://thicckthonker.github.io/Tool-JEPA/#results) · [Research data](data/) · [Reproducibility](#reproducibility)

## Research question

In retail fulfillment, an operator may need to know whether an item will be available at dispatch and how many units will remain after an order ships. An availability check can answer the first question while leaving the second unresolved. When the mix of questions changes, which properties can a simulation question answering (QA) agent reliably predict with the tools it selected in advance?

We compare **direct and latent fallback predictors** on the same unresolved requests. In the matched single-stage comparison, direct predictors lead on discrete and text-based questions, while PCA–MLP, a latent predictor, leads on questions about future physical states. When a decision requires several answers, we also need to know how often a single forecast supplies all of them correctly.

## Experimental design

### Two-stage anticipatory simulation QA

**Stage 1. Anticipatory tool acquisition.** Before seeing the question, the agent observes the scenario, initial tools, catalog and budget. It selects up to *K* additional operations. Frequency-based selection ranks operations by how often development questions require them. In direct LLM selection, a large language model ranks tools from the observation. In selection guided by predicted questions, the same model proposes one to three questions, links each requested tool to a question and ranks the tools in one response. Only the ranking determines which tools fill the available slots.

**Stage 2. Execution and fallback prediction.** After the question arrives, the agent runs the available operations. If they leave a property unresolved, the agent uses an available fallback predictor or abstains. A returned tool answer stands even if it is incorrect. The controlled tool-selection replay guarantees fallback access. In the separate fallback study, acquiring a predictor costs one slot unless the initial toolset already includes it. Local fitting and inference run on CPUs. LLM tool selection and the original hosted answerer use external services.

[![Figure 1. Both fallback predictors estimate the future physical state before angular velocity is read out.](docs/figure-1.png)](docs/figure-1.png)

**Figure 1.** The agent selects one tool before it knows the question. A state readout supplies angular velocity. A boundary check leaves it unresolved. [Try this case](https://thicckthonker.github.io/Tool-JEPA/#demo).

[![Figure 2. Tool selection, fallback prediction and the separate test of forecast reuse.](docs/figure-2.png)](docs/figure-2.png)

**Figure 2.** The initial toolset stays fixed. The guaranteed set *H* contains the fallback in the replay and is empty in the fallback study. The agent adds the first *K* distinct eligible identifiers from the ranking, or all if fewer remain.

### Controlled replay of tool selection

We replayed the first recorded selections for 990 questions in 574 source groups. Three language models, two acquisition prompt conditions and six budgets (1, 2, 3, 4, 6 and 10 slots) give 35,640 matched cases per policy. Each policy could use four-stage JEPA at no slot cost. Frequency-based selection had the highest system accuracy on the observed mix. On CLEVRER, every question reached the same fallback under all three policies.

| System accuracy | Frequency | Direct LLM | Predicted questions |
|---|---:|---:|---:|
| Plancraft | 43.53% | 43.11% | 43.36% |
| ScienceWorld | 63.75% | 63.43% | 63.43% |
| CLEVRER | 21.00% | 21.00% | 21.00% |
| SimPhysQA | 55.83% | 41.39% | 44.39% |
| Pooled | 44.18% | 42.45% | 42.88% |

We kept the original tool menus and prompts. Both LLM policies had to return a JSON object with a list of string identifiers. We accepted enclosing code fences and checked only the ranking. An invalid response added no tools and received no retry. We removed duplicates, ineligible operations and the fallback before applying the budget. For frequency ties at the cutoff, we averaged over all equally likely tied subsets. Questions and tool links were generated jointly with the ranking. We score the agent’s answers to the actual questions.

A question requires an uncommon operation if at least one required operation occurs in fewer than 20% of development questions for its catalog. We identified 287 such questions. We varied their share within each dataset while preserving the dataset’s overall weight and keeping selections and answers fixed.

[![Figure 3. Both observation-based policies narrow the accuracy gap with frequency as more questions require uncommon operations.](docs/figure-3.png)](docs/figure-3.png)

**Figure 3.** Accuracy relative to frequency-based selection, averaged across the six budgets, three LLMs and two acquisition prompt conditions. [Reported system accuracies](data/selection_replay.csv) include the observed mix, the five reweighted mixes, the one-slot comparison and the validation sensitivity check.

As the share rose from 0% to 100%, absolute accuracy fell for all three policies. Relative to frequency, selection guided by predicted questions gained 1.68 percentage points (95% interval 1.06 to 2.32) and direct LLM selection gained 1.96 (1.20 to 2.76). The difference in these changes was −0.28 points (−0.63 to 0.09). Both policies narrowed the gap. The comparison does not establish an additional benefit from predicting questions. Intervals use 10,000 paired bootstrap samples of source groups within datasets.

With one slot and only questions requiring uncommon operations, predicted questions yielded 31.02% accuracy, direct LLM selection 30.77% and frequency 30.18%. Two smelting questions and one robotic-arm question accounted for the differences. On the observed mix across budgets, accepting a single JSON object surrounded by prose changed the advantage over direct LLM selection from +0.43 to −0.05 points (95% interval −0.16 to 0.06).

### Fallback predictor study

In this study the fallback occupies a slot unless initially available. Frequency ties are resolved by operation identifier. An invalid direct LLM selection receives one retry. If it remains invalid, the attempt ends before execution.

The matrix crosses frequency-based and direct LLM selection, three language models, four prompt variants and budgets of 0, 1, 2, 3, 4, 6 or 10 tools. Each of 990 questions appears in 168 settings. Of 166,320 question–setting pairs, 100,296 reach a fallback. Calls are repeated observations, so they should not be treated as independent questions.

| Domain | Target of prediction | Questions | Calls | Best matched single-stage predictor | Accuracy |
|---|---|---:|---:|---|---:|
| Plancraft | Inventory transition | 496 | 51,744 | Multilayer perceptron | 31.74% |
| ScienceWorld | Textual state transition | 194 | 21,466 | Ridge regression | 68.87% |
| CLEVRER | Answer about object interactions | 200 | 23,652 | Extra Trees | 28.95% |
| SimPhysQA | Future physical state | 100 | 3,434 | PCA–MLP | 48.98% |

A **direct predictor** estimates the target required by the question from the available inputs. A **latent predictor** first predicts a compact representation and then decodes it to recover the target. PCA–MLP predicts principal components with a neural network. The joint-embedding predictive architecture (JEPA) learns the representation during training. On SimPhysQA, PCA–MLP reaches 48.98% accuracy, compared with 34.83% for Extra Trees, the strongest direct predictor, and 33.02% for JEPA.

The [primary comparison](data/accuracy.csv) holds inputs, targets, answer rules and training splits fixed within each domain for five single-stage predictors, their four-stage counterparts and one mixed ensemble. The stages here refer to successive fits within a predictor. The six original pipelines use different inputs or targets and provide separate comparisons of complete answerers.

### Reusing one forecast across questions

The separate [forecast reuse study](data/forecasts.csv) compares two latent predictors, PCA–MLP and JEPA. Each produces one forecast before seeing any questions about that state. We apply each decoder first to an encoded reference state and then to the predicted representation of the same state. This tests which properties the decoder can recover and how forecasting affects those answers.

We score 4,816 questions about 704 inventory states, 200 robotic-arm states and 200 tethered-load states. **Individual accuracy** is the fraction of questions answered correctly. **Joint accuracy** is the fraction of states for which a single forecast answers every question correctly.

| Tethered-load forecast | PCA–MLP | JEPA | JEPA minus PCA–MLP |
|---|---:|---:|---:|
| Native | 36.12% | 26.50% | −9.625 pp |
| Standardized ridge | 18.88% | 34.12% | +15.250 pp |
| Unscaled ridge | 39.38% | 34.00% | −5.375 pp |

The [paired decoder comparison](data/load_decoder.csv) uses the same 800 questions and the same eight-coordinate forecasts throughout. Under standardized ridge, JEPA answers 122 more questions than PCA–MLP. Its gains on position, swing angle and boundary status outweigh its deficit on angular velocity. With unscaled ridge, PCA–MLP recovers 164 additional answers and JEPA loses one on balance. The change in decoder alone reverses their ranking.

| Correct answers per 200 load states | Position | Swing angle | Angular velocity | Boundary | Total |
|---|---:|---:|---:|---:|---:|
| PCA–MLP, standardized ridge | 0 | 0 | 33 | 118 | 151 |
| JEPA, standardized ridge | 16 | 61 | 9 | 187 | 273 |
| PCA–MLP, unscaled ridge | 28 | 71 | 33 | 183 | 315 |
| JEPA, unscaled ridge | 15 | 60 | 10 | 187 | 272 |

With standardized ridge decoding, JEPA answers 273 of 800 tethered-load questions correctly. Only nine of its 200 forecasts meet the angular velocity tolerance. Two answer all four questions correctly, giving 1% joint accuracy. PCA–MLP answers 151 of 800 questions correctly and has 0% joint accuracy. The [property counts](data/properties.csv) also support a sensitivity analysis. If the fraction of angular velocity questions is *t* and the other three properties share the remaining weight equally, the JEPA advantage in percentage points is **100 × [146(1 − t)/3 − 24t] / 200**. The sign changes near 67%. This calculation reweights the observed outcomes. The acquisition policies were evaluated separately.

### Tool selection, fallback accuracy and system accuracy

In the fallback study, each policy encounters 83,160 cases. With four-stage JEPA, direct LLM selection yields 13,918 correct answers on 38,292 calls. Frequency-based selection yields 21,804 on 62,004. Adding 11,032 and 12,528 correct answers from other operations gives system accuracies of 30.00% and 41.28%, respectively. Direct LLM selection yields higher fallback accuracy, but frequency-based selection answers more questions correctly overall. System accuracy counts abstentions as incorrect. The [policy comparison](data/accuracy.csv) also depends on aggregation. Direct LLM selection leads for all 17 answerers when each call counts equally. Frequency-based selection leads for 11 when each domain counts equally.

### Successive corrections and input representations

On Plancraft, fitting three successive corrections to the initial prediction raises JEPA accuracy by 2.75 percentage points and lowers the direct MLP’s accuracy by 4.04 points. The four-stage models reuse the calls and readout of their respective first stages. Across all domains, the additional JEPA stages correct 4,284 errors and introduce 1,856. The resulting 2,428 additional correct answers correspond to 2.42 points over 100,296 calls and 1.46 points over 166,320 cases.

We replay the same calls with 11 matched models. Frozen [all-MiniLM-L6-v2](https://huggingface.co/Xenova/all-MiniLM-L6-v2/tree/751bff37182d3f1213fa05d7196b954e230abad9) replaces signed text hashes. We pool 384-dimensional token outputs, normalize the vectors, and project them into a 64-dimensional basis fitted on development strings. The quantized ONNX file occupies 22,972,370 bytes. CLEVRER adds 32 components of motion from twelve observed frames. SimPhysQA retains the original numerical predictions. Changing the representation affects the inputs and the candidate targets. These comparisons hold the calls fixed.

| Four-stage JEPA | Primary accuracy | Revised features | Paired change in points [95% interval] |
|---|---:|---:|---:|
| Plancraft | 31.42% | 33.75% | +2.33 [−4.26, 8.80] |
| ScienceWorld | 61.98% | 50.43% | −11.54 [−18.90, −4.15] |
| CLEVRER | 21.24% | 35.25% | +14.01 [5.74, 22.12] |

On CLEVRER, pretrained text alone yields 27.73%. Adding motion changes accuracy by +7.53 points [−1.18, 16.38]. The interval for the combined change excludes zero, while the incremental motion interval includes it. Across all four domains, direct LLM selection leads on pooled calls for 9 of 11 matched variants and for none with equal domain weights. The primary comparison uses all 17 answerers.

## Local computation

We trained and evaluated the local predictors in CPU-only GitHub Codespaces. We measured the cost of the single-stage physical JEPA separately on synthetic arrays that match the experimental dimensions.

| Workload | Parameters | Weight bytes | Fit (s) | Single forecast (µs) | Peak working set (MiB) |
|---|---:|---:|---:|---:|---:|
| Robotic arm | 6,936 | 55,488 | 0.345 | 25.6 | 31.35 |
| Tethered load | 6,940 | 55,520 | 0.354 | 25.8 | 31.55 |

[Benchmark code](benchmark_cpu.py) · [All ten measurements](data/cpu_profile.json)

We report medians across five fresh processes per task on an Intel Core i7-8700 running Windows, Python 3.12.16 and NumPy 2.3.5. We set numerical libraries to one thread. Each fit uses 150 examples, eleven frames, eight latent coordinates, 64 hidden units, 120 epochs and batches of 32. Each timing averages 10,000 single-example predictions with native decoding after 100 warm-ups. Peak memory includes the Python process. The timings exclude simulation, feature extraction, network calls and scoring. They measure the predictor on this processor and cannot establish end-to-end deployment latency. The original Codespace runs did not log separate per-model resource costs.

## Reproducibility

| Evidence | Files |
|---|---|
| Domain counts and paired changes | [Domain scores](data/by_domain.csv), [paired comparisons](data/paired.csv), [motion control](data/clevrer_paired.csv) |
| Controlled tool-selection replay | [System accuracy by dataset, mix and validation rule](data/selection_replay.csv) |
| Fallback study selection and coverage | [Policies](data/policies.csv), [policy gaps](data/policy_gaps.csv) |
| Latent width, linear initialization and reconstruction weight | [State scores](data/state_scores.csv), [encoder diagnostics](data/diagnostics.csv), [property counts](data/properties.csv) |
| Effects of decoding the same forecasts | [Paired load comparisons](data/load_decoder.csv) |

For the forecast reuse study, `true` supplies an encoded reference state and `forecast` supplies a predicted code. Model identifiers record latent width after `z` and the reconstruction weight after `rec`. The linear control initializes a trainable linear encoder and decoder with PCA and uses reconstruction weight four. For PCA, `rec0` marks the absence of this training loss. The native decoder uses each model’s reconstruction map. We fit separate ridge regressions on standardized (`probe`) or unscaled (`raw`) training codes, both with penalty one.

The table checks use the Python standard library. The separate CPU benchmark requires NumPy. The following commands assume Python 3.12.

```bash
git clone https://github.com/ThicckThonker/Tool-JEPA.git
cd Tool-JEPA
python3 verify.py
python3 -m pip install numpy==2.3.5
python3 benchmark_cpu.py
```

The [verification script](verify.py) checks the website against the published aggregates, including the controlled tool-selection replay, the individual property counts and the change in ranking under reweighting. It verifies 17 primary answerers, 11 matched variants with revised features, 126 representation conditions and the CPU measurements. The [interactive figures](docs/index.html) also run offline.

This package supports analysis of reported aggregates. The demo replays a fixed case. The repository excludes training data, fitted models, private logs and the original setting archive. Readers can recompute reported contrasts from counts and rerun the CPU benchmark. Regenerating individual QA predictions and bootstrap intervals requires the original simulation records and fitted models.

With an existing experiment export, run `python3 verify.py ICWM_2027_results.zip`. The optional check reads `matched_backup_by_setting.csv` and compares each named predictor’s domain scores, pooled and macro accuracy, and both policy gaps with the reported values. The required identifiers are dataset, model, prompt, budget, policy and gate. Each row also supplies calls and per-predictor correct counts.
