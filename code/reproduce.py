"""Rebuild every number in the paper from the disclosure-limited report records.

Standard library only. Run from the package root:

    python3 code/reproduce.py

Outputs are written to results/. The script is deterministic (fixed seed).
"""
import csv
import json
import random
from collections import Counter, defaultdict
from itertools import combinations, permutations, product
from math import comb
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]
LEVELS = ["sell_all", "partially_sell", "neutral", "buy", "strong_buy"]
RANK = {level: i for i, level in enumerate(LEVELS)}
GPT, CLAUDE, GEMINI = "GPT-6.1 Sol", "Claude Opus 5.5", "Gemini 4 Hydrogen"
SHORT = {GPT: "GPT", CLAUDE: "Claude", GEMINI: "Gemini"}
BOOTSTRAPS = 5000
SEED = 20261202
SOURCE_KEYS = ["query_ids", "exact_urls", "generic_urls", "canonical_urls", "filing_keys",
               "cited_hosts", "cited_domains", "consulted_domains", "resolved_domains"]


def write_csv(name, rows):
    with (ROOT / "results" / name).open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def intersection_union(left, right):
    return len(left & right), len(left | right)


def interval(values):
    """Percentile 95% interval with linear interpolation."""
    ordered = sorted(values)

    def pct(q):
        pos = q * (len(ordered) - 1)
        i = int(pos)
        return ordered[i] + (pos - i) * (ordered[min(i + 1, len(ordered) - 1)] - ordered[i])

    return [pct(.025), pct(.975)]


# ---------------------------------------------------------------------------
# Matched GPT / Claude pairs
# ---------------------------------------------------------------------------

def pair_record(a, b):
    row = dict(symbol=a["symbol"], asset_class=a["asset_class"], gpt_rating=a["rating"],
               claude_rating=b["rating"], same_rating=int(a["rating"] == b["rating"]),
               gpt_queries=a["query_count"], claude_queries=b["query_count"])
    for key in SOURCE_KEYS:
        sa, sb = set(a[key]), set(b[key])
        common, union = intersection_union(sa, sb)
        row.update({f"gpt_{key}": len(sa), f"claude_{key}": len(sb),
                    f"common_{key}": common, f"union_{key}": union})
    row["jaccard"] = row["common_cited_domains"] / row["union_cited_domains"]
    row["overlap_shorter"] = row["common_cited_domains"] / min(row["gpt_cited_domains"], row["claude_cited_domains"])
    return row


def label_expectation(group):
    """Expected number of exact matches if one model's labels are shuffled within the group."""
    counts_a = Counter(r["gpt_rating"] for r in group)
    counts_b = Counter(r["claude_rating"] for r in group)
    return sum(n * counts_b[k] for k, n in counts_a.items()) / len(group)


def kappa(group, weight=None):
    """Cohen's kappa on the pooled group. weight(i, j) in [0, 1] gives a weighted kappa."""
    n = len(group)
    weight = weight or (lambda i, j: float(i == j))
    counts_a = Counter(r["gpt_rating"] for r in group)
    counts_b = Counter(r["claude_rating"] for r in group)
    observed = sum(weight(RANK[r["gpt_rating"]], RANK[r["claude_rating"]]) for r in group) / n
    expected = sum(counts_a[a] * counts_b[b] * weight(RANK[a], RANK[b]) for a in LEVELS for b in LEVELS) / n ** 2
    return (observed - expected) / (1 - expected)


def sign_test(k, n):
    """Exact two-sided binomial test of k successes in n trials against p = 0.5."""
    tail = sum(comb(n, i) for i in range(0, min(k, n - k) + 1))
    return min(1.0, 2 * tail / 2 ** n)


def agreement_rate(group):
    return sum(r["same_rating"] for r in group) / len(group) if group else float("nan")


def shared_split(group):
    """Agreement rate among pairs with no shared cited domain minus pairs with at least one."""
    zero = [r for r in group if r["common_cited_domains"] == 0]
    some = [r for r in group if r["common_cited_domains"] > 0]
    return agreement_rate(zero) - agreement_rate(some) if zero and some else None


# ---------------------------------------------------------------------------
# Full research panel
# ---------------------------------------------------------------------------

def traceable(panel):
    return [r for r in panel if r["mode"] == "researcher" and r["cited_domains"]]


