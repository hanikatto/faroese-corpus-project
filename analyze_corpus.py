import pandas as pd
from collections import defaultdict

# ---------------------------------------------------------
# 1. Load CSV
# ---------------------------------------------------------

csv_path = "all-words2.csv"
df = pd.read_csv(csv_path, encoding="utf-8-sig")

print(df.head())
print(df.columns)

# ---------------------------------------------------------
# 2. Helper: parse a single token string "word/lemma/pos/tense/person/case"
# ---------------------------------------------------------

def parse_token(token_str):
    """
    Parse a token like:
      "dáma/dáma/verb/pres/__UNDEF__/__UNDEF__"
    into a dict with keys:
      wordform, lemma, pos, tense, person, case
    """
    token_str = str(token_str).strip()
    if not token_str:
        return None
    
    parts = token_str.split('/')
    
    # Sometimes there may be malformed tokens; handle gracefully
    if len(parts) != 6:
        # print("Malformed token:", token_str)
        return None
    
    wordform, lemma, pos, tense, person, case = parts
    return {
        "wordform": wordform,
        "lemma": lemma,
        "pos": pos,
        "tense": tense,
        "person": person,
        "case": case,
    }

# ---------------------------------------------------------
# 3. Expand each row into token-level data
#    (left context, match, right context)
# ---------------------------------------------------------

def expand_row_to_tokens(row):
    """
    For a single row of the main DataFrame (one hit),
    expand left context, match, right context into
    multiple token rows.

    Returns a list of dicts, one per token.
    """
    tokens_out = []

    corpus_pos = row["Corpus position"]
    informant_id = row["Informant ID"]
    rec_year = row["Recording year"]
    birth_year = row["Birth year"]
    gender = row["Gender"]
    age_group = row["Age group"]
    age = row["Age"]
    place = row["Place"]
    area = row["Area"]
    
    left_ctx = str(row["Left context"])
    match = str(row["Match"])
    right_ctx = str(row["Right context"])
    
    left_tokens = [t for t in left_ctx.split() if t.strip()]
    match_tokens = [t for t in match.split() if t.strip()]
    right_tokens = [t for t in right_ctx.split() if t.strip()]
    
    # Left context: index -len(left_tokens) ... -1
    for i, tok_str in enumerate(left_tokens):
        parsed = parse_token(tok_str)
        if parsed is None:
            continue
        token_dict = {
            "corpus_position": corpus_pos,
            "informant_id": informant_id,
            "recording_year": rec_year,
            "birth_year": birth_year,
            "gender": gender,
            "age_group": age_group,
            "age": age,
            "place": place,
            "area": area,
            "segment": "left",
            "token_index": i - len(left_tokens),
        }
        token_dict.update(parsed)
        tokens_out.append(token_dict)
    
    # Match: index 0 (we assume exactly one token here, usually a verb)
    for i, tok_str in enumerate(match_tokens):
        parsed = parse_token(tok_str)
        if parsed is None:
            continue
        token_dict = {
            "corpus_position": corpus_pos,
            "informant_id": informant_id,
            "recording_year": rec_year,
            "birth_year": birth_year,
            "gender": gender,
            "age_group": age_group,
            "age": age,
            "place": place,
            "area": area,
            "segment": "match",
            "token_index": 0 + i,
        }
        token_dict.update(parsed)
        tokens_out.append(token_dict)
    
    # Right context: index 1 .. len(right_tokens)
    for i, tok_str in enumerate(right_tokens):
        parsed = parse_token(tok_str)
        if parsed is None:
            continue
        token_dict = {
            "corpus_position": corpus_pos,
            "informant_id": informant_id,
            "recording_year": rec_year,
            "birth_year": birth_year,
            "gender": gender,
            "age_group": age_group,
            "age": age,
            "place": place,
            "area": area,
            "segment": "right",
            "token_index": i + 1,
        }
        token_dict.update(parsed)
        tokens_out.append(token_dict)
    
    return tokens_out

# Expand the full dataframe into a token-level dataframe
all_tokens = []
for idx, row in df.iterrows():
    all_tokens.extend(expand_row_to_tokens(row))

tokens_df = pd.DataFrame(all_tokens)

print("\nToken-level dataframe preview:")
print(tokens_df.head())
print(tokens_df["segment"].value_counts())

# ---------------------------------------------------------
# 4. Identify the target verbs (match segment only, AND POS=verb)
# ---------------------------------------------------------

# lemmas of interest
target_verbs = {"dáma", "nýta", "nýtast", "huga", "hjálpa", "dámi"}

match_tokens = tokens_df[tokens_df["segment"] == "match"].copy()

print("\nPOS tags among match tokens for target lemmas:")
print(
    match_tokens[match_tokens["lemma"].isin(target_verbs)]["pos"]
    .value_counts()
)

verb_mask = (
    match_tokens["lemma"].isin(target_verbs)
    & match_tokens["pos"].str.startswith("verb")
)

matches_df = match_tokens[verb_mask].copy()

print("\nNumber of *verbal* matches for target verbs:", len(matches_df))
print(matches_df[["lemma", "wordform", "pos"]].head(20))

