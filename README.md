# Tool-JEPA: Tool Selection and CPU-Efficient Fallback Prediction for Reliable Simulation-Based Question Answering

Yuxin Zi¹ · Ashraf Abdul-Muumin² · Tarun Kumar¹ · Suparna Bhattacharya¹ · Kaushik Roy² · Martin Foltin¹

¹ HPE Labs &nbsp; ² University of Alabama

[Project page](https://thicckthonker.github.io/Tool-JEPA/) · [Acquisition protocol](https://thicckthonker.github.io/Tool-JEPA/#experiment) · [Controlled replay](https://thicckthonker.github.io/Tool-JEPA/#selection) · [Reliability](https://thicckthonker.github.io/Tool-JEPA/#policy) · [CPU profiles](https://thicckthonker.github.io/Tool-JEPA/#compute) · [Interactive figures](https://thicckthonker.github.io/Tool-JEPA/#results) · [Research data](data/) · [Reproducibility](#reproducibility)

## Research questions

In retail fulfillment, an operator may need to know whether an item will be available at dispatch and how many units will remain after an order ships. An availability check can answer the first question while leaving the second unresolved.

**RQ1.** With limited tool slots, how does tool selection affect answer coverage, reliability and the CPU time required for fallback prediction?

**RQ2.** How do direct and latent fallback predictors compare in CPU cost and accuracy, and how often does one forecast answer all questions required for a decision?

## Contributions

**Computational consequences of tool selection.** We show how selection changes both the frequency and the composition of fallback requests. When fallback access competes for a slot, selection by historical frequency improves coverage and overall accuracy over direct selection, yet lowers precision and increases estimated CPU demand. With guaranteed fallback, both observation-based policies approach frequency-based selection as uncommon operations become more prevalent.

**Choosing a fallback predictor.** Among matched predictors, the predictor with the lowest CPU cost per forecast differs from the one with the highest pooled accuracy. Direct predictors lead on discrete and text questions and a latent predictor leads on physical questions in single-stage comparisons. For the tethered load, one predictor answers more questions correctly overall yet estimates angular velocity less reliably. This reversal shows why evaluating reuse requires both property-specific and joint accuracy.

## Two-stage anticipatory simulation QA

**Stage 1. Anticipatory tool acquisition.** Before seeing the question, the agent observes the scenario, initial tools, catalog and budget. It selects up to *K* additional operations. Frequency-based selection ranks operations by how often development questions require them. In direct LLM selection, a large language model ranks tools from the observation. In selection guided by predicted questions, the same model proposes one to three questions, links each requested tool to a question and ranks the tools in one response. Only the ranking determines which tools fill the available slots.

**Stage 2. Execution and fallback prediction.** After the question arrives, the agent runs the available operations. If they leave a property unresolved, the agent uses an available fallback predictor or abstains. A returned tool answer stands even if it is incorrect. The controlled tool-selection replay guarantees fallback access. In the separate fallback study, acquiring a predictor costs one slot unless the initial toolset already includes it. Local fitting and inference run on CPUs. LLM tool selection and the original hosted answerer use external services.

[![Figure 1. Both fallback predictors estimate the future physical state before angular velocity is read out.](docs/figure-1.png)](docs/figure-1.png)

**Figure 1.** With one available slot, a state readout supplies angular velocity at one second. A boundary check leaves it unresolved. The lower panels show how additional prediction stages, decoding, joint accuracy and the weighting of calls affect the comparison. [Try this case](https://thicckthonker.github.io/Tool-JEPA/#demo).

[![Figure 2. Tool selection, fallback prediction and the separate test of forecast reuse.](docs/figure-2.png)](docs/figure-2.png)

**Figure 2.** The initial tools stay fixed. The guaranteed set H contains the fallback in the controlled replay and is empty in the fallback study. Selection determines how often the predictor runs. Its cost per forecast and the number of calls determine mean forecast CPU time per request.

## RQ1. Tool selection, reliability and CPU demand

### Controlled replay of tool selection

We replayed the first recorded selections for 990 questions in 574 source groups. Three language models, two acquisition prompt conditions and six budgets (1, 2, 3, 4, 6 and 10 slots) give 35,640 matched cases per policy. Each policy could use four-stage JEPA at no slot cost. Frequency-based selection had the highest system accuracy on the observed mix. On CLEVRER, every question reached the same fallback under all three policies.

All three policies return an answer on every request in the controlled replay, so precision, recall and micro F1 equal system accuracy. Frequency-based selection calls the fallback on 79.43% of requests, compared with 84.50% for predicted questions and 85.17% for direct LLM selection.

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

### Coverage and errors with limited tool slots

In the separate fallback study, the predictor occupies a tool slot unless initially available. Frequency ties follow operation identifiers. An invalid direct LLM selection receives one retry. A second invalid response ends the attempt before execution. Each policy faces 83,160 requests across seven budgets, including zero.

With four-stage JEPA, direct LLM selection yields 13,918 correct answers on 38,292 calls. Frequency-based selection yields 21,804 on 62,004. Adding 11,032 and 12,528 correct answers from other operations gives system accuracies of 30.00% and 41.28%, respectively. Direct LLM selection yields higher fallback accuracy, but frequency-based selection answers more questions correctly overall. System accuracy counts abstentions as incorrect. The [policy comparison](data/accuracy.csv) also depends on aggregation. Direct LLM selection leads for all 17 answerers when each call counts equally. Frequency-based selection leads for 11 when each domain counts equally.

| Policy | Coverage | Precision | Recall | Micro F1 |
| --- | ---: | ---: | ---: | ---: |
| Direct LLM · off | 15.32% | 82.78% | 12.68% | 21.99% |
| Frequency · off | 17.84% | 80.42% | 14.34% | 24.34% |
| Direct LLM · on | 62.18% | 48.25% | 30.00% | 37.00% |
| Frequency · on | 93.35% | 44.23% | 41.28% | 42.70% |

The on condition allows four-stage JEPA when available. The archived off condition counts predictor answers and nearest-transition retrieval in ScienceWorld as abstentions. The latter accounts for 676 answers under direct LLM selection and 792 under frequency-based selection. Neither condition uses a confidence threshold.

Coverage measures the fraction of requests answered. Precision measures the fraction of returned answers that are correct. Recall equals system accuracy because every request has a reference answer. An incorrect answer reduces both precision and recall. Abstentions and terminal format errors reduce coverage and recall. Micro F1 is the harmonic mean of precision and recall.

With fallback enabled, frequency-based selection returns 9,382 more correct answers and 16,540 more wrong answers than direct LLM selection. Coverage rises by 31.17 percentage points and recall by 11.28, while precision falls by 4.03 and micro F1 rises by 5.70. Most of the additional correct answers come from requests that direct selection leaves unanswered.

### CPU demand per incoming request

The same four-stage JEPA predictor serves 46.05% of requests under direct LLM selection and 74.56% under frequency-based selection. Weighting each workload’s median forecast CPU time by its call count and dividing by all incoming requests gives 97.9 and 157.4 µs per request, respectively. With single-stage JEPA the estimates are 28.4 and 45.5 µs. With the single-stage MLP they are 200.4 and 324.8 µs.

For an illustrative mean budget of 100 µs per request, both policies fit with single-stage JEPA. Only direct selection fits with four-stage JEPA at the measured costs. The agent enforces the tool limit. We estimate CPU demand retrospectively, and timing variation matters near the threshold.

## RQ2. Cost and reliability of fallback prediction

### CPU cost per forecast and accuracy

Single-stage JEPA uses the least CPU time per forecast (61.26 µs) and answers 33.20% of fallback calls correctly. The single-stage MLP achieves the highest pooled accuracy among the eleven matched predictors (37.14%) at 435.39 µs per forecast. Four-stage JEPA reaches 35.62% at 211.71 µs. Ridge has the lowest fitting cost.

[![Figure 4. CPU time and archived accuracy for eleven matched predictors.](docs/figure-4.png)](docs/figure-4.png)

**Figure 4.** Forecast CPU time on a logarithmic scale and pooled fallback accuracy. Each highlighted predictor achieves higher accuracy than every faster design. The suffix (4) indicates four stages.

| Predictor | Fit (CPU s) | Peak (MiB) | Forecast (CPU µs) | Accuracy |
| --- | ---: | ---: | ---: | ---: |
| JEPA | 10.34 | 148.9 | 61.26 | 33.20% |
| JEPA (4) | 39.58 | 150.1 | 211.71 | 35.62% |
| Ridge | 0.062 | 152.7 | 307.31 | 32.49% |
| MLP | 12.55 | 151.1 | 435.39 | 37.14% |
| PCA–MLP | 10.86 | 152.7 | 571.66 | 35.72% |
| Ridge (4) | 0.233 | 153.2 | 1002.37 | 32.17% |
| MLP (4) | 38.47 | 153.8 | 1670.85 | 35.79% |
| PCA–MLP (4) | 41.39 | 156.2 | 2813.56 | 34.92% |
| Extra Trees | 12.75 | 273.5 | 12300.49 | 35.86% |
| Mixed (4) | 35.91 | 322.9 | 17419.28 | 34.00% |
| Extra Trees (4) | 114.72 | 605.0 | 67896.97 | 35.96% |

We paired archived accuracy on 100,296 calls with separate CPU measurements of refitted predictors. We timed five workloads on a Windows host with an Intel Core i7-8700 and one numerical thread per worker. For each workload we used the median of three trials and weighted forecast times by archived call counts. Fitting time sums the five workloads. Peak memory is the largest process working set.

Forecast time includes scaling, prediction and target decoding. It excludes observation encoding, simulator execution, hosted calls, tool selection and answer lookup. We timed CLEVRER on development inputs. The original arm fitting split could not be fully verified, and regenerated physical predictions differed from the archive. These estimates characterize the profiled implementations on one host. They do not measure end-to-end latency.

### Direct and latent fallback predictors by question type

The matrix crosses frequency-based and direct LLM selection, three language models, four prompt variants and budgets of 0, 1, 2, 3, 4, 6 or 10 tools. Each of 990 questions appears in 168 settings. Of 166,320 question–setting pairs, 100,296 reach a fallback. These calls cover 873 distinct questions from 529 source groups. Calls are repeated observations, so they should not be treated as independent questions.

| Domain | Target of prediction | Questions | Calls | Best matched single-stage predictor | Accuracy |
|---|---|---:|---:|---|---:|
| Plancraft | Inventory answer | 496 | 51,744 | Multilayer perceptron | 31.74% |
| ScienceWorld | Text answer | 194 | 21,466 | Ridge regression | 68.87% |
| CLEVRER | Answer about object interactions | 200 | 23,652 | Extra Trees | 28.95% |
| SimPhysQA | Future physical state | 100 | 3,434 | PCA–MLP | 48.98% |

A **direct predictor** estimates the target required by the question from the available inputs. A **latent predictor** first predicts a compact representation and then decodes it to recover the target. PCA–MLP predicts principal components with a neural network. The joint-embedding predictive architecture (JEPA) learns the representation during training. On SimPhysQA, PCA–MLP reaches 48.98% accuracy, compared with 34.83% for Extra Trees, the strongest direct predictor, and 33.02% for JEPA.

The [primary comparison](data/accuracy.csv) holds inputs, targets, answer rules and training splits fixed within each domain for five single-stage predictors, their four-stage counterparts and one mixed ensemble. The stages here refer to successive fits within a predictor. The six original pipelines use different inputs or targets and provide separate comparisons of complete answerers.

### Successive corrections and input representations

On Plancraft, fitting three successive corrections to the initial prediction raises JEPA accuracy by 2.75 percentage points and lowers the direct MLP’s accuracy by 4.04 points. The four-stage models reuse the calls and readout of their respective first stages. Across all domains, the additional JEPA stages correct 4,284 errors and introduce 1,856. The resulting 2,428 additional correct answers correspond to 2.42 points over 100,296 calls and 1.46 points over 166,320 cases.

We replay the same calls with 11 matched models. Frozen [all-MiniLM-L6-v2](https://huggingface.co/Xenova/all-MiniLM-L6-v2/tree/751bff37182d3f1213fa05d7196b954e230abad9) replaces signed text hashes. We pool 384-dimensional token outputs, normalize the vectors, and project them into a 64-dimensional basis fitted on development strings. The quantized ONNX file occupies 22,972,370 bytes. CLEVRER adds 32 components of motion from twelve observed frames. SimPhysQA retains the original numerical predictions. Changing the representation affects the inputs and the candidate targets. These comparisons hold the calls fixed.

| Four-stage JEPA | Primary accuracy | Revised features | Paired change in points [95% interval] |
|---|---:|---:|---:|
| Plancraft | 31.42% | 33.75% | +2.33 [−4.26, 8.80] |
| ScienceWorld | 61.98% | 50.43% | −11.54 [−18.90, −4.15] |
| CLEVRER | 21.24% | 35.25% | +14.01 [5.74, 22.12] |

On CLEVRER, pretrained text alone yields 27.73%. Adding motion changes accuracy by +7.53 points [−1.18, 16.38]. The interval for the combined change excludes zero, while the incremental motion interval includes it. Across all four domains, direct LLM selection leads on pooled calls for 9 of 11 matched variants and for none with equal domain weights. The primary comparison uses all 17 answerers.

### Reusing one forecast across questions

In the fallback study, 3,434 SimPhysQA calls correspond to 1,934 distinct forecasts when requests share a trajectory and horizon within the same policy, model, prompt and budget. Reuse could avoid 1,500 forecasts (43.68%). This estimate excludes cache overhead.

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

### Separate synthetic timing control

We trained and evaluated the local predictors in CPU-only GitHub Codespaces. We measured the cost of the single-stage physical JEPA separately on synthetic arrays that match the experimental dimensions.

| Workload | Parameters | Weight bytes | Fit (s) | Wall time per forecast (µs) | Peak working set (MiB) |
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
| CPU profiles and demand | [Eleven matched predictors](data/cpu_matched.csv), [workload timings and call counts](data/cpu_workloads.csv) |
| Answer reliability | [Counts and metrics with fallback on and off](data/reliability.csv) |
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

The [verification script](verify.py) checks the website against the published aggregates, including the controlled tool-selection replay, the individual property counts and the change in ranking under reweighting. It verifies 17 primary answerers, 11 matched variants with revised features, 126 representation conditions, CPU demand under each policy and the reliability metrics. The [interactive figures](docs/index.html) also run offline.

This package supports analysis of reported aggregates. The demo replays a fixed case. The repository excludes training data, fitted models, private logs and the original setting archive. Readers can recompute reported contrasts from counts and rerun the synthetic timing control. Regenerating individual QA predictions and bootstrap intervals requires the original simulation records and fitted models.

With an existing experiment export, run `python3 verify.py ICWM_2027_results.zip`. The optional check reads `matched_backup_by_setting.csv` and compares each named predictor’s domain scores, pooled and macro accuracy, and both policy gaps with the reported values. The required identifiers are dataset, model, prompt, budget, policy and gate. Each row also supplies calls and per-predictor correct counts.