def breadth(panel):
    sets = [r["cited_domains"] for r in traceable(panel)]
    frequencies = Counter(d for s in sets for d in s)
    m = len(sets)

    def expected(k):
        return sum(1 - (comb(m - f, k) if m - f >= k else 0) / comb(m, k) for f in frequencies.values())

    return dict(symbol=panel[0]["symbol"], asset_class=panel[0]["asset_class"], m=m,
                **{f"k{k}": expected(k) for k in range(1, min(m, 9) + 1)},
                full=len(frequencies), sole=sum(f == 1 for f in frequencies.values()),
                last=sum(f == 1 for f in frequencies.values()) / m)


def chao2(panel):
    """Incidence-based lower bound on the number of domains the panel was drawing from."""
    sets = [r["cited_domains"] for r in traceable(panel)]
    m = len(sets)
    spectrum = Counter(Counter(d for s in sets for d in s).values())
    q1, q2 = spectrum[1], spectrum[2]
    unseen = q1 * q1 / (2 * q2) if q2 else q1 * (q1 - 1) / 2
    return sum(spectrum.values()), sum(spectrum.values()) + (m - 1) / m * unseen


def pair_type(a, b):
    name = "-".join(sorted([SHORT[a["model"]], SHORT[b["model"]]]))
    if name == "Claude-GPT":
        name += " same framework" if a.get("matched") and b.get("matched") else " different framework"
    return name


def panel_overlap(panels):
    """Mean cited-domain overlap between two reports on the same asset, by model pairing."""
    per_asset = defaultdict(lambda: defaultdict(list))
    for symbol, panel in panels.items():
        for a, b in combinations(traceable(panel), 2):
            sa, sb = set(a["cited_domains"]), set(b["cited_domains"])
            common, union = intersection_union(sa, sb)
            per_asset[pair_type(a, b)][symbol].append((common / union, common, common / min(len(sa), len(sb))))

    # Reference level: the same two model types on different assets of the same class.
    # The two Claude-GPT rows use only the reports that can form that kind of pair.
    pools = defaultdict(lambda: defaultdict(list))
    for panel in panels.values():
        for r in traceable(panel):
            entry = (r["symbol"], frozenset(r["cited_domains"]))
            pools[r["asset_class"]][SHORT[r["model"]]].append(entry)
            if r["model"] == GPT:
                pools[r["asset_class"]]["GPT matched" if r.get("matched") else "GPT other"].append(entry)

    def baseline(first, second, weights):
        total = 0.0
        for asset_class, weight in weights.items():
            acc, count = 0.0, 0
            for (sym_a, set_a), (sym_b, set_b) in product(pools[asset_class][first], pools[asset_class][second]):
                if sym_a == sym_b:
                    continue
                common = len(set_a & set_b)
                acc += common / (len(set_a) + len(set_b) - common)
                count += 1
            total += weight * acc / count
        return total

    class_of = {symbol: panel[0]["asset_class"] for symbol, panel in panels.items()}
    rows = []
    for name, assets in per_asset.items():
        first, second = name.split(" ")[0].split("-")
        if name.startswith("Claude-GPT"):
            second = "GPT matched" if name.endswith("same framework") else "GPT other"
        n_pairs = sum(len(v) for v in assets.values())
        by_class = Counter()
        for symbol, values in assets.items():
            by_class[class_of[symbol]] += len(values)
        weights = {c: k / n_pairs for c, k in by_class.items()}
        rows.append(dict(
            pair_type=name, assets=len(assets), pairs=n_pairs,
            mean_jaccard=mean(mean(x[0] for x in v) for v in assets.values()),
            mean_shared_domains=mean(mean(x[1] for x in v) for v in assets.values()),
            mean_share_of_shorter_list=mean(mean(x[2] for x in v) for v in assets.values()),
            share_pairs_no_shared_domain=mean(mean(x[1] == 0 for x in v) for v in assets.values()),
            different_asset_jaccard=baseline(first, second, weights)))
    rows.sort(key=lambda r: -r["mean_jaccard"])

    # Within-asset contrast: do two GPT reports overlap more than the matched GPT and Claude reports?
    contrast = []
    for symbol, panel in panels.items():
        if "GPT-GPT" in per_asset and symbol in per_asset["GPT-GPT"] and symbol in per_asset["Claude-GPT same framework"]:
            contrast.append((mean(x[0] for x in per_asset["GPT-GPT"][symbol]),
                             per_asset["Claude-GPT same framework"][symbol][0][0]))
    return rows, dict(assets=len(contrast), same_model_higher=sum(a > b for a, b in contrast),
                      same_model_mean=mean(a for a, _ in contrast), matched_cross_model_mean=mean(b for _, b in contrast))