# ---------------------------------------------------------
# 4b. Collapse lemmas: treat 'dámi' as 'dáma'
# ---------------------------------------------------------

lemma_collapse_map = {
    "dámi": "dáma",
}

matches_df["lemma"] = matches_df["lemma"].replace(lemma_collapse_map)

# Safety: drop any stray 'líka' if present for any reason
matches_df = matches_df[matches_df["lemma"] != "líka"]

print("\nLemma counts after collapsing 'dámi' into 'dáma' and dropping 'líka':")
print(matches_df["lemma"].value_counts())

# ---------------------------------------------------------
# 5. Heuristic: find a "subject candidate" for each match
#    -> last pronoun or noun with NON-ACC case in left context
# ---------------------------------------------------------

def find_subject_candidate(tokens_df, corpus_position):
    """
    Given all tokens and a corpus_position, look at
    left-context tokens and return the last pronoun/noun
    with a non-UNDEF, non-ACC case (i.e., DAT or NOM).
    """
    subset = tokens_df[
        (tokens_df["corpus_position"] == corpus_position) &
        (tokens_df["segment"] == "left")
    ].sort_values("token_index")
    
    # Scan from right to left
    for _, tok in subset.iloc[::-1].iterrows():
        pos = tok["pos"]
        case = tok["case"]
        # Skip ACC:
        if pos in ("pron", "noun") and case not in ("__UNDEF__", "acc"):
            return tok
    
    return None

subject_lemmas = []
subject_cases = []
subject_wordforms = []
subject_pos = []
subject_found_flags = []

for idx, row in matches_df.iterrows():
    cp = row["corpus_position"]
    subj = find_subject_candidate(tokens_df, cp)
    if subj is not None:
        subject_found_flags.append(True)
        subject_lemmas.append(subj["lemma"])
        subject_cases.append(subj["case"])
        subject_wordforms.append(subj["wordform"])
        subject_pos.append(subj["pos"])
    else:
        subject_found_flags.append(False)
        subject_lemmas.append(None)
        subject_cases.append(None)
        subject_wordforms.append(None)
        subject_pos.append(None)

matches_df["subject_found"] = subject_found_flags
matches_df["subject_lemma"] = subject_lemmas
matches_df["subject_case"] = subject_cases
matches_df["subject_wordform"] = subject_wordforms
matches_df["subject_pos"] = subject_pos

print("\nPreview of matches with subject candidates (DAT/NOM only):")
print(matches_df[[
    "corpus_position", "lemma", "wordform", "subject_found",
    "subject_wordform", "subject_lemma", "subject_case"
]].head(20))

# ---------------------------------------------------------
# 6. Quantitative summaries
#   (DAT + NOM only)
# ---------------------------------------------------------

# Filter down to rows with a found subject and DAT/NOM case
subj_df = matches_df[
    (matches_df["subject_found"]) &
    (matches_df["subject_case"].isin(["dat", "nom"]))
].copy()

# 6.1. How many tokens per lemma?
print("\n=== Tokens per verb lemma (matches_df) ===")
print(matches_df["lemma"].value_counts())

# 6.2. How many matches have an identifiable (DAT/NOM) subject?
print("\n=== Subject identified? (overall) ===")
print(matches_df["subject_found"].value_counts())

print("\n=== Subject identified with DAT/NOM only ===")
print(subj_df["subject_case"].value_counts())

# 6.3. Distribution of subject case by lemma (DAT vs NOM only)
print("\n=== Subject case distribution by lemma (DAT/NOM only) ===")
print(
    subj_df
    .groupby(["lemma", "subject_case"])
    .size()
    .unstack(fill_value=0)[["dat", "nom"]]
)

# 6.4. Subject case distribution by age group (usage-based variation)
print("\n=== Subject case by age group (DAT/NOM only) ===")
print(
    subj_df
    .groupby(["age_group", "subject_case"])
    .size()
    .unstack(fill_value=0)[["dat", "nom"]]
)

# 6.5. Subject case by area / region
print("\n=== Subject case by area (DAT/NOM only) ===")
print(
    subj_df
    .groupby(["area", "subject_case"])
    .size()
    .unstack(fill_value=0)[["dat", "nom"]]
)

# 6.6. Subject case by lemma *and* age group
print("\n=== Subject case by lemma and age group (DAT/NOM only) ===")
print(
    subj_df
    .groupby(["lemma", "age_group", "subject_case"])
    .size()
    .unstack(fill_value=0)[["dat", "nom"]]
)

# 6.7. Percentages by age group (DAT/NOM only)
print("\n=== Percent subject case by age group (DAT/NOM only) ===")
age_percent = (
    subj_df
    .groupby(["age_group", "subject_case"])
    .size()
    .groupby(level=0)
    .apply(lambda s: 100 * s / s.sum())
)
print(age_percent.unstack(fill_value=0)[["dat", "nom"]])

# 6.8. Percentages by area (DAT/NOM only)
print("\n=== Percent subject case by area (DAT/NOM only) ===")
area_percent = (
    subj_df
    .groupby(["area", "subject_case"])
    .size()
    .groupby(level=0)
    .apply(lambda s: 100 * s / s.sum())
)
print(area_percent.unstack(fill_value=0)[["dat", "nom"]])