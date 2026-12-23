# Data: snapshot of the Hugging Face Hub, 22 December 2026

The files in this folder hold the snapshot. The files in `tests/` hold the results of all tests. Files that end in `.gz` are compressed with gzip.

| File | What it holds |
| --- | --- |
| `top_list.json.gz` | The 10,000 most downloaded datasets, with labels, likes and dates |
| `census2.json`, `popular_labelled_checked.json`, `popular_labelled_restricted.json` | Which of them hold a loading script |
| `all_datasets_before_july2025.json.gz` | All 422,763 datasets created before 9 July 2025: name, date, label, downloads, number of languages |
| `population_result.json`, `wider_sample_2600.json` | Random sample of datasets without a label |
| `labelled_sample_3000.json`, `labelled_sample_7000.json`, `labelled_by_year.json` | Random sample of datasets with a label |
| `real_library_*.json` | Results of opening datasets with `datasets` 5.2.0 |
| `stranded2.json`, `rescue_plan.json`, `rescue_tests.json`, `own_files_*.json`, `no_data_check.json`, `popular_new_*.json` | Converted copies, waiting fixes and our own method for the popular datasets |
| `repair_wider_sample_raw.json`, `labelled_repairs.json`, `tests/random_79.json`, `tests/redo*` | The same tests for the random samples |
| `tests/copies_*.json` | Which converted copies are complete: file lists, rows, fields, and the verdict for each of the 377 copies (`copies_verdict.json`) |
| `tests/levels.json` | For each of the 611 tested datasets: how much the converted copy, a waiting fix and the dataset's own files give back (all, some, none), with the reason |
| `tests/own_lists.json.gz` | The lists of files of the datasets that our method was tested on |
| `tests/parts2_*.json`, `tests/links_*.json`, `tests/coverage.json`, `tests/named_files.json`, `tests/outside_data.json`, `tests/old_names.json` | The four fixed tests: does every group of files open, do pictures and sound still have their text, is every subset of the script stored, does the script take data from elsewhere |
| `tests/media_back.json` | The other direction: does a row that names a picture, a sound or a video still have this file? |
| `tests/no_data.json`, `tests/more_lists.json.gz` | Which datasets hold data files of their own, and which only a script, with the file lists behind this |
| `tests/readme_links.json` | Datasets of the samples that hold only a script: does the README name a homepage or a repository? |
| `tests/all_parts_*.json`, `tests/link_checks.json` | Earlier, less strict versions of these tests |
| `tests/script_only_*.json` | Datasets that hold nothing but a script: which addresses in the script still answer |
| `tests/restricted_scripts.json` | Which restricted datasets in the samples hold a script |
| `tests/fixes_all.json`, `tests/fixes_all_test_*.json`, `tests/fixes_gaps.json`, `tests/fixes_result.json` | Every open change request of the stranded datasets, which of them open without the script, which lack a numbered file, and which hold every subset. `fixes_complete.json` and `fixes_random*.json` are earlier, narrower searches |
| `tests/open_commands_*.json` | Commands tested with the current library, for the public list |
| `tests/incomplete_*.json` | An earlier test of our method on datasets whose copy is incomplete |
| `tests/read_100*.json`, `tests/*three*.json` | The test with 100 rows, and an earlier test with three files |
| `tests/fields_*.json` | Content of the datasets' own files compared with the copies, field by field. Result: `fields_final.json` |
| `tests/same_*.json` | An earlier comparison by rows, from which the datasets with regrouped content are taken |
| `repair_census.json`, `tests/missed_repairs_all.json` | Change history of older popular datasets, and the old versions of those without a clear title |
| `loadable_10000.json.gz`, `readme_check.json` | What the Hub's own viewer reports, and what dataset pages tell readers to do |
| `tests/models_*.json.gz`, `tests/stranded_models.json` | Models with a TensorFlow or JAX label, and those without weights in a current format |
| `tests/test300*.json`, `tests/rebuild_newest.json`, `tests/end_to_end_newest.json`, `tests/weight_lists/` | Tests and repairs of 300 random models |
| `tests/truth_*.json` | Converted old model files compared number by number with current files |
| `tests/github_coded.json` | The 248 GitHub reports and how they were sorted |
| `tests/author_check.json` | Results of the author's own check of 150 random cases |
| `tests/torchtext_*.json` | Download addresses of the torchtext loaders |
| `iso-639-3*.tab`, `joshi2020_lang2tax.txt` | Language codes (SIL International) and resource classes of languages (Joshi et al. 2020), from their public websites |
| `reading_rules.md` | Rules and possible answers for the cases that fixed rules could not settle and that were settled by reading |

## What was changed before publishing

- Names of accounts that made repairs, uploaded models or wrote reports are replaced by codes such as `account_00042`. `maintainer_1` and `maintainer_2` are the two people with the most contributions to the `datasets` library, and `owner` means that the change came from the account that owns the dataset.
- GitHub projects are replaced by codes, and links to reports are left out.
- Nine dataset names contain what looks like an access key that somebody put there by mistake. This part of the name is replaced by `key_removed_1` to `key_removed_9`.
- The texts of other people's loading scripts are left out. `script_urls.json` keeps the addresses that they use.
