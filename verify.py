"""Check the embedded tables and optionally compare a fresh replay export."""
import csv
import io
import json
from pathlib import Path
import sys
import zipfile

html = (Path(__file__).parent / "docs/index.html").read_text(encoding="utf-8")
data = json.loads(html.split('id="evidence">')[1].split("</script>")[0])
calls, rows, probe = data["calls"], data["models"], data["probe"]


def check(ok, message):
    if not ok:
        raise ValueError(message)


check(sum(calls) == 100296 and len(set(r[0] for r in rows)) == len(rows) == 17, "matrix")
for name, *scores in rows:
    check(len(scores) == 8, name)
    pooled = sum(n * a for n, a in zip(calls, scores)) / sum(calls)
    macro = sum(scores[:4]) / 4
    # Inputs and reported means are independently rounded to two decimals.
    check(abs(pooled - scores[4]) <= .01001 and abs(macro - scores[5]) <= .01001, name)
check(all(r[7] > 0 for r in rows) and sum(r[8] < 0 for r in rows) == 11, "policy signs")
plancraft = {r[0]: r[1] for r in rows}
for model, delta in (("JEPA", 2.75), ("MLP", -4.04)):
    check(round(plancraft["Boosted "+model] - plancraft["Single "+model], 2) == delta, model)
check(len(probe) == 12 and probe[0][:4] == probe[6][:4], "study")
for start in (0, 6):
    for unit, total in (("Query", 4816), ("Future", 1104)):
        check(sum(int(r[2]) for r in probe[start:start+6] if r[1] == unit) == total, unit)
for r in probe:
    check(len(r) == 11, r)
    pca, jepa, delta, low, high = map(float, r[6:])
    check(low <= delta <= high and abs(jepa-pca-delta) <= .011, r)
check([round(float(r[7])*int(r[2])/100) for r in probe[-2:]] == [273, 2], "load")
print("Aggregate checks passed for 17 answerers, 100296 calls and 1104 futures.")

def read_csv(name):
    with (Path(__file__).parent / "data" / name).open(encoding="utf-8") as f:
        return list(csv.reader(f))[1:]


check([[r[0], *map(float, r[1:])] for r in read_csv("accuracy.csv")] == rows, "accuracy export")
check([["true" if i < 6 else "forecast", *r] for i, r in enumerate(probe)]
      == read_csv("forecasts.csv"), "forecast export")
print("Both CSV files match the interactive explorer.")
for family in ("Single", "Boosted"):
    for i, domain in enumerate(data["domains"], 1):
        best = max((r for r in rows if r[0].startswith(family)), key=lambda r: r[i])
        print(f"{domain:13} {best[0]:22} {best[i]:.2f}%")
print("Policy sign reversals:", sum(r[7]*r[8] < 0 for r in rows))
print("Incomplete futures account for", 273-2*4, "of 273 correct load answers.")

if len(sys.argv) > 1:
    from collections import Counter
    with zipfile.ZipFile(sys.argv[1]) as z:
        raw = list(csv.DictReader(io.StringIO(z.read("matched_backup_by_setting.csv").decode())))
    keys = ("dataset", "model", "prompt", "budget", "policy", "gate")
    check(len({tuple(r[k] for k in keys) for r in raw}) == len(raw), "duplicate setting")
    families = ["extra_trees", "ridge", "neural_mlp", "pca_mlp", "jepa"]
    names = ["original", *families, *["single_"+f for f in families],
             *["boost_"+f for f in families], "boost_mixed"]
    counts = Counter()
    for r in raw:
        ds, policy = r["dataset"], r["policy"]
        check(ds in data["domains"] and policy in ("direct", "frequency")
              and r["gate"] == "fallback_allowed", "unexpected setting")
        n = int(r["calls"])
        counts[ds, policy, "calls"] += n
        for key in names:
            hits = int(r[key])
            check(0 <= hits <= n, key)
            counts[ds, policy, key] += hits

    def rates(key, policies):
        def get(ds, col):
            return sum(counts[ds, p, col] for p in policies)
        totals = [get(ds, "calls") for ds in data["domains"]]
        hits = [get(ds, key) for ds in data["domains"]]
        if len(policies) == 2:
            check(totals == calls, "call counts")
        pct = [100*h/n for h, n in zip(hits, totals)]
        return [*pct, 100*sum(hits)/sum(totals), sum(pct)/4]

    for key, (name, *expected) in zip(names, rows):
        actual = rates(key, ["direct", "frequency"])
        direct, freq = rates(key, ["direct"]), rates(key, ["frequency"])
        actual.extend([direct[i]-freq[i] for i in (4, 5)])
        for i, (a, b) in enumerate(zip(actual, expected)):
            check(abs(a-b) <= .00501, (name, i, a, b))
    print("All named domain scores, means and policy differences match the setting archive.")

