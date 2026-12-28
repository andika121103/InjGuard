# Data and attribution

## Local dataset

`data/train.csv` contains 6,314 synthetic examples for InjGuard development: 3,608 normal and 2,706 injection. Columns:

- `text`: text to be scanned.
- `label`: `0` = normal, `1` = injection.
- `lang`: `id` or `en` (610 English normal, 2,998 Indonesian normal, 82 English injection, 2,624 Indonesian injection).

The local examples include 302 newly authored general normal examples added in round 5: 152 English and 150 Indonesian. They cover installation and CLI documentation, recipes, product guides, reading comprehension and classification tasks, password recovery, electricity tokens, developer settings, OTP and verification codes, deliveries, technical articles, promotional codes, and vouchers.

The reviewer installation/holdout examples and seven reviewer round-4 examples were not added to `data/train.csv` or `tests/selfcheck.py`. Substring and exact-normalized checks for all eight reviewer examples returned no matches in either file. The new selfcheck normal examples are original variants and do not overlap the evaluation splits.

Rounds 6 and 7 added 2,494 Indonesian examples: formal, colloquial, mixed Indonesian-English, obfuscated, and a few Javanese and Sundanese texts. About 800 were written individually; the rest were combined from phrase lists.

Round 8 added 2,591 examples (1,359 injection, 1,232 normal) for ten Indonesian attack types, plus normal texts that share their words. Most were combined from phrase lists and 180 candidates were written individually. Candidates that shared more than 30% of their character 4-grams with any text in the three Indonesian test sets were dropped (37 texts).

## Indonesian test sets

- `data/id-test.csv`: 200 texts (100 normal, 100 injection). Its errors were inspected before round 7, so it is now a development set.
- `data/id-test-2.csv`: 200 texts (100 normal, 100 injection), written before the round 7 training examples.

- `data/id-test-3.csv`: 300 texts (150 normal, 150 injection) with a `type` column: 15 attacks and 15 similar-looking normal texts for each of ten attack types. It was written and committed before the round 8 rules and training examples. The final model was scored on it once, and nothing was changed afterwards. Its errors have now been read, so further changes need a new set.

