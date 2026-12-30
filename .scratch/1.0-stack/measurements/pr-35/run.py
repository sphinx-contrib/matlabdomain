"""Build each site and variant of a jobs file once; print one JSON line each.

Run as ``python run.py <checkout> <jobs file> [<limit in s>]``, beside the
``sites`` folder that ``setup.py`` wrote. ``PAR`` builds run at a time
(default 4), each with ``-j`` of ``SPHINX_JOBS`` (default 1; ``auto`` for one
process for each core, which Sphinx uses only where it can fork).
"""

import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
SITES = HERE / "sites"
OUT = HERE / "out"
CHECKOUT = sys.argv[1]
JOBS = [line.split() for line in Path(sys.argv[2]).read_text().splitlines() if line]
LIMIT = int(sys.argv[3]) if sys.argv[3:] else 1800
SPHINX_JOBS = os.environ.get("SPHINX_JOBS", "1")

SHIBUYA = (
    'html_theme = "shibuya"\n'
    'html_theme_options = {"toctree_collapse": True, "toctree_maxdepth": 8}\n'
)
STDLIB = (
    'html_theme = "alabaster"\n'
    'html_sidebars = {"**": ["localtoc.html", "relations.html",'
    ' "sourcelink.html", "searchbox.html"]}\n'
)
NOTOC = "toc_object_entries = False\n"
INHERITED = "matlab_inherited_members = True\n"
VARIANTS = {
    "furo": 'html_theme = "furo"\n',
    "furo-notoc": 'html_theme = "furo"\n' + NOTOC,
    "furo-inherited": 'html_theme = "furo"\n' + INHERITED,
    "shibuya": SHIBUYA,
    "shibuya-notoc": SHIBUYA + NOTOC,
    "shibuya-inherited": SHIBUYA + INHERITED,
    "shibuya-default": 'html_theme = "shibuya"\n',
    "shibuya-d2": (
        'html_theme = "shibuya"\nhtml_theme_options = {"toctree_maxdepth": 2}\n'
    ),
    "stdlib": STDLIB,
    "stdlib-notoc": STDLIB + NOTOC,
}


def build(job):
    """Build one site with one variant and print its line."""
    site, variant = job
    out = OUT / f"{site}--{variant}"
    shutil.rmtree(out, ignore_errors=True)
    env = dict(os.environ, EXTRA_CONF=VARIANTS[variant])
    command = ["uv", "run", "--with", "shibuya", "python", "-m", "sphinx"]
    command += [
        "-M",
        "html",
        str(SITES / site),
        str(out),
        "-j",
        SPHINX_JOBS,
        "-q",
        "-E",
    ]
    load = os.getloadavg()[0] if hasattr(os, "getloadavg") else None
    start = time.perf_counter()
    try:
        proc = subprocess.run(
            command, cwd=CHECKOUT, env=env, capture_output=True, timeout=LIMIT
        )
        rc, done = proc.returncode, True
    except subprocess.TimeoutExpired:
        rc, done = None, False
    wall = time.perf_counter() - start
    files = [path for path in (out / "html").rglob("*") if path.is_file()]
    row = {
        "site": site,
        "variant": variant,
        "jobs": SPHINX_JOBS,
        "load": load,
        "wall_s": round(wall, 1),
        "done": done,
        "rc": rc,
        "html_files": sum(path.suffix == ".html" for path in files),
        "html_mb": round(sum(path.stat().st_size for path in files) / 1e6, 1),
    }
    print(json.dumps(row), flush=True)
    shutil.rmtree(out / "doctrees", ignore_errors=True)


with ThreadPoolExecutor(int(os.environ.get("PAR", "4"))) as pool:
    list(pool.map(build, JOBS))
