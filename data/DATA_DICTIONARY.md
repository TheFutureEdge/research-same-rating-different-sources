# Evidence and data dictionary

## Frozen cohort

The analysis uses production release `prediction_sb8_prod_20261119`, generated starting 15 November and released 19 November 2026. The release manifest SHA-256 is `7eae28d0504a856009d7c573715e2f2465d16fb0748a921fdbcd9374fac6662f`. The extraction matched all 5,236 unique accepted task identifiers to the frozen manifest across all 480 assets. Catalog entries and serving documents carried the same release, manifest and stored document digest. The two matched tasks for each market asset referenced the same nonempty input snapshot and persona ID.

## Report records

The JSON Lines file contains one row per accepted report. Integers standing for sources or queries have meaning only within the corresponding identity scheme. Each list contains distinct keys. Within a scheme, the same key maps to the same integer for all assets and models. Cited and consulted registrable domains share one dictionary. Exact URLs, generically cleaned URLs, SEC-cleaned URLs and filing-grouped URLs have separate dictionaries.

| Field | Meaning |
| --- | --- |
| symbol, asset_class | Asset symbol at release and its production class. The fund label represents the five fund records. |
| model, mode | Provider model configuration and researcher or thinker assignment. |
| query_count | Count of nonempty recorded query strings, trimmed and deduplicated within the original report. |
| cited_domains | Registrable domains on asset-specific advisor web entries marked cited. Available on all reports. Empty denotes no observed set. |
| matched, same_snapshot | Present for the 916 market reports in the cross-provider comparison. The author extraction verified matching input snapshot IDs. |
| rating | Frozen original label from investment_rating_by_model. The ordered levels are sell_all, partially_sell, neutral, buy and strong_buy. |
| query_ids | Within the matched reports, distinct query text after lowercasing, trimming and collapsing whitespace. This is a lexical comparison. |
| cited_hosts | Cited hostnames after lowercasing and removing a leading www. and a trailing dot. |
| consulted_domains | All recorded asset-specific advisor web domains regardless of the cited flag. |
| resolved_domains | Cited domains with a resolvable registrable domain. In the main cited_domains measure, unresolved suffixes retain the normalized host. |
| exact_urls | Distinct cited URL strings as retained. |
| generic_urls | URLs parsed with JavaScript's WHATWG URL parser. Fragments and tracking parameters utm_*, gclid, fbclid, msclkid, mc_cid and mc_eid are removed. Other query parameters are retained. |
| canonical_urls | Generic normalization plus removal of leading zeros in SEC EDGAR issuer-ID path segments. This comparison preserves filing accession and document name. Matching means equal cleaned addresses. |
| filing_keys | Cleaned URLs, except that SEC archive documents with an 18-digit accession are grouped by that accession. This is a mixed document/filing sensitivity. |
| consulted_rows, cited_rows, cited_rows_with_url | Original source-entry counts before deduplication. All 10,720 marked cited entries from the paired reports had a URL. |

An asset-specific web entry is one with source_origin equal to RESEARCHER_ADVISOR_WEB and source_scope equal to ASSET_SPECIFIC. Only a literal true cited flag enters the main measure. The production source priority for query arrays was web_searches_performed, web_search_queries, then search_queries. Provider-level source capture and use of the cited flag differ. The batch has 458 thinker reports and 30 researcher reports with no observed citation/query list.

## Result files

The matched-pair CSV gives both original ratings, query counts and set cardinalities. For each scheme, gpt and claude count the two sets, common is the intersection size, and union is the union size. Jaccard divides the intersection by the union. The overlap_shorter field divides by the smaller set instead. Each market asset appears once.

The breadth CSV has one row per asset. The m field counts researchers with traceable citations. Fields k1 to k9 are expected distinct cited domains when drawing that many reports without replacement. The full field counts all domains across the observable panel. The sole field counts those cited by exactly one advisor. The last field equals sole divided by m. A random ordering describes a counterfactual ordering of existing reports and requires no further searches.

The by-class CSV contains the observed agreement count, the within-class re-pairing agreement rate, and mean matched and re-paired Jaccard overlaps. The source-definitions CSV gives zero intersections and median overlaps across all pairs and across matching or differing ratings.

Version 1.1 adds five result files. None of them changes a v1.0 file.

| File | Contents |
| --- | --- |
| agreement_by_shared_domains.csv | Matched pairs grouped by the number of cited domains the two reports share (0, 1, 2, 3 or more): pair count, identical ratings and agreement rate, for all pairs and for equities. |
| panel_overlap_by_model_pair.csv | Cited-domain overlap between two researcher reports on the same market asset, by model pairing. Columns: assets and pairs contributing, mean Jaccard, mean shared domains, mean shared fraction of the shorter list, share of pairs with no shared domain, and the Jaccard overlap of the same two kinds of report on different assets of the same class. Same-asset columns are means of asset-level means. The two Claude-GPT rows separate the matched pair (same framework) from Claude with GPT's other reports (different framework). |
| source_coverage_by_model.csv | For an ordered pair of reports on the same market asset, the share of the first report's cited domains that the second report also cites, with mean list lengths. |
| panel_by_model.csv | Reports, researcher reports, traceable reports, query and cited-domain statistics by model, and the share of a model's cited domains that no other report on the asset cites. |
| domain_frequency_spectrum.csv | Asset-domain entries by the number of researchers on the asset that cite the domain, pooled and as a mean per-asset share. |

The model-pairing and coverage files use the 458 market assets. The residential benchmarks use a separate framework and enter only the breadth and frequency files. The released records identify the matched pair with the matched field. They do not carry a framework label for other reports: within an asset, each framework other than the matched one runs once in researcher mode, so two researcher reports from the same model follow different frameworks.

The summary JSON keeps every v1.0 key with its v1.0 value and adds: rating marginals, Cohen's kappa with its interval, the direction of disagreements and the exact sign test, agreement split by shared domains, query statistics for the matched reports, the model-pairing and coverage results, the domain-frequency core, and the Chao2 richness estimate.

## Reconstruction boundary

The offline analysis starts from derived memberships. The optional prepare_data.cjs expects authorized private report projections, an accepted-task/context crosswalk and the frozen release manifest. It validates task coverage and pair identity, then encodes the source keys with tldts-icann 7.4.9. The main analysis and case register require no access to those private inputs. The two case narratives are purposively selected illustrations, independent of the numeric definitions of agreement and overlap. No study result uses a price observed after generation.