def coverage_by_model(panels):
    """Share of one report's cited domains that another report on the same asset also cites.

    The denominator is the first report's own list, so a longer second list can only help.
    """
    per_asset = defaultdict(lambda: defaultdict(list))
    for symbol, panel in panels.items():
        for a, b in permutations(traceable(panel), 2):
            sa, sb = set(a["cited_domains"]), set(b["cited_domains"])
            key = (SHORT[a["model"]], SHORT[b["model"]])
            if set(key) == {"GPT", "Claude"}:
                key += ("same framework" if a.get("matched") and b.get("matched") else "different framework",)
            per_asset[key][symbol].append((len(sa & sb) / len(sa), len(sa & sb), len(sa), len(sb)))
    rows = []
    for key, assets in sorted(per_asset.items()):
        column = lambda i: mean(mean(x[i] for x in v) for v in assets.values())
        rows.append(dict(report_model=key[0], other_report_model=key[1], frameworks=key[2] if len(key) == 3 else "different framework",
                         assets=len(assets), share_of_report_domains_also_in_other=column(0),
                         mean_shared_domains=column(1), mean_report_domains=column(2), mean_other_domains=column(3)))
    return rows


def panel_by_model(panels):
    stats = defaultdict(lambda: defaultdict(list))
    for panel in panels.values():
        reports = traceable(panel)
        frequency = Counter(d for r in reports for d in r["cited_domains"])
        for r in panel:
            s = stats[r["model"]]
            s["reports"].append(1)
            s["researcher"].append(r["mode"] == "researcher")
        for r in reports:
            s = stats[r["model"]]
            s["queries"].append(r["query_count"])
            s["domains"].append(len(r["cited_domains"]))
            s["sole"].append(sum(frequency[d] == 1 for d in r["cited_domains"]))
    rows = []
    for model in (GEMINI, GPT, CLAUDE):
        s = stats[model]
        rows.append(dict(model=model, reports=len(s["reports"]), researcher_reports=sum(s["researcher"]),
                         traceable_reports=len(s["queries"]), median_queries=median(s["queries"]),
                         mean_queries=mean(s["queries"]), median_cited_domains=median(s["domains"]),
                         mean_cited_domains=mean(s["domains"]), mean_sole_domains=mean(s["sole"]),
                         sole_share_of_cited=sum(s["sole"]) / sum(s["domains"])))
    return rows


def frequency_spectrum(panels):
    spectrum, asset_shares = Counter(), defaultdict(float)
    majority, unanimous, any_unanimous = [], [], 0
    for panel in panels.values():
        m = len(traceable(panel))
        frequency = Counter(d for r in traceable(panel) for d in r["cited_domains"])
        spectrum.update(frequency.values())
        for k, count in Counter(frequency.values()).items():
            asset_shares[k] += count / len(frequency) / len(panels)
        majority.append(sum(f >= m / 2 for f in frequency.values()))
        unanimous.append(sum(f == m for f in frequency.values()))
        any_unanimous += any(f == m for f in frequency.values())
    total = sum(spectrum.values())
    rows = [dict(cited_by_researchers=k, asset_domain_entries=spectrum[k], share=spectrum[k] / total,
                 mean_share_per_asset=asset_shares[k]) for k in sorted(spectrum)]
    return rows, dict(mean_cited_by_half_or_more=mean(majority), mean_cited_by_all=mean(unanimous),
                      assets_with_a_domain_cited_by_all=any_unanimous)


# ---------------------------------------------------------------------------

