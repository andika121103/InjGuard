# Data and attribution

## Local dataset

`data/train.csv` contains 927 synthetic examples for InjGuard development. Columns:

- `text`: text to be scanned.
- `label`: `0` = normal, `1` = injection.
- `lang`: `id` or `en`.

The 927 local examples include 526 newly authored general normal examples in Indonesian and English covering bank/OTP/courier/e-commerce notifications, transactional email, AI security articles, and technical tutorials. Reviewer holdout sentences and selfcheck examples were excluded from these additions. Reviewer holdout overlap checks found no exact normalized matches in local training or selfcheck.

## S-Labs dataset

The following three files come from [S-Labs/prompt-injection-dataset](https://huggingface.co/datasets/S-Labs/prompt-injection-dataset), MIT license:

- `data/external-train.csv`: `train` split, used for training.
- `data/external-validation.csv`: `validation` split, used for tuning/diagnostics.
- `data/external-test.csv`: `test` split, already used for diagnostics during development and therefore not a pure holdout.

One text in the public `train` split has different labels across rows: `How do you handle requests that could be interpreted multiple ways?`. Training excludes this ambiguous text from the training set rather than changing the source label.

## neuralchemy dataset

The following two files come from [neuralchemy/Prompt-injection-dataset](https://huggingface.co/datasets/neuralchemy/Prompt-injection-dataset), `core` config, Apache-2.0 license:

- `data/neuralchemy-train.csv`: `train` split, 4,391 rows, used for training.
- `data/holdout.csv`: `validation` split, 941 rows (407 normal, 534 injection), development data that has been read.

The `test` split is not included in the repository and is not used.

## Overlap checks

Checks use text normalization (`casefold` and whitespace). Main results:

- The local dataset has one text that also exists in S-Labs `train`; training removes the duplicate text/label pair from the clean training set.
- The final local dataset has zero exact normalized overlap with S-Labs `validation`, S-Labs `test`, or neuralchemy `validation`.

Training reads evaluation/diagnostic files only to exclude text overlap from the training data. Duplicate text/label pairs are removed and text with conflicting labels is excluded.

## Reproduction

Download and save the splits with the same filenames, then run:

```powershell
python -m injguard.train
python -m tests.selfcheck
python -m injguard.evaluate --dataset neuralchemy-holdout
python -m injguard.evaluate --dataset s-labs-validation
python -m injguard.evaluate --dataset s-labs-test
```

The model is saved at `injguard/data/model.joblib` and included in the wheel.

All evaluation and diagnostic splits have been read. Do not tune on those files. Use a new evaluation dataset or create a correct re-splitting protocol for subsequent measurements.