# Supplemental comparisons use matched models only. They reuse the original calls.
from math import isclose, prod
from statistics import median


def records(name):
    with (Path(__file__).parent / "data" / (name+".csv")).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def close(x, y):
    return isclose(float(x), float(y), abs_tol=1e-8)


controls = json.loads(html.split('id="controls">')[1].split("</script>")[0])
domain_rows = {(r['features'],r['method'],r['dataset']): r for r in records('by_domain')}
policies = {(r['features'],r['method'],r['policy']): r for r in records('policies')}
gaps = {(r['features'],r['method']): r for r in records('policy_gaps')}
check(len(controls['modern']) == len(controls['keys']) == 11, 'matched variants')
for i, (method, scores) in enumerate(zip(controls['keys'],controls['modern'])):
    check(scores[0] == rows[i+6][0], method)
    for features in ('original_features','pretrained'):
        results = [domain_rows[features,method,d] for d in data['domains']]
        check([int(r['calls']) for r in results] == calls, method)
        rates = [100*int(r['correct_calls'])/int(r['calls']) for r in results]
        hits = sum(int(r['correct_calls']) for r in results)
        a,b = [policies[features,method,p] for p in ('direct','frequency')]
        check(int(a['correct_calls'])+int(b['correct_calls']) == hits, method)
        check([int(a['calls']),int(b['calls'])] == [38292,62004], method)
        diff = [float(a[k])-float(b[k]) for k in ('pooled_pct','macro_pct','system_pct')]
        for d,k in zip(diff,('pooled','macro','system')):
            check(close(d,gaps[features,method]['llm_minus_frequency_'+k+'_pp']),method)
        actual = rates+[100*hits/sum(calls),sum(rates)/4]+diff[:2]
        if features == 'pretrained':
            check(all(close(x,y) for x,y in zip(actual,scores[1:])), method)
        else:
            check(all(abs(x-y)<=.00501 for x,y in zip(actual,rows[i+6][1:])),method)
check(sum(s[7]>0 for s in controls['modern']) == 9 and
      all(s[8]<0 for s in controls['modern']), 'pretrained policy comparison')
for name in ('paired','load_decoder','clevrer_paired'):
    for r in records(name):
        n = int(r['calls']) if 'calls' in r else (800 if r['unit']=='individual' else 200)
        check(close(100*(int(r['fixed'])-int(r['lost']))/n,r['net_pp']),r)
        check(float(r['lo_pp'])<=float(r['hi_pp']),r)
states = records('state_scores')
properties = records('properties')
key = lambda r: (r['domain'], r['model'], r['source'], r['decoder'])
index = {key(r):r for r in states}
check(len(index)==len(states)==126,'state grid')
for r in states:
    properties_here = [q for q in properties if key(q)==key(r)]
    check(sum(int(q['correct']) for q in properties_here)==int(r['correct']),key(r))
    check(sum(int(q['n']) for q in properties_here)==int(r['queries']),key(r))
    check(close(100*int(r['complete'])/int(r['futures']),r['joint_pct']),key(r))
    check(close(100*prod(int(q['correct'])/int(q['n']) for q in properties_here),
                r['independent_pct']),key(r))
    check(close(100*int(r['correct'])/int(r['queries']),r['individual_pct']),key(r))
for a in controls['study']:
    check(a[4:]==[int(index[tuple(a[:4])][k]) for k in ('correct','queries','complete','futures')],a)
