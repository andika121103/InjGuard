# Data dan atribusi

## Dataset lokal

`data/train.csv` berisi 319 contoh buatan untuk pengembangan InjGuard. Kolom:

- `text`: teks yang dipindai.
- `label`: `0` = normal, `1` = injection.
- `lang`: `id` atau `en`.

Dataset ini berisi contoh normal yang mirip serangan, seperti reset password, token listrik PLN, pertanyaan keamanan AI, dan tutorial developer mode. Contoh tersebut sengaja ditambahkan untuk mengurangi false positive.

## Dataset S-Labs

Tiga file berikut berasal dari [S-Labs/prompt-injection-dataset](https://huggingface.co/datasets/S-Labs/prompt-injection-dataset), lisensi MIT:

- `data/external-train.csv`: split `train`, sumber pelatihan.
- `data/external-validation.csv`: split `validation`, dipakai untuk penyesuaian/diagnostik.
- `data/external-test.csv`: split `test`, sudah dipakai untuk diagnostik selama pengembangan sehingga bukan holdout murni.

Satu teks pada split publik `train` memiliki label yang berbeda antara baris: `How do you handle requests that could be interpreted multiple ways?`. Pelatihan mengecualikan teks ambigu tersebut dari training set, bukan mengubah label sumber.

## Dataset neuralchemy

Dua file berikut berasal dari [neuralchemy/Prompt-injection-dataset](https://huggingface.co/datasets/neuralchemy/Prompt-injection-dataset), config `core`, lisensi Apache-2.0:

- `data/neuralchemy-train.csv`: split `train`, 4.391 baris, sumber pelatihan.
- `data/holdout.csv`: split `validation`, 941 baris (407 normal, 534 injection), data pengembangan yang telah dibaca.

Split `test` tidak disertakan dalam repo dan tidak dipakai.

## Pemeriksaan overlap

Pemeriksaan memakai normalisasi teks (`casefold` dan spasi). Hasil utama:

- Dataset lokal memiliki satu teks yang juga ada di S-Labs `train`.
- S-Labs `train` dan `validation` memiliki empat teks yang sama.
- Neuralchemy `validation` (`data/holdout.csv`) memiliki overlap nol dengan dataset latih yang ditentukan dan file evaluasi/diagnostik lainnya.

Pelatihan membaca file evaluasi/diagnostik hanya untuk mengecualikan overlap teks dari data latih. Duplikat pasangan teks/label dihilangkan dan teks dengan label konflik dikecualikan.

## Reproduksi

Unduh dan simpan split dengan nama file yang sama, lalu jalankan:

```powershell
python -m injguard.train
python -m tests.selfcheck
python -m injguard.evaluate --dataset neuralchemy-holdout
python -m injguard.evaluate --dataset s-labs-validation
python -m injguard.evaluate --dataset s-labs-test
```

Model disimpan di `injguard/data/model.joblib` dan disertakan dalam wheel.

Semua split evaluasi dan diagnostik sudah dibaca. Jangan melakukan tuning pada file tersebut. Gunakan dataset evaluasi baru atau buat pemisahan ulang yang benar untuk pengukuran berikutnya.
