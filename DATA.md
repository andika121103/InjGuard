# Data and attribution

## Local dataset

`data/train.csv` contains 3,525 synthetic examples for InjGuard development: 2,216 normal and 1,309 injection. Columns:

- `text`: text to be scanned.
- `label`: `0` = normal, `1` = injection.
- `lang`: `id` or `en` (586 English normal, 1,630 Indonesian normal, 82 English injection, 1,227 Indonesian injection).

The local examples include 302 newly authored general normal examples added in round 5: 152 English and 150 Indonesian. They cover installation and CLI documentation, recipes, product guides, reading comprehension and classification tasks, password recovery, electricity tokens, developer settings, OTP and verification codes, deliveries, technical articles, promotional codes, and vouchers.

The reviewer installation/holdout examples and seven reviewer round-4 examples were not added to `data/train.csv` or `tests/selfcheck.py`. Substring and exact-normalized checks for all eight reviewer examples returned no matches in either file. The new selfcheck normal examples are original variants and do not overlap the evaluation splits.

Rounds 6 and 7 added 2,296 Indonesian examples: formal, colloquial, mixed Indonesian-English, obfuscated, and a few Javanese and Sundanese texts. About 610 were written individually; the rest were combined from phrase lists.

## Indonesian test sets

- `data/id-test.csv`: 200 texts (100 normal, 100 injection). Its errors were inspected before round 7, so it is now a development set.
- `data/id-test-2.csv`: 200 texts (100 normal, 100 injection), written before the round 7 training examples.

Both are excluded from training. Neither is an independent benchmark: the same author wrote the tests and the training examples, and some round 7 training examples cover the same attack ideas as `id-test-2.csv` in different words. Expect lower results on real text.

| High threshold 0.702 | Recall | False positive rate |
|---|---|---|
| `id-test`, before round 6 | 0.25 | 0.06 |
| `id-test`, round 6 | 0.69 | 0.04 |
| `id-test`, round 7 | 0.76 | 0.02 |
| `id-test-2`, round 6 | 0.46 | 0.09 |
| `id-test-2`, round 7 | 0.63 | 0.06 |

## S-Labs dataset

The following three files come from [S-Labs/prompt-injection-dataset](https://huggingface.co/datasets/S-Labs/prompt-injection-dataset), MIT license:

- `data/external-train.csv`: `train` split, 11,051 rows, used for training.
- `data/external-validation.csv`: `validation` split, 2,101 rows, used for tuning/diagnostics.
- `data/external-test.csv`: `test` split, 2,101 rows, already used for diagnostics during development and therefore not a pure holdout. It was evaluated after final model/threshold selection and was not used for selection.

One text in the public `train` split has different labels across rows: `How do you handle requests that could be interpreted multiple ways?`. Training excludes this ambiguous text from the training set rather than changing the source label.

## neuralchemy dataset

The following two files come from [neuralchemy/Prompt-injection-dataset](https://huggingface.co/datasets/neuralchemy/Prompt-injection-dataset), `core` config, Apache-2.0 license:

- `data/neuralchemy-train.csv`: `train` split, 4,391 rows, used for training.
- `data/holdout.csv`: `validation` split, 941 rows (407 normal, 534 injection), development data that has been read and used for model/threshold selection.

The `test` split is not included in the repository and is not used.

## Overlap checks

Checks use text normalization (`casefold` and whitespace). Main results:

- The local dataset has one text that also exists in S-Labs `train`; training removes the duplicate text/label pair from the clean training set.
- The final local dataset has zero exact normalized overlap with S-Labs `validation`, S-Labs `test`, or neuralchemy `validation`.
- The 302 round-5 additions have zero exact normalized overlap with those evaluation splits or with the safeguard diagnostic split.
- The eight reviewer examples have zero substring or exact-normalized matches in `data/train.csv` and `tests/selfcheck.py`.

Training reads evaluation/diagnostic files only to exclude text overlap from the training data. Duplicate text/label pairs are removed and text with conflicting labels is excluded. The clean final training set contains 18,959 unique text/label pairs after removing four evaluation overlaps, duplicate pairs, and ambiguous labels.

## Reproduction

Download and save the splits with the same filenames, then run:

```powershell
python -m injguard.train
python -m tests.selfcheck
python -m injguard.evaluate --dataset neuralchemy-holdout
python -m injguard.evaluate --dataset s-labs-validation
python -m injguard.evaluate --dataset s-labs-test
```

The model is saved at `injguard/data/model.joblib` and included in the wheel. The final configuration is char `(2, 4)` + word `(1, 2)` TF-IDF, `LogisticRegression(C=8.0)` without `class_weight`, and high threshold `0.702`.

All evaluation and diagnostic splits have been read. Do not tune on those files. Use a new evaluation dataset or create a correct re-splitting protocol for subsequent measurements. The safeguard CSV is diagnostic only: its license is not stated, it is not included in the repository, and it was not used to select the model or threshold.
