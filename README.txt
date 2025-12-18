# Faroese Corpus Project: Subject Case Variation in Experiencer Constructions

This repository contains the data and analysis code for a corpus-based study of subject case variation in Faroese experiencer predicates, conducted as part of a graduate course project in usage-based linguistics.

The study investigates the alternation between dative and nominative experiencers in Faroese, with particular focus on the verb dáma ‘like’, using data from the Nordic Dialect Corpus (NDC).

---

## Repository contents

faroese-corpus-project/
├── all-words2.csv
├── analyze_corpus.py
├── README.txt


### Files

- `all-words2.csv`  
  A CSV file containing derived data from NDC concordance searches.  
  The file includes token-level contextual information and morphosyntactic annotations used in the analysis.

- `analyze_corpus.py`
  A Python script that:
  - parses token-level annotations,
  - identifies subject candidates,
  - computes descriptive statistics for subject case (DAT vs. NOM),
  - summarizes results by lemma, age group, and region.

- `README.txt`
  This file.

---

## Data source and licensing note

The original data underlying this project come from the Nordic Dialect Corpus (NDC).  
Due to licensing restrictions, raw corpus data are not redistributed here.

Instead, this repository contains:
- derived and manually corrected data,
- coded excerpts sufficient to reproduce the analysis,
- analysis scripts.

This approach follows best practices for ethical corpus research and reproducibility.

---

## Requirements

To reproduce the analysis, you need:

- Python 3.9 or higher
- pandas

No other external libraries are required.

---

## Reproducing the analysis

### 1. Download the repository

You can either:
- click Code → Download ZIP on GitHub, or
- clone the repository:

```bash

git clone https://github.com/hanikatto/faroese-corpus-project
cd faroese-corpus-project

pip install pandas

python analyze_corpus.py

```

The script reads all-words2.csv and prints quantitative results to the terminal.
No command-line arguments are required.

For questions about the analysis or data structure, please contact the repository owner at <dhoney88@hawaii.edu>.
