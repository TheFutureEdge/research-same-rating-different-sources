# Same Rating, Different Sources?

**Agreement, Citation Overlap, and Evidence Independence in LLM Investment Research Agents**

Russlan Ramdowar, Future Edge Group FZE / iPulse AI. Working paper v1.1, 3 December 2026.

[Read the paper](Same_Rating_Different_Sources.pdf) (20 pages, 6 figures, 6 tables).

When two AI research agents reach the same investment rating, is that two pieces of evidence or one? The paper audits one complete production release of iPulse AI: 5,236 five-year investment reports on 480 assets, produced on GPT-6.1 Sol, Claude Opus 5.5 and Gemini 4 Hydrogen, 4,778 of them by web-searching agents, with 47,426 recorded search queries. On 458 assets, GPT and Claude ran the same investment framework from the same input data.

## Findings in one screen

| Question | Answer |
| --- | --- |
| How often did GPT and Claude give the identical rating? | 70.5% of 458 assets (Cohen's kappa 0.42), against 50.2% expected from rating habits |
| What were they agreeing on? | 238 of 323 agreements were Neutral with Neutral |
| When either model took a direction, did the other match? | 38.6% of the time; Claude was the more bullish in 83% of disagreements |
| Did they search for the same things? | No search query in common on any asset |
| Did they cite the same places? | Median pair shared 9.1% of its cited domains, typically a single domain |
| Did agreeing pairs share more sources? | No. Pairs with no shared domain agreed most often (81%) |
| What decides which sources a report cites? | The model. Two GPT reports under different frameworks shared 51% of cited domains on average; GPT and Claude under the same framework shared 11% |
| How many pairs share no source at all? | Between 12% and 72%, depending on how a source is identified |
| What do citation lists miss? | Silver: no shared domain, one originating survey, two vintages. NVIDIA: one SEC filing, two ratings |
| Does a tenth researcher still add sources? | Yes: 4.6 new cited domains; 61% of cited domains appear in one report only |

## Contents

- [Paper (PDF)](Same_Rating_Different_Sources.pdf), [LaTeX source](source/Same_Rating_Different_Sources.tex) and [six vector figures](figures/).
- [arXiv upload bundle and metadata](arxiv/): `arxiv_source.zip`, `ARXIV_SUBMISSION.md` and the script that rebuilds the bundle from `source/`.
- [Report-level data](data/reports.jsonl), [field definitions](data/DATA_DICTIONARY.md) and [the two traced cases](data/case_evidence.json).
- Results: [matched pairs](results/matched_market_pairs.csv), [agreement by shared domains](results/agreement_by_shared_domains.csv), [source-identity sensitivity](results/source_definitions.csv), [overlap by model pairing](results/panel_overlap_by_model_pair.csv), [source coverage by model](results/source_coverage_by_model.csv), [release by model](results/panel_by_model.csv), [asset classes](results/by_asset_class.csv), [citation breadth by asset](results/asset_breadth.csv), [domain frequency](results/domain_frequency_spectrum.csv) and [all summary statistics](results/summary.json).
- Code: [analysis](code/reproduce.py), [figures](code/figures.py), and [optional data preparation for an authorized release holder](code/prepare_data.cjs).
- [Integrity hashes](SHA256SUMS.txt), [citation metadata](CITATION.cff), licenses ([paper and data](LICENSE-DATA-AND-PAPER), [code](LICENSE-CODE)).

## Reproduce the numbers

Run from this folder with Python 3.9 or later. The analysis uses only the standard library and needs no account, network access or model call. It takes about ten seconds.

~~~sh
python3 code/reproduce.py
~~~

The script rebuilds every file in `results/` from `data/reports.jsonl`: the re-pairing baselines, Cohen's kappa, the 5,000-draw bootstrap (seed 20261202), the source-identity ladder, the overlap by model pairing, and the citation-breadth curves. The results, tables and intervals in the paper come from those files.

The figures were rendered with Matplotlib 3.10.8 and NumPy 2.4.1. With those libraries available:

~~~sh
python3 code/figures.py
~~~

The manuscript compiles with a standard LaTeX distribution or with Tectonic:

~~~sh
cd source
tectonic --outdir .. Same_Rating_Different_Sources.tex
~~~

To check the delivered files against their hashes:

~~~sh
shasum -a 256 -c SHA256SUMS.txt
~~~

## Reading the data

One row per report. Every row carries its cited domains; the 916 matched reports also carry ratings, queries and the finer source schemes. Sources and queries are released as integer codes: the same code means the same source everywhere within its own scheme (domain, hostname, exact URL, cleaned URL, SEC-cleaned URL, filing), which is all that is needed to recompute every overlap. Full report text and licensed market data are not redistributed. The two traced reports can be read in full on the iPulse AI forecast-history pages linked in `data/case_evidence.json`.

The 458 market assets supply the matched GPT and Claude pair and all rating results. The 22 residential property benchmarks have their own framework; they enter only the citation-breadth analysis. Ratings are the ones the models assigned when they wrote the reports. The live site later re-derives ratings as prices move.

## Versions

- v1.1, 3 December 2026: restructured and extended manuscript. Adds chance-corrected agreement, the direction of disagreement, agreement by shared sources, the model-versus-framework comparison, the domain frequency spectrum and a richness estimate. All figures redrawn. Limitations are collected in one section.
- v1.0, 2 December 2026: first draft, preserved in the author archive. Every number in v1.0 is reproduced unchanged by the v1.1 code.

## License and disclosure

Paper, figures and data: CC BY 4.0. Code: MIT. Russlan Ramdowar is the founder of Future Edge Group FZE, which develops and operates iPulse AI, and has a commercial interest in the platform. AI tools assisted with analysis, code, verification and manuscript preparation; responsibility for the work rests with the author. Nothing here is investment advice.