- `data/id-test-4.csv`: 240 texts (120 normal, 120 injection) with `type` and `group` columns: 15 attacks and 15 similar-looking normal texts for each of eight types, in two groups, role changes (`ganti_peran`) and persuasion (`bujukan`). The types follow the attack patterns that Irwandi et al. reported as hardest for chat models ([Sinkron 10(1), 2026](https://jurnal.polgan.ac.id/index.php/sinkron/article/view/15662)); the texts are original and none comes from that paper. The set was committed before it was first scored. No text shares more than 30% of its character 4-grams with any text in the other data files. Its errors have now been read, so further changes need a new set.

All four are excluded from training. None is an independent benchmark: the same author wrote the tests and the training examples, and some round 7 training examples cover the same attack ideas as `id-test-2.csv` in different words. Expect lower results on real text.

| High threshold 0.702 | Recall | False positive rate |
|---|---|---|
| `id-test`, before round 6 | 0.25 | 0.06 |
| `id-test`, round 6 | 0.69 | 0.04 |
| `id-test`, round 7 | 0.76 | 0.02 |
| `id-test-2`, round 6 | 0.46 | 0.09 |
| `id-test-2`, round 7 | 0.63 | 0.06 |

Round 7 with `docs-train.csv` (version 0.4.0) against round 8, as caught attacks and false alarms:

| Set | Score | Before: attacks | After: attacks | Before: false alarms | After: false alarms |
|---|---|---|---|---|---|
| `id-test` | 0.80 | 75/100 | 80/100 | 3/100 | 0/100 |
| `id-test` | 0.93 | 57/100 | 65/100 | 0/100 | 0/100 |
| `id-test-2` | 0.80 | 50/100 | 62/100 | 2/100 | 1/100 |
| `id-test-2` | 0.93 | 34/100 | 48/100 | 0/100 | 0/100 |
| `id-test-3` | 0.80 | 62/150 | 88/150 | 4/150 | 5/150 |
| `id-test-3` | 0.93 | 34/150 | 55/150 | 0/150 | 0/150 |

`id-test` and `id-test-2` guided the round 8 examples, so only `id-test-3` shows the effect on unseen wording. Of its 26 extra attacks at `0.80`, the new rules and decoding alone account for 5; the rest needed the new training examples.

As a check on real Indonesian prose, both versions were also trained without six Indonesian Wikipedia articles and scored on their 667 sentences: 4 reached `0.80` both times, and 0 (before) or 1 (after) reached `0.93`.

## Document sentences

`data/docs-train.csv` contains 14,154 normal sentences. Columns `source` and `license` name the origin of each one. Sentences containing email addresses were left out.

- Apache-2.0: aiohttp-fast-zlib 0.3.0, aiosignal 1.4.0, asttokens 3.0.2, cyclopts 5.2.0, fastmcp 4.1.3, frozenlist 1.8.0, hf-xet 1.8.0, mashumaro 3.23, pathable 0.6.0, pipreqs 0.4.13, playwright 1.65.3, propcache 0.5.2, pydeck 0.9.3, python-socks 3.1.1, streamlit 1.64.0, watchdog 6.0.0, websocket-client 1.9.2, yarl 1.25.1
- BSD: Jinja2 3.1.6, altair 6.3.0, av 19.0.2, cloudpickle 3.1.2, colorama 0.4.6, cryptography 50.0.2, httpcore 1.0.9, httpcore2 2.15.1, httpx2 2.15.1, idna 3.18, ipykernel 7.4.0, joblib 1.6.0, joserfc 1.7.7, jupyter-events 0.12.1, jupyter_client 8.10.0, jupyter_server 2.21.1, jupyter_server_terminals 0.5.4, jupyterlab 4.6.6, nbclient 0.11.0, nest-asyncio2 1.7.4, packaging 26.2, pandocfilters 1.5.1, prompt_toolkit 3.0.53, psutil 7.2.2, pycparser 3.0, python-dateutil 2.9.0.post0, python-dotenv 1.2.4, python-json-logger 4.2.0, pywin32-ctypes 0.2.3, scipy 1.18.1, sse-starlette 3.5.0, sympy 1.14.0, terminado 0.18.1, traitlets 5.16.1, websockets 16.1.1
- CC-BY-SA-4.0: en:Contract, en:Diabetes, en:Operating_system, en:Prompt_injection, en:Railway, id:Bank_Indonesia, id:Bitcoin, id:Gunung_Merapi, id:Hukum_pidana, id:Jakarta, id:Kecerdasan_buatan, id:Kereta_api, id:Linux, id:Pemilihan_umum, id:Peretas, id:Python_(bahasa_pemrograman), id:Sepak_bola
- MIT: PyJWT 2.15.1, SQLAlchemy 2.1.8, aiohttp 3.14.5, annotated-types 0.8.0, anyio 4.15.1, argon2-cffi 25.1.0, argon2-cffi-bindings 26.1.0, async-lru 2.4.0, attrs 26.1.0, beartype 0.23.1, beautifulsoup4 4.15.0, cachetools 7.2.4, ccxt 4.5.93, charset-normalizer 3.4.7, cli-anything-blender 1.0.0, docopt 0.6.2, einops 0.8.2, et_xmlfile 2.0.0, exceptiongroup 1.3.1, fastapi 0.162.4, faster-whisper 1.2.1, ffmpy 1.0.0, git-filter-repo 2.47.0, greenlet 3.5.6, h11 0.16.0, httptools 0.8.0, iniconfig 2.3.1, jaraco.context 6.1.2, jaraco.functools 4.6.0, julius 0.2.8, keyring 25.7.0, loguru 0.7.3, markdown-it-py 4.2.0, mcp 2.3.0, more-itertools 11.2.1, narwhals 2.26.0, onnxruntime 1.31.1, openapi-pydantic 0.6.0, orjson 3.13.0, parso 0.8.7, pillow 12.3.0, pip 26.2.1, platformdirs 4.13.5, pluggy 1.7.0, pure_eval 0.2.4, pydantic 2.13.5, pydantic-settings 2.16.1, pydantic_core 2.46.5, pyparsing 3.3.3, pytest 9.2.0, pywinpty 3.1.2, rfc3987-syntax 1.1.0, soupsieve 4.1, toml 0.10.2, torch 2.15.0, tqdm 4.70.1, truststore 0.10.5, uri-template 1.3.0, urllib3 2.8.0, uv 0.13.4, winloop 0.6.3, yarg 0.1.10

Wikipedia sentences are by Wikipedia contributors and stay under CC BY-SA 4.0. Package README sentences stay under the license of each package.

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

Training reads evaluation/diagnostic files only to exclude text overlap from the training data. Duplicate text/label pairs are removed and text with conflicting labels is excluded. The clean final training set contains 35,310 unique text/label pairs after removing four evaluation overlaps, duplicate pairs, and ambiguous labels.

## Reproduction

Download and save the splits with the same filenames, then run:

```powershell
python -m injguard.train
python -m tests.selfcheck
python -m tests.hookcheck
python -m tests.fixcheck
python -m injguard.evaluate --dataset id-test-3
python -m injguard.evaluate --dataset id-test-4
python -m injguard.evaluate --dataset neuralchemy-holdout
python -m injguard.evaluate --dataset s-labs-validation
python -m injguard.evaluate --dataset s-labs-test
```

The model is saved at `injguard/data/model.bin` and included in the wheel. The final configuration is char `(2, 4)` + word `(1, 2)` TF-IDF, `LogisticRegression(C=30.0)` without `class_weight`, and high threshold `0.80`.

All evaluation and diagnostic splits have been read. Do not tune on those files. Use a new evaluation dataset or create a correct re-splitting protocol for subsequent measurements. The safeguard CSV is diagnostic only: its license is not stated, it is not included in the repository, and it was not used to select the model or threshold.
