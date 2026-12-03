# arXiv submission metadata

Status: ready to upload, not yet submitted. Prepared 3 December 2026. The source bundle compiles to a 20-page PDF (6 figures, 6 tables) that matches `../Same_Rating_Different_Sources.pdf`.

## Title

Same Rating, Different Sources? Agreement, Citation Overlap, and Evidence Independence in LLM Investment Research Agents

## Author

Russlan Ramdowar

Affiliation: Future Edge Group FZE, United Arab Emirates; iPulse AI

Contact: russlan@ipulseai.com

ORCID: https://orcid.org/0009-0004-9311-6957

## Abstract (1,813 characters; the arXiv limit is 1,920)

When two AI research agents reach the same investment rating, is that two pieces of evidence or one? We audit a production release of 5,236 five-year investment reports on 480 assets, produced on GPT-6.1 Sol, Claude Opus 5.5 and Gemini 4 Hydrogen, 4,778 of them by web-searching agents. On 458 assets, GPT and Claude worked from the same investment framework and the same input data. They gave the identical rating on 70.5% of assets (Cohen's kappa = 0.42), against 50.2% expected from their rating habits alone. Nearly three quarters of those agreements were shared Neutral calls. When either model took a direction, the other matched it 38.6% of the time, and in 83% of disagreements Claude was the more bullish. The two models never issued the same search query, and the median pair shared 9.1% of its cited domains. Pairs that agreed shared no more sources than pairs that disagreed. What two reports cited in common depended on which model was searching: two GPT reports written under different frameworks shared 51% of their cited domains on average, while GPT and Claude under the same framework shared 11%. Citation lists also misstate independence in both directions. Two Neutral silver reports with twenty cited domains and none in common traced back to one industry survey, and used different vintages of its deficit estimate. Two NVIDIA reports cited the same SEC filing and reached different ratings. Whether a pair shares any source at all ranges from 28% to 88% of pairs, depending on how a source is identified. Across the researchers on each asset, 61% of cited domains appeared in a single report, and the last researcher still added 4.6 new ones. Vote counts and citation counts both miss what matters for independence: where a claim originated, and when. We release report-level data and code.

## Keywords

LLM agents; web search; deep research; citation provenance; source overlap; inter-model agreement; multi-agent systems; evidence independence; financial forecasting

## Classification and comments

Primary category: cs.MA (Multiagent Systems), as for the earlier iPulse AI papers. Optional cross-lists for the author to decide: cs.IR (the paper is about retrieval and citations) and cs.AI. The earlier papers requested no cross-list.

Comments field: 20 pages, 6 figures, 6 tables. Data and code: https://github.com/TheFutureEdge/research-same-rating-different-sources

License: CC BY 4.0 for the paper, as for the earlier papers. Code license in the repository: MIT.

## Files and compilation

Upload `arxiv_source.zip`. Main file: `main.tex`. The archive contains `main.tex` and `figures/` with six vector PDFs, all referenced. The bibliography is inline (`thebibliography`), so no BibTeX run is needed. The source is plain ASCII, uses only standard packages, and needs no shell escape. It was compiled here with Tectonic 0.17 (a XeTeX engine). On arXiv choose XeLaTeX, as for the earlier papers; the source has nothing engine-specific and should also compile with pdfLaTeX. Check arXiv's generated PDF before the final submission step.