for domain in ('robotic_arm','tethered_load'):
    r = next(r for r in records('diagnostics') if r['domain']==domain and r['model']=='jepa_z8_rec1')
    check(int(r['train_rank'])==8,domain)
load = index['tethered_load','jepa_z8_rec1','forecast','probe']
check(int(load['complete'])==2 and float(load['gap_lo'])<0<float(load['gap_hi']),'load interval')
for r in records('load_decoder'):
    field = 'individual_pct' if r['unit']=='individual' else 'joint_pct'
    x,y=[float(index['tethered_load',m,'forecast',r['decoder']][field])
         for m in ('jepa_z8_rec1','pca_z8_rec0')]
    check(close(x-y,r['net_pp']),r)
profile = json.loads((Path(__file__).parent/'data/cpu_profile.json').read_text())
for domain,n in [('arm',6936),('load',6940)]:
    item=profile[domain]
    check(len(item['samples'])==5,domain)
    for k,v in item['median'].items():
        check(close(v,median(r[k] for r in item['samples'])),k)
    check(item['median']['parameters']==n and item['median']['weight_bytes']==8*n,domain)
print("CPU profiles, 11 matched variants, 126 state conditions and paired contrasts verified.")

# Reconstruct the property comparison from the original aggregate rows.
plot = json.loads(html.split('id="propertyData">')[1].split('</script>')[0])
queries = ('load/position', 'load/swing_angle', 'load/angular_velocity', 'load/boundary_crossed')
for i, decoder in enumerate(('probe', 'native', 'raw')):
    for j, model in enumerate(('pca_z8_rec0', 'jepa_z8_rec1')):
        group = {r['query']:r for r in properties
                 if key(r)==('tethered_load', model, 'forecast', decoder)}
        check(all(int(group[q]['n'])==200 for q in queries), (model, decoder))
        check(plot[i][j]==[int(group[q]['correct']) for q in queries], (model, decoder))
pca, jepa = plot[0]
delta = [b-a for a, b in zip(pca, jepa)]
other = sum(delta)-delta[2]
check(sum(delta)==122 and delta[2]==-24, 'load property comparison')
threshold = other / (other-3*delta[2])
check(.669 < threshold < .670, 'weighting crossover')
print(f"Property totals verified. Equal-weight difference {100*sum(delta)/800:.2f} pp. "
      f"Angular velocity crossover {threshold:.2%}.")

# Controlled replay. System accuracy uses all cases, independently of fallback reach.
selection = {}
for line in records("selection_replay"):
    key_replay = (line["dataset"], line["budget"], line["uncommon_share_pct"], line["validation"])
    scores = tuple(float(line[k]) for k in ("frequency_pct", "direct_llm_pct", "predicted_questions_pct"))
    check(key_replay not in selection and all(0 <= v <= 100 for v in scores), key_replay)
    selection[key_replay] = scores


def system(dataset="pooled", budget="all", share="observed", validation="strict"):
    return selection[dataset, budget, str(share), validation]


sizes = {"Plancraft": 496, "ScienceWorld": 194, "CLEVRER": 200, "SimPhysQA": 100}
check(len(selection) == 12 and sum(sizes.values()) * 6 * 3 * 2 == 35640, "replay cases")
for dataset in [*sizes, "pooled"]:
    row = "<th scope=\"row\">" + ("Pooled" if dataset == "pooled" else dataset) + "</th>"
    check(row + "".join(f"<td>{x:.2f}%</td>" for x in system(dataset)) in html, dataset)
for j in range(3):
    pooled = sum(n * system(d)[j] for d, n in sizes.items()) / sum(sizes.values())
    check(close(pooled, system()[j]), "replay pooling")
    for share in (0, 25, 50, 75, 100):
        values = system(share=share)
        expected = ((100-share) * system(share=0)[j] + share * system(share=100)[j]) / 100
        check(close(expected, values[j]), (share, j))
        row = f'<th scope="row">{share}%</th>'
        check(row + "".join(f"<td>{x:.2f}%</td>" for x in values) in html, share)
