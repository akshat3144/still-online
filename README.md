# Still Online, No Longer Loading

Code and data for the paper *Still Online, No Longer Loading: How Two Software Updates Stranded Thousands of AI Datasets and Models, and How to Recover Most of Them* (Akshat Gupta, Plaksha University).

Two software updates at Hugging Face, in July 2025 and January 2026, left about 6,200 datasets and 11,963 models behind. They are still online, but they no longer load in the normal way. This repository holds the measurements behind the paper, and two small programs that open many of these datasets and models again, without the old software.

| How much can be read? | Without this work | With it |
|---|---|---|
| Popular stranded datasets, all parts | 75 of 182 | 148 of 182 |
| All stranded datasets on the Hub, all parts (estimate) | 39% | 64% |
| Stranded models, every weight found in the old file (random sample) | | 295 of 300 |

**This repository contains no content of any dataset or model,** and no texts of other people's loading scripts. Names of account owners who made repairs, uploaded models or wrote reports are replaced by codes.

## Open a dataset or a model again

```
pip install -r requirements.txt

python tools/reopen_dataset.py miracl/miracl-corpus
python tools/reopen_model.py <owner/model> <output folder>
```

The first program looks for a converted copy and for readable files in the dataset itself, and prints a command that works. It also names the subsets that a copy lacks. The second one converts an old TensorFlow or JAX weight file to safetensors, without TensorFlow or JAX. Neither of them ever runs code from a dataset or model.

[`results/popular_rescue_list.csv`](results/popular_rescue_list.csv) lists the 182 popular datasets that were stranded on 22 December 2026. It says how much of each can be read, and gives a tested command where we found one.

## Repository layout

| Path | Content |
|---|---|
| `tools/` | The two programs above |
| `results/` | The list of 182 popular datasets, with a tested way to open each one where we found one |
| `data/` | Snapshot of the Hugging Face Hub of 22 December 2026 and the results of all tests. [`data/README.md`](data/README.md) describes every file |
| `analysis/` | Computes every number in the paper from `data/`, and draws the figures |
| `scripts/` | The programs that collected and tested the data |

## Reproducing the numbers and figures

```
python analysis/compute_numbers.py    # writes analysis/numbers.json, about half a minute
python analysis/figures.py            # writes analysis/figures/
```

Both read only the files in `data/` and do not go online. The programs in `scripts/` do go online. The Hub has changed since the snapshot, so running them again gives different results.

## Licence and citation

- **Code:** MIT License (`LICENSE`).
- **Data:** CC BY 4.0 (`LICENSE-DATA.md`, with the exceptions named there).

Every release is archived at Zenodo. Please cite: Gupta, A. (2026). *Still Online, No Longer Loading: How Two Software Updates Stranded Thousands of AI Datasets and Models, and How to Recover Most of Them.*
