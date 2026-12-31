# Evaluating Direct and Latent Fallback Predictors in Budget-Constrained, Anticipatory Tool-Based Simulation Question Answering

Yuxin Zi¹ · Ashraf Abdul-Muumin² · Tarun Kumar¹ · Suparna Bhattacharya¹ · Kaushik Roy² · Martin Foltin¹

¹ HPE Labs &nbsp; ² University of Alabama

[Project page](https://thicckthonker.github.io/Tool-JEPA/) · [Acquisition protocol](https://thicckthonker.github.io/Tool-JEPA/#experiment) · [Interactive figures](https://thicckthonker.github.io/Tool-JEPA/#results) · [Research data](data/) · [Reproducibility](#reproducibility)

## Research question

Which properties of a simulated future can an agent reliably predict when it must select tools before seeing the question and must train and run its local models on CPUs? The two constraints interact. Acquiring an operation that computes a particular property changes both how often the agent needs a learned forecast and which properties that forecast must preserve. We study this relationship by comparing predictors on identical calls and by asking several questions about each of a separate set of future states.

## Experimental design

### Acquisition and prediction

An agent observes the scenario, its initial tools and the catalog of available operations. A policy selects up to *K* additional tools using either development frequencies or a language model that observes the scenario. After the agent commits to the selection, it sees the question. The executor first applies the available domain operations. If they leave the answer unresolved, the agent can invoke an installed predictor. Acquiring that operation consumes one slot when it is absent from the initial set. Without an applicable operation the agent abstains. The CPU constraint covers local fitting and inference. Language-model acquisition and the original hosted answerer use external services.

The matrix crosses two acquisition policies, three language models, four prompt variants and budgets of 0, 1, 2, 3, 4, 6 or 10 tools. Each of 990 questions appears in 168 settings. Of 166,320 question–setting pairs, 100,296 reach a fallback. Calls are repeated observations, so they should not be treated as independent questions.

| Domain | Target of prediction | Questions | Calls | Best matched single-stage predictor | Accuracy |
|---|---|---:|---:|---|---:|
| Plancraft | Inventory transition | 496 | 51,744 | Multilayer perceptron | 31.74% |
| ScienceWorld | Textual state transition | 194 | 21,466 | Ridge regression | 68.87% |
| CLEVRER | Answer about object interactions | 200 | 23,652 | Extra Trees | 28.95% |
| SimPhysQA | Future physical state | 100 | 3,434 | PCA–MLP | 48.98% |

The [primary comparison](data/accuracy.csv) holds observations, targets, readouts and training splits fixed within each domain for five single-stage models, five four-stage models and one mixed ensemble. The six original pipelines estimate the effect of replacing a complete answerer because their features or targets differ. Direct models estimate target vectors. PCA–MLP forecasts principal components with a neural network. Our compact joint-embedding predictive architecture (JEPA) learns a target representation and trains a predictor to estimate that representation from context. Both latent approaches decode their forecasts before the same scoring rule applies.

### Recovering several properties from one state

The [controlled study](data/forecasts.csv) separates the information a code preserves from the information the model predicts. We encode a known future and then substitute a predicted code for that same future. Each decoder remains fixed across the two evaluations. We score 4,816 answers about 704 inventory states, 200 robotic-arm states and 200 tethered-load states. A state counts as complete only if every answer derived from it is correct.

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

Only nine JEPA forecasts meet the angular velocity tolerance under standardized ridge. Two of those meet all four requirements. The [property counts](data/properties.csv) also support a sensitivity analysis. If the fraction of angular velocity questions is *t* and the other three properties share the remaining weight equally, the JEPA advantage in percentage points is **100 × [146(1 − t)/3 − 24t] / 200**. The sign changes near 67%. This calculation reweights the observed outcomes. The acquisition policies were evaluated separately.

### Conditional accuracy and the performance of the agent

Each policy encounters 83,160 cases. With four-stage JEPA, language-model acquisition yields 13,918 correct answers on 38,292 calls. Frequency-based acquisition yields 21,804 on 62,004. Adding 11,032 and 12,528 correct answers from other operations gives system accuracies of 30.00% and 41.28%, respectively. The policy with higher accuracy on its calls answers fewer questions correctly overall. The [policy comparison](data/accuracy.csv) also depends on aggregation. Language-model acquisition leads for all 17 answerers when each call counts equally. Frequency acquisition leads for 11 when each domain counts equally.

### Model capacity and input representation

On Plancraft, fitting three additional stages to the residual target raises JEPA accuracy by 2.75 percentage points and lowers direct neural accuracy by 4.04 points. The four-stage models reuse the calls and readout of their respective first stages. Across all domains, the additional JEPA stages correct 4,284 errors and introduce 1,856. The resulting 2,428 additional answers correspond to 2.42 points over 100,296 calls and 1.46 points over 166,320 cases.

We replay the same calls with 11 matched models. Frozen [all-MiniLM-L6-v2](https://huggingface.co/Xenova/all-MiniLM-L6-v2/tree/751bff37182d3f1213fa05d7196b954e230abad9) replaces signed text hashes. We pool 384-dimensional token outputs, normalize the vectors, and project them into a 64-dimensional basis fitted on development strings. The quantized ONNX file occupies 22,972,370 bytes. CLEVRER adds 32 components of motion from twelve observed frames. SimPhysQA retains the original numerical predictions. Changing the representation affects the inputs and the candidate targets. These comparisons hold the calls fixed.

| Four-stage JEPA | Primary accuracy | Revised features | Paired change in points [95% interval] |
|---|---:|---:|---:|
| Plancraft | 31.42% | 33.75% | +2.33 [−4.26, 8.80] |
| ScienceWorld | 61.98% | 50.43% | −11.54 [−18.90, −4.15] |
| CLEVRER | 21.24% | 35.25% | +14.01 [5.74, 22.12] |

On CLEVRER, pretrained text alone yields 27.73%. Adding motion changes accuracy by +7.53 points [−1.18, 16.38]. The interval for the combined change excludes zero, while the incremental motion interval includes it. Across all four domains, LLM selection leads on pooled calls for 9 of 11 matched variants and for none with equal domain weights. The primary comparison uses all 17 answerers.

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
| Selection and coverage | [Policies](data/policies.csv), [policy gaps](data/policy_gaps.csv) |
| Latent width, linear initialization and reconstruction weight | [State scores](data/state_scores.csv), [encoder diagnostics](data/diagnostics.csv), [property counts](data/properties.csv) |
| Effects of decoding the same forecasts | [Paired load comparisons](data/load_decoder.csv) |

For the controlled study, `true` supplies an encoded reference state and `forecast` supplies a predicted code. Model identifiers record latent width after `z` and the reconstruction weight after `rec`. The linear control initializes a trainable linear encoder and decoder with PCA and uses reconstruction weight four. For PCA, `rec0` marks the absence of this training loss. The native decoder uses each model’s reconstruction map. We fit separate ridge regressions on standardized (`probe`) or unscaled (`raw`) training codes, both with penalty one.

The table checks use the Python standard library. The separate CPU benchmark requires NumPy. The following commands assume Python 3.12.

```bash
git clone https://github.com/ThicckThonker/Tool-JEPA.git
cd Tool-JEPA
python3 verify.py
python3 -m pip install numpy==2.3.5
python3 benchmark_cpu.py
```

The [verification script](verify.py) checks the website against the published aggregates, including the individual property counts and the change in ranking under reweighting. It verifies 17 primary answerers, 11 matched variants with revised features, 126 representation conditions and the CPU measurements. The [interactive figures](docs/index.html) also run offline.

This package supports analysis of reported aggregates. The demo replays a fixed case. The repository excludes training data, fitted models, private logs and the original setting archive. Readers can recompute reported contrasts from counts and rerun the CPU benchmark. Regenerating individual QA predictions and bootstrap intervals requires the original simulation records and fitted models.

With an existing experiment export, run `python3 verify.py ICWM_2027_results.zip`. The optional check reads `matched_backup_by_setting.csv` and compares each named predictor’s domain scores, pooled and macro accuracy, and both policy gaps with the reported values. The required identifiers are dataset, model, prompt, budget, policy and gate. Each row also supplies calls and per-predictor correct counts.