change = [a-b for a, b in zip(system(share=100), system(share=0))]
check([round(v-change[0], 2) for v in change[1:]] == [1.96, 1.68], "Figure 3")
check([round(x, 2) for x in system(budget="1", share=100)] == [30.18, 30.77, 31.02], "one slot")
for rule, gap in [("strict", .43), ("allow_surrounding_prose", -.05)]:
    _, direct, predicted = system(validation=rule)
    check(round(predicted-direct, 2) == gap, rule)
print("Controlled tool-selection replay verified.")

# Reconstruct manuscript Tables 2 and 18 from archived counts and refit timings.
def consistent(measured, reported):
    return isclose(measured, float(reported), rel_tol=1e-7, abs_tol=1e-7)


workloads = records("cpu_workloads")
profiles = records("cpu_matched")
check(len(profiles) == len({p["predictor"] for p in profiles}) == 11, "matched fits")
check(len(workloads) == 55, "workload count")
for p in profiles:
    name = p["predictor"]
    group = [w for w in workloads if w["predictor"] == name]
    check(len({w["dataset"] for w in group}) == 5, name)
    check(all(int(w["direct_calls"]) + int(w["frequency_calls"]) == int(w["calls"])
              for w in group), name)
    n_calls = sum(int(w["calls"]) for w in group)
    n_correct = sum(int(w["correct"]) for w in group)
    check(n_calls == int(p["calls"]) == 100296 and n_correct == int(p["correct"]), name)
    check(consistent(100 * n_correct / n_calls, p["accuracy_pct"]), name)
    check(consistent(sum(float(w["fit_cpu_s"]) for w in group), p["fit_cpu_s"]), name)
    check(consistent(max(float(w["peak_fit_MiB"]) for w in group), p["peak_fit_MiB"]), name)
    for column, count, key in [("calls", n_calls, "forecast_cpu_us"),
                               ("direct_calls", 38292, "direct_cpu_us_per_request"),
                               ("frequency_calls", 62004, "frequency_cpu_us_per_request")]:
        check(sum(int(w[column]) for w in group) == count, (name, column))
        total = sum(float(w["forecast_cpu_us"]) * int(w[column]) for w in group)
        check(consistent(total / (n_calls if column == "calls" else 83160), p[key]), (name, key))
    cells = f'<td>{float(p["forecast_cpu_us"]):.2f}</td><td>{float(p["accuracy_pct"]):.2f}%</td>'
    check(cells in html, name)

outcomes = records("reliability")
check(len(outcomes) == len({(r["gate"], r["policy"]) for r in outcomes}) == 4, "conditions")
for r in outcomes:
    n, ok, returned = (int(r[k]) for k in ("n", "correct", "returned"))
    check(n == 83160 and returned + int(r["unanswered"]) + int(r["invalid"]) == n, r)
    check(ok + int(r["wrong"]) == returned, r)
    metrics = (100 * returned/n, 100 * ok/returned, 100 * ok/n, 200 * ok/(n+returned))
    for k, x in zip(("coverage_pct", "precision_pct", "recall_pct", "micro_F1_pct"), metrics):
        check(consistent(x, r[k]), (r["policy"], r["gate"], k))
    check("".join(f"<td>{x:.2f}%</td>" for x in metrics) in html, r)
print("Matched CPU profiles, per-request estimates and answer reliability verified.")


# Interactive companion. Match every displayed row to its aggregate export.
metrics = json.loads(html.split('id="metrics">')[1].split('</script>')[0])
def same_cell(a, b):
    return str(a) == b if isinstance(a, str) else consistent(a, b)

for name, entries in metrics.items():
    archived = records(name)
    check(len(entries) == len(archived), name)
    for actual, expected in zip(entries, archived):
        check(len(actual) == len(expected) and
              all(same_cell(x, y) for x, y in zip(actual, expected.values())), (name, expected))
check(len(set(tuple(row[:4]) for row in controls["study"])) == 126, "reuse conditions")
check(len(metrics["properties"]) == len(properties), "property coverage")

