# Where a language model was used as a reading tool, and by which rules

Fixed rules could not settle every case. For the rest, the author used a language model (Claude Opus 5.6, Anthropic, model name `claude-opus-5-6`, in the program Claude Code, on 22 and 23 December 2026) as a tool for reading and sorting. This file gives the task, the possible answers and the rules for each of these steps, and where the results are saved. The author checked 150 random cases by hand (`tests/author_check.json`).

## 1. Is a converted copy complete? (79 of 377 copies)

- **Given:** the text of the loading script (read, never run), the description of the dataset, its list of files, and the subsets, splits, fields, sizes and dates of the copy.
- **Answers:** complete or incomplete, with a reason.
- **Rules:** incomplete if a subset, split or field that the script delivers is missing, if pictures or sound are missing and only their file names are left, or if the data was changed after the copy was made. Not incomplete if a missing subset only repeats others or never had any data, or if only names or the order differ.
- **Saved in:** `tests/copies_verdict.json` (`how: read`). The other 298 passed all fixed rules in `copies_check2.py`. The tool was also run on 50 random ones of these (`copies_spot_check_ids.json`), and no error turned up.

## 2. How much of a dataset can be read from its own files?

Four fixed tests come first: every group of files opens (`all_parts2.py`), pictures, sound and video still have their text or label (`links.py`), every subset and data file that the script names is stored (`coverage.py`, and `named_files.py` for scripts that take the names from a list), and the script names no address outside the dataset (`outside_data.py`). A dataset that passes all four counts as "all parts" without any judgement. The tool was used only for those that failed a test.

- **Given:** which tests failed and why, the list of files, and the text of the loading script.
- **Answers:** all (nothing is missing that the script would have delivered, as far as one can see), some, or none, with a reason.
- **Rules:** all is allowed if the subsets are only different views, filters or joins of files that are stored, if the names in the script and in the files differ only in spelling, if an address outside is only a home page or an older name, or if pictures or sounds are linked to their text in a way that the test cannot see. It is not allowed if a subset, a language, a file that the script names or a part of the content is not stored, or if files need special software or run code when they are opened. Pictures for a README, settings, weights of models and backups do not count as data.
- **Result:** 156 datasets were tested, 60 passed all four tests, and the other 96 were settled by reading: all (64), some (29), none (3).
- **Saved in:** `scripts/hf-datasets/levels_read.json` and `coverage_read.json`, with the reason for each case. `levels.py` puts everything together and writes `tests/levels.json`. There, `own_how` says whether a case passed the fixed tests or was read, and `tests_failed` names the tests.

The other direction was checked without this tool: `media_back.py` asks whether a row that names a picture, a sound or a video still has this file.

The subsets and splits of ten waiting fixes were compared with those in the script in the same way. The result and the reason are in `fixes_result.py`.

## 3. Why does a field differ from the converted copy?

- **Given:** the fields for which our row and the row of the copy do not agree, with examples, and the text of the loading script.
- **Answers:** recoded (the script changed how a value is written, or added a field), other file (the script took the field from a second file), regrouped (the script joined or split rows), different.
- **Saved in:** `scripts/hf-datasets/fields_read.json` and `tests/fields_final.json`.

## 4. GitHub reports (248)

- **Given:** title and opening text of each issue or change request that contains the error message "Dataset scripts are no longer supported".
- **Question 1:** is it about data that no longer loads because of the change, and not a copy of another report? Answers: yes, no.
- **Question 2:** what had stopped working? Answers: testing AI models, tutorial or course, another dataset or library, training AI models, application, automated tests, unclear, other.
- **Question 3:** what does the first post do or propose? Answers: no solution yet, stay with an old version, use another dataset, read the files directly, use a converted copy, own conversion, remove the dataset, other.
- **Saved in:** `tests/github_coded.json`.

## 5. Datasets that hold only a script and have no copy (89: 84 in the random samples and five more among the popular ones)

- **Given:** the text of the script and the answers of the addresses in it (first bytes only).
- **Answers:** an address works, another software library, another dataset on the Hub, the address is dead, the user had to provide the data, no data named.
- **Saved in:** `tests/script_only_verdict.json`.

The article names the other uses of the tool in Section 4, and gives the results of the author's own checks in Sections 4.7, 4.9 and 4.10.