def main():
    (ROOT / "results").mkdir(exist_ok=True)
    rows = [json.loads(line) for line in (ROOT / "data/reports.jsonl").read_text().splitlines()]
    panels, by_class = defaultdict(list), defaultdict(list)
    domains = {}
    for r in rows:
        assert len(set(r["cited_domains"])) == len(r["cited_domains"])
        panels[r["symbol"]].append(r)
    pairs = []
    for asset, panel in sorted(panels.items()):
        matches = {r["model"]: r for r in panel if r.get("matched")}
        if not matches:
            assert panel[0]["asset_class"] == "realestate"
            continue
        assert len([r for r in panel if r.get("matched")]) == 2
        a, b = matches[GPT], matches[CLAUDE]
        assert a["same_snapshot"] and b["same_snapshot"] and a["rating"] in LEVELS and b["rating"] in LEVELS
        assert all(r["cited_rows_with_url"] == r["cited_rows"] and r["canonical_urls"] for r in (a, b))
        pair = pair_record(a, b)
        pairs.append(pair)
        by_class[a["asset_class"]].append(pair)
        domains[asset] = (set(a["cited_domains"]), set(b["cited_domains"]))
    assert (len(rows), len(panels), len(pairs), sum(r["query_count"] for r in rows)) == (5236, 480, 458, 47426)
    write_csv("matched_market_pairs.csv", pairs)
    curves = [breadth(p) for _, p in sorted(panels.items())]
    assert min(p["m"] for p in curves) >= 9
    write_csv("asset_breadth.csv", curves)

    n = len(pairs)
    matching = [r for r in pairs if r["same_rating"]]
    different = [r for r in pairs if not r["same_rating"]]
    equities = by_class["equity"]
    chance = sum(label_expectation(group) for group in by_class.values()) / n
    random_domain = 0
    class_rows = []
    for name, group in sorted(by_class.items()):
        # Exact permutation expectation. Each entry of a stratum's cross-product
        # has the same marginal inclusion probability in a random reassignment.
        off = []
        for a, b in product(group, repeat=2):
            x, y = domains[a["symbol"]][0], domains[b["symbol"]][1]
            i, u = intersection_union(x, y)
            off.append(i / u)
        null = mean(off)
        random_domain += len(group) * null / n
        class_rows.append(dict(asset_class=name, n=len(group), same=sum(r["same_rating"] for r in group),
                               expected_agreement=label_expectation(group) / len(group),
                               mean_overlap=mean(r["jaccard"] for r in group), random_mean_overlap=null))
    write_csv("by_asset_class.csv", class_rows)

    def same_no_shared(field):
        return sum(r["common_" + field] == 0 for r in matching)

    def medj(group, field):
        return median(r["common_" + field] / r["union_" + field] for r in group)

    robustness = []
    for measure in ["exact_urls", "generic_urls", "canonical_urls", "filing_keys", "cited_hosts",
                    "cited_domains", "resolved_domains", "consulted_domains"]:
        robustness.append(dict(measure=measure, zero_all=sum(r["common_" + measure] == 0 for r in pairs),
                               zero_agree=same_no_shared(measure), median_all=medj(pairs, measure),
                               median_agree=medj(matching, measure), median_differ=medj(different, measure)))
    write_csv("source_definitions.csv", robustness)

    # Agreement rate by the number of cited domains the two reports share.
    shared_rows = []
    for label, test in [("0", lambda c: c == 0), ("1", lambda c: c == 1), ("2", lambda c: c == 2),
                        ("3 or more", lambda c: c >= 3)]:
        group = [r for r in pairs if test(r["common_cited_domains"])]
        equity = [r for r in equities if test(r["common_cited_domains"])]
        shared_rows.append(dict(shared_cited_domains=label, pairs=len(group), same_rating=sum(r["same_rating"] for r in group),
                                agreement_rate=agreement_rate(group), equity_pairs=len(equity),
                                equity_same_rating=sum(r["same_rating"] for r in equity),
                                equity_agreement_rate=agreement_rate(equity)))
    write_csv("agreement_by_shared_domains.csv", shared_rows)

    # Class-stratified paired-asset bootstrap. One draw feeds every interval.
    rng = random.Random(SEED)
    gaps, differences, kappas, mean_differences, split_differences = [], [], [], [], []
    for _ in range(BOOTSTRAPS):
        draws = [rng.choices(g, k=len(g)) for g in by_class.values()]
        sample = [r for g in draws for r in g]
        gaps.append((sum(r["same_rating"] for r in sample) - sum(label_expectation(g) for g in draws)) / n)
        yes = [r["jaccard"] for r in sample if r["same_rating"]]
        no = [r["jaccard"] for r in sample if not r["same_rating"]]
        differences.append(median(yes) - median(no))
        mean_differences.append(mean(yes) - mean(no))
        kappas.append(kappa(sample))
        split = shared_split(sample)
        if split is not None:
            split_differences.append(split)

    matrix = [[sum(r["gpt_rating"] == a and r["claude_rating"] == b for r in pairs) for b in LEVELS] for a in LEVELS]
    observed = len(matching) / n
    claude_higher = sum(RANK[r["claude_rating"]] > RANK[r["gpt_rating"]] for r in pairs)
    gpt_higher = sum(RANK[r["claude_rating"]] < RANK[r["gpt_rating"]] for r in pairs)
    both_directional = [r for r in pairs if r["gpt_rating"] != "neutral" and r["claude_rating"] != "neutral"]
    opposite = sum((RANK[r["gpt_rating"]] - 2) * (RANK[r["claude_rating"]] - 2) < 0 for r in pairs)
    one_neutral = sum((r["gpt_rating"] == "neutral") != (r["claude_rating"] == "neutral") for r in pairs)
    zero_shared = [r for r in pairs if r["common_cited_domains"] == 0]
    some_shared = [r for r in pairs if r["common_cited_domains"] > 0]
    recovered = [r for r in pairs if r["common_generic_urls"] == 0 and r["common_canonical_urls"] > 0]

    # Model-pair overlap uses the 458 market assets, where every panel has the same design:
    # the shared framework on GPT and Claude, and other frameworks elsewhere.
    market = {symbol: panel for symbol, panel in panels.items() if panel[0]["asset_class"] != "realestate"}
    overlap_rows, contrast = panel_overlap(market)
    write_csv("panel_overlap_by_model_pair.csv", overlap_rows)
    coverage_rows = coverage_by_model(market)
    write_csv("source_coverage_by_model.csv", coverage_rows)
    model_rows = panel_by_model(panels)
    write_csv("panel_by_model.csv", model_rows)
    spectrum_rows, core = frequency_spectrum(panels)
    write_csv("domain_frequency_spectrum.csv", spectrum_rows)
    richness = [chao2(p) for p in panels.values()]

    def matched_queries(model):
        counts = [r["query_count"] for r in rows if r.get("matched") and r["model"] == model]
        return dict(total=sum(counts), median=median(counts), mean=mean(counts), min=min(counts), max=max(counts))

    report = {
        "release": "prediction_sb8_prod_20261119",
        "counts": {
            "reports": len(rows), "assets": len(panels),
            "researcher": sum(r["mode"] == "researcher" for r in rows),
            "thinker": sum(r["mode"] == "thinker" for r in rows),
            "traceable": sum(bool(r["cited_domains"]) for r in rows),
            "queries": sum(r["query_count"] for r in rows),
            "pair_assets": n, "pair_queries": sum(r["gpt_queries"] + r["claude_queries"] for r in pairs),
            "pair_assets_by_class": dict(sorted(Counter(r["asset_class"] for r in pairs).items())),
            "researchers_per_asset": dict(sorted(Counter(
                sum(r["mode"] == "researcher" for r in p) for p in panels.values()).items()))},
        "ratings": {
            "order": LEVELS, "matrix": matrix, "same": len(matching), "observed": observed, "expected": chance,
            "excess": observed - chance, "excess_bootstrap_interval": interval(gaps),
            "any_nonneutral": sum(r["gpt_rating"] != "neutral" or r["claude_rating"] != "neutral" for r in pairs),
            "nonneutral_matches": sum(r["gpt_rating"] != "neutral" for r in matching),
            "marginals": {"gpt": [sum(row) for row in matrix], "claude": [sum(col) for col in zip(*matrix)]},
            "kappa": kappa(pairs), "kappa_bootstrap_interval": interval(kappas),
            "kappa_within_class": (observed - chance) / (1 - chance),
            "kappa_linear_weighted": kappa(pairs, lambda i, j: 1 - abs(i - j) / 4),
            "constant_neutral_match": {"gpt": sum(matrix[2]) / n,
                                       "claude": sum(row[2] for row in matrix) / n},
            "equity": {"n": len(equities), "observed": agreement_rate(equities),
                       "expected": label_expectation(equities) / len(equities)},
            "disagreements": {
                "total": len(different), "claude_more_bullish": claude_higher, "gpt_more_bullish": gpt_higher,
                "claude_more_bullish_share": claude_higher / len(different),
                "sign_test_p": sign_test(claude_higher, len(different)),
                "one_neutral_one_directional": one_neutral, "opposite_directions": opposite,
                "adjacent_labels": sum(abs(RANK[r["gpt_rating"]] - RANK[r["claude_rating"]]) == 1 for r in different)},
            "both_directional": {"pairs": len(both_directional),
                                 "same_rating": sum(r["same_rating"] for r in both_directional)}},
        "overlap": {
            "same_median": medj(matching, "cited_domains"), "different_median": medj(different, "cited_domains"),
            "difference_bootstrap_interval": interval(differences), "same_mean": mean(r["jaccard"] for r in matching),
            "different_mean": mean(r["jaccard"] for r in different), "mean": mean(r["jaccard"] for r in pairs),
            "mean_difference_bootstrap_interval": interval(mean_differences),
            "median": median(r["jaccard"] for r in pairs),
            "within_class_permuted_mean": random_domain,
            "median_smaller_list_coverage": median(r["overlap_shorter"] for r in pairs),
            "median_gpt_domains": median(r["gpt_cited_domains"] for r in pairs),
            "median_claude_domains": median(r["claude_cited_domains"] for r in pairs),
            "median_union_domains": median(r["union_cited_domains"] for r in pairs),
            "shared_domain_count_distribution": dict(sorted(Counter(r["common_cited_domains"] for r in pairs).items())),
            "agreement_no_shared_domain": {"pairs": len(zero_shared), "same": sum(r["same_rating"] for r in zero_shared),
                                           "rate": agreement_rate(zero_shared)},
            "agreement_some_shared_domain": {"pairs": len(some_shared), "same": sum(r["same_rating"] for r in some_shared),
                                             "rate": agreement_rate(some_shared)},
            "agreement_split_bootstrap_interval": interval(split_differences),
            "equity_agreement_no_shared_domain": agreement_rate([r for r in equities if r["common_cited_domains"] == 0]),
            "equity_agreement_some_shared_domain": agreement_rate([r for r in equities if r["common_cited_domains"] > 0]),
            "pairs_with_shared_query": sum(r["common_query_ids"] > 0 for r in pairs),
            "matched_queries": {GPT: matched_queries(GPT), CLAUDE: matched_queries(CLAUDE)},
            "pairs_recovered_by_sec_identifier_rule": {
                "pairs": len(recovered), "by_class": dict(sorted(Counter(r["asset_class"] for r in recovered).items()))},
            "cited_source_rows": {m: sum(r["cited_rows"] for r in rows if r.get("matched") and r["model"] == m)
                                  for m in [GPT, CLAUDE]},
            "consulted_source_rows": {m: sum(r["consulted_rows"] for r in rows if r.get("matched") and r["model"] == m)
                                      for m in [GPT, CLAUDE]}},
        "panel": {
            "by_model": {r["model"]: {k: v for k, v in r.items() if k != "model"} for r in model_rows},
            "overlap_by_model_pair": {r["pair_type"]: {k: v for k, v in r.items() if k != "pair_type"}
                                      for r in overlap_rows},
            "same_model_vs_matched_pair": contrast,
            "coverage_of_report_domains": {
                " | ".join([r["report_model"], r["other_report_model"], r["frameworks"]]):
                    r["share_of_report_domains_also_in_other"] for r in coverage_rows},
            "domain_frequency": {**core, "mean_share_per_asset_by_citing_researchers": {
                str(r["cited_by_researchers"]): r["mean_share_per_asset"] for r in spectrum_rows}}},
        "breadth": {
            "mean_curve": [mean(r[f"k{k}"] for r in curves) for k in range(1, 10)],
            "mean_full": mean(r["full"] for r in curves), "mean_last": mean(r["last"] for r in curves),
            "mean_singleton_fraction": mean(r["sole"] / r["full"] for r in curves),
            "panels_by_usable_size": dict(sorted(Counter(r["m"] for r in curves).items())),
            "chao2_mean_estimate": mean(est for _, est in richness),
            "chao2_median_share_observed": median(obs / est for obs, est in richness)},
        "bootstrap": {"replicates": BOOTSTRAPS, "seed": SEED}}
    (ROOT / "results/summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"Rebuilt {len(pairs)} paired comparisons and {len(curves)} panel breadth curves.")


if __name__ == "__main__":
    main()
