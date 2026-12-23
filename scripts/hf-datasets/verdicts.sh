# From the saved tests to the verdicts and the public list (offline, except for unknown old names of datasets)
cd "$(dirname "$0")/../.." && export PYTHONUTF8=1 PYTHONWARNINGS=ignore
python scripts/hf-datasets/fixes_result.py | head -1 && python scripts/hf-datasets/levels.py > /dev/null && python scripts/hf-datasets/coverage.py 2>/dev/null | head -1 && python scripts/hf-datasets/outside_data.py | head -1 && python scripts/hf-datasets/levels.py | cut -c1-200 && python scripts/hf-datasets/no_data.py | head -3 && python scripts/hf-datasets/update_list.py | head -3