# Every configuration is scored over the same incoming requests, even if
# acquisition failed. Timing and accuracy come from different experiments.
trial_rows = records("timing_trials")
check(len(trial_rows) == 165, "55 workloads with three trials each")
bounds = [0., 0.]
for w in workloads:
    trials = [r for r in trial_rows if (r["predictor"], r["dataset"]) ==
              (w["predictor"], w["dataset"])]
    check(len(trials) == 3 and {int(t["rep"]) for t in trials} == {1,2,3}, w)
    times = [float(t["forecast_cpu_us"]) for t in trials]
    check(consistent(median(times), w["forecast_cpu_us"]), w)
    if w["predictor"] == "boost_jepa":
        for i, aggregate in enumerate((min, max)):
            bounds[i] += aggregate(times) * int(w["direct_calls"]) / 83160
check([round(v, 2) for v in bounds] == [87.98,112.57], bounds)

cost = {(p['predictor'], side):float(p[side+'_cpu_us_per_request'])
        for p in profiles for side in ('direct','frequency')}
choices = {(r['predictor'], r['policy']):r for r in records('policy_outcomes')}
check(len(choices) == 22 and choices.keys() == cost.keys(), "policy grid")
for (model, side), r in choices.items():
    p = policies["original_features",model,side]
    n, ok, wrong, abstain, invalid, returned = (int(r[k]) for k in
        ("n","correct","wrong","unanswered","invalid","returned"))
    check(n == 83160 and ok == int(p['system_correct']), r)
    check(n == returned + abstain + invalid and returned == ok + wrong, r)
    check(int(r['fallback_correct']) == int(p['correct_calls']), r)
    for field, ratio in zip(('coverage_pct','precision_pct','recall_pct','micro_F1_pct'),
                            (returned/n, ok/returned, ok/n, 2*ok/(n+returned))):
        check(consistent(100*ratio,r[field]), (r,field))
check([sum(c <= b for c in cost.values()) for b in (50,100,150,200)] == [2,3,4,5], cost)
for model,expected in (("boost_jepa",(9382,16540)),("single_jepa",(7834,18088))):
    delta = tuple(int(choices[model,"frequency"][k])-int(choices["boost_jepa","direct"][k])
                  for k in ("correct","wrong"))
    check(delta == expected, delta)
slots = records("slot_cost")
split = records("slot_outcomes")
check([int(s["slots"]) for s in slots] == [0,1,2,3,4,6,10] and len(split)==14, "slot grid")
for s in slots:
    pair = [x for x in split if x["budget"] == s["slots"]]
    check({x["policy"] for x in pair} == {"direct","frequency"},s)
    check(sum(int(x['calls']) for x in pair) == int(s['combined_calls']),s)
    check(round(100*sum(int(x['correct']) for x in pair)/23760,2) ==
          float(s['combined_jepa_system_pct']), s)
for side in ("frequency","direct"):
    for field in ("n","correct","wrong","invalid","unanswered","returned","calls","fallback_correct"):
        check(sum(int(x[field]) for x in split if x["policy"]==side) ==
              int(choices["boost_jepa",side][field]),(side,field))
check([int(s["slots"]) for s in slots if float(s["direct_four_stage_jepa_cpu_us"]) <=100]
      == [1,2,3,4], "slot sensitivity")
check(abs(sum(float(s["direct_four_stage_jepa_cpu_us"]) for s in slots)/7
          - cost["boost_jepa","direct"]) < .005, "pooled time")
for r in records("coverage_model"):
    coverage = 100*(1-(int(r["abstentions"])+int(r["format_errors"]))/int(r["requests"]))
    check(round(coverage,2)==float(r["coverage_pct"]),r)
for r in records("replay_domains"):
    check(all(close(r[k],v) for k,v in zip("FDA",system(r["dataset"]))),r)
for j,k in enumerate("FDA"):
    check(close(sum(float(s[k]) for s in records("replay_slots"))/6,system()[j]), k)
for j,expected in [(2,88.6),(1,84.3)]:
    gap = system()[0]-system()[j]
    physics = (system("SimPhysQA")[0]-system("SimPhysQA")[j])*100/990
    check(round(100*physics/gap,1) == expected, "SimPhysQA share")
