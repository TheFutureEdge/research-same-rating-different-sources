#!/bin/sh
# Rebuild the arXiv upload bundle from the manuscript source.
# Usage, from any folder: sh arxiv/build_arxiv_bundle.sh
set -e
cd "$(dirname "$0")"
cp ../source/Same_Rating_Different_Sources.tex main.tex
mkdir -p figures
rm -f arxiv_source.zip
for f in silver_trail rating_agreement overlap_and_agreement model_pair_overlap source_identity panel_breadth; do
  cp "../figures/$f.pdf" "figures/$f.pdf"
  set -- "$@" "figures/$f.pdf"
done
zip -q -X arxiv_source.zip main.tex "$@"
echo "Wrote $(pwd)/arxiv_source.zip"
