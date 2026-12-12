# Beyond the Silo

Veera Babu Tiragatla · Technical working paper · 10 April 2026 · Expanded December 2026

This directory preserves the December evaluation of the [August validation lab](https://github.com/VeeraBabuTiragatla/SAP-HANA-to-Microsoft-Fabric-Migration/tree/db5152b132e42bc5a02cf61d4924606ecef04517). The [April manuscript](https://github.com/VeeraBabuTiragatla/SAP-HANA-to-Microsoft-Fabric-Migration/blob/deaacbf7f436614c23d757466263ac535a1e6b01/README.md) and original diagram remain in the repository history. The experiment compares synthetic extracts locally. It measures neither live connectivity nor platform performance.

## Approved December release

- [Technical evidence and reproducibility report (Word)](Beyond_the_Silo_Evidence.docx)
- [Download the self-contained replication package (ZIP)](Beyond_the_Silo_Replication.zip)

Extract the ZIP into a new folder and run `python -B reproduce.py` there with Python 3.10+ and SQLite 3.39+. The archive includes the April source texts, August lab and recorded December results. Use the full Git clone procedure below as an alternative.

## Inspect the recorded evidence

- [Case reports](results/cases.json) contain expected validator outcomes, observed diagnostics and SQL rows. The five SQL flags represent count, duplicate, null, daily aggregate and status distribution signals in that order.
- [Original tests](results/original_tests.txt) and [recorded environment](results/environment.txt) document the baseline. B0 and D5 overlap those two tests.
- [Source manifest](sources.tsv) identifies the exact Git objects used. [References](references.psv) pairs each citation with its URL.
- [Harness](reproduce.py) contains the controlled changes. D1–D8 are target defects. P1–P3 probe price formatting, order independence and a shared negative quantity. A pass indicates correspondence under the implemented rules only.

## Reproduce in a temporary directory

Use a full Git clone with the April and August history, Python 3.10 or later and SQLite 3.39 or later. No external packages, accounts or connections to SAP or Fabric are required. From the repository root, run the following in a POSIX shell. The script reconstructs the exact input layout using Git objects, verifies all 15 source blobs through the original harness and keeps the committed evidence unchanged.

```sh
python3 -B - <<'PY'
import csv, json, shutil, subprocess, sys, tempfile
from pathlib import Path
src = Path('research/beyond-the-silo')
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    for name in ['sources.tsv', 'reproduce.py']:
        shutil.copyfile(src / name, work / name)
    with (work / 'sources.tsv').open() as f:
        for row in csv.DictReader(f, delimiter='\t'):
            target = work / row['file']
            target.parent.mkdir(parents=True, exist_ok=True)
            obj = row['commit'] + ':' + row['path']
            target.write_bytes(subprocess.check_output(['git', 'show', obj]))
    subprocess.run([sys.executable, '-B', 'reproduce.py'], cwd=work, check=True)
    recorded = json.loads((src / 'results/cases.json').read_text())
    observed = json.loads((work / 'results/cases.json').read_text())
    if observed != recorded:
        raise SystemExit('Case reports differ. Check SQLite version and numeric handling.')
    print('Case reports match the archived results.')
PY
```

The original environment used CPython 3.12.16 and SQLite 3.53.1 on Linux. Execution time may vary. The wrapper above is provided for reproduction. The recorded study used the archived harness and input files directly.