pairs = records("paired_main")
check(len(pairs)==7, "Table 24")
for p in pairs:
    if p["study"] == "replay":
        values = dict(zip(["Frequency","Direct LLM","Predicted questions"],system()))
    else:
        values = {r[0].removeprefix("Single "):r[1+data["domains"].index(p["scope"])]
                  for r in rows if r[0].startswith("Single ")}
    estimate = float(p["estimate_pp"])
    check(abs(values[p["first"]]-values[p["second"]]-estimate) <= .011,p)
    check(float(p["low_pp"]) <= estimate <= float(p["high_pp"]),p)
print("Verified the interactive data, 165 CPU timings, 22 combinations, slot counts and paired estimates.")

# Tables 12–14 use the original features and the slot-limited evaluation.
boosting = {row["dataset"]: row for row in records("boosting")}
mixed = {row["dataset"]: row for row in records("mixed_stages")}
check(set(boosting) == set(mixed) == set(data["domains"]), "boosting domains")
for ds, row in boosting.items():
    def primary(model):
        return domain_rows["original_features", model, ds]

    for key in ("extra_trees", "ridge", "neural_mlp", "pca_mlp", "jepa"):
        before, after = primary("single_" + key), primary("boost_" + key)
        delta = float(after["accuracy_pct"]) - float(before["accuracy_pct"])
        field = "mlp" if key == "neural_mlp" else key
        check(round(delta, 2) == float(row[field + "_pp"]), (ds, key))
    base, full = primary("single_jepa"), primary("boost_jepa")
    gain = int(row["jepa_fixed"]) - int(row["jepa_lost"])
    check(gain == int(full["correct_calls"]) - int(base["correct_calls"]), ds)
    check(round(100 * gain / int(full["cases"]), 2) == float(row["jepa_system_pp"]), ds)
    check(float(row["jepa_ci_low_pp"]) <= float(row["jepa_pp"]) <= float(row["jepa_ci_high_pp"]), ds)
    m = mixed[ds]
    seq = m["stage_sequence"].split(" | ")
    check(len(seq) == (2 if ds == "SimPhysQA" else 1), ds)
    for branch in seq:
        stages = branch.split(": ")[-1].split()
        check(len(stages) == 4 and set(stages) <= set("RTMJ"), branch)
    a, b = float(primary("boost_mixed")["accuracy_pct"]), float(full["accuracy_pct"])
    check(round(a, 2) == float(m["mixed_pct"]) and round(b, 2) == float(m["jepa_four_stage_pct"]), ds)
    check(round(a - b, 2) == float(m["mixed_minus_jepa_pp"]), ds)
    check(float(m["ci_low_pp"]) <= a - b <= float(m["ci_high_pp"]), ds)

prompts = records("acquisition_prompts")
models = {r["policy"]: r for r in records("coverage_model")}
grid = {(model, guidance) for model in models if model != "Frequency"
        for guidance in ("none", "answer_only", "acquisition_only", "both")}
check(len(prompts) == 24, "prompt grid")
for side in ("direct", "frequency"):
    block = [r for r in prompts if r["policy"] == side]
    check({(r["model"], r["guidance"]) for r in block} == grid, side)
    for r in block:
        check(sum(int(r[f]) for f in ("returned", "abstentions", "format_errors")) ==
              int(r["requests"]) == 6930, r)
        check(int(r["returned_k10"]) - int(r["returned_k6"]) == int(r["change_k10_minus_k6"]), r)
    for model in sorted({r["model"] for r in block}):
        group = [r for r in block if r["model"] == model]
        ref = models[model if side == "direct" else "Frequency"]
        for field in ("requests", "abstentions", "format_errors"):
            check(sum(int(r[field]) for r in group) == int(ref[field]), (model, field))
    for k in ("6", "10"):
        expected = next(x["returned"] for x in split if x["policy"] == side and x["budget"] == k)
        check(sum(int(r["returned_k" + k]) for r in block) == int(expected), (side, k))
print("Verified Tables 12–14 against domain, model and slot totals.")
