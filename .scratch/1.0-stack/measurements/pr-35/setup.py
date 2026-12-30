"""Write a docs folder for fieldtrip and mtex, with the conf.py of the gauntlet.

Run as ``python setup.py <gauntlet folder> <sites folder> <repos folder>``.
"""

import shutil
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import gauntlet

OUT = Path(sys.argv[2])
EXTRA = "import os\nexec(os.environ.get('EXTRA_CONF', ''))\n"

for name in ("fieldtrip", "mtex"):
    root = Path(sys.argv[3]).resolve() / name
    for group in ("namespace", "folder"):
        for separate in (False, True):
            docs = OUT / f"{name}-{group}-{'sep' if separate else 'one'}"
            shutil.rmtree(docs, ignore_errors=True)
            docs.mkdir(parents=True)
            conf = gauntlet.conf_text(root).replace(
                'matlab_apidoc_output_dir = "."', 'matlab_apidoc_output_dir = "api"'
            )
            conf += (
                f'matlab_apidoc_group = "{group}"\n'
                f"matlab_apidoc_separate = {separate}\n"
                f'project = "{name}"\n'
            )
            (docs / "conf.py").write_text(conf + EXTRA)
            title = f"{name}\n{'=' * len(name)}\n"
            (docs / "index.rst").write_text(f"{title}\n.. toctree::\n\n   api/index\n")
