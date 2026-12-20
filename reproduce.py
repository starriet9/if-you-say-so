"""Recompute the published tables from the saved answers and compare them with the committed files.

    python3 reproduce.py            # about a minute; prints one line per table
    python3 reproduce.py --show     # also prints the recomputed tables

No model calls, no network, standard library only (Python 3.10 or later). The analysis code is the
code as used (`code/`, `premise/code/`, `fix/v16/code/`). It was written inside the private service
repository, so it imports `slow24.assistant.eval.*` and expects its files side by side; this script
supplies those module names from `code/` and lays the files out in a temporary folder. Nothing in
the repository is changed.

What it recomputes:
  1. the decision table of the main run                    -> tables/decision.md
  2. the re-evaluation after the search fix (2026-11-24)   -> fix/tables/*.md
  3. the change of 2026-12-10 (v1.6)                       -> fix/v16/code/analysis.txt
  4. the four-condition ablation                           -> premise/code/analysis.txt
  5. hearsay against given (code/frame_difference.py), printed with --show; it has no committed table
"""
from __future__ import annotations

import contextlib
import gzip
import importlib.util
import io
import shutil
import subprocess
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _service_names() -> dict:
    """`slow24.assistant.eval.{compare,decide,before_after}` -> the files in code/."""
    for pkg in ("slow24", "slow24.assistant", "slow24.assistant.eval"):
        m = types.ModuleType(pkg)
        m.__path__ = []
        sys.modules[pkg] = m
    mods = {}
    for name in ("compare", "decide", "before_after"):
        mods[name] = _module(f"slow24.assistant.eval.{name}", ROOT / "code" / f"{name}.py")
        setattr(sys.modules["slow24.assistant.eval"], name, mods[name])
    return mods


def _run(main, argv: list[str] | None = None) -> str:
    """Call a script's main() and return what it wrote. With argv: main(argv, out=...) (decide.py and
    before_after.py take both); without: main() and whatever it prints."""
    out = io.StringIO()
    if argv is not None:
        code = main(argv, out=out)
        if code:
            raise SystemExit(f"{main.__module__}: exit {code}")
        return out.getvalue()
    old, sys.argv = sys.argv, ["x"]
    try:
        with contextlib.redirect_stdout(out):
            main()
    finally:
        sys.argv = old
    return out.getvalue()


def _unzip(src: Path, dst: Path) -> None:
    """The comparison code reads plain .json; the repository keeps .json.gz."""
    dst.mkdir(parents=True, exist_ok=True)
    for f in sorted(src.glob("*.json.gz")):
        with gzip.open(f, "rb") as a, open(dst / f.name[:-3], "wb") as b:
            shutil.copyfileobj(a, b)


def _beside(script: Path, work: Path, **links: Path):
    """Copy a script into `work` and link the folders it expects next to it; return it as a module."""
    work.mkdir(parents=True, exist_ok=True)
    shutil.copy(script, work / script.name)
    for name, target in links.items():
        (work / name).symlink_to(target, target_is_directory=target.is_dir())
    return _module(f"reproduce_{work.name}", work / script.name)


def main() -> int:
    show = "--show" in sys.argv[1:]
    mods = _service_names()
    results: list[tuple[str, str, str]] = []            # (what, committed file, recomputed text)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        _unzip(ROOT / "results", tmp / "main")
        _unzip(ROOT / "fix" / "results", tmp / "fix")
        m, f = tmp / "main", tmp / "fix"

        runs = [f"{label}={m}/on_{r}_{label}.json" for label in ("haiku", "luna") for r in ("r1", "r2")]
        results.append(("main run, decision table", "tables/decision.md", _run(mods["decide"].main, runs)))

        for model in ("haiku", "luna"):
            fresh = [f"before={f}/fresh_old_{model}.json", f"after={f}/fresh_new_{model}.json", "--model", model]
            results.append((f"search fix, 128 fresh misspelled names, {model}", f"fix/tables/fresh_{model}.md",
                            _run(mods["before_after"].main, fresh)))
            again = [f"before={m}/on_{r}_{model}.json" for r in ("r1", "r2")] + \
                    [f"after={f}/main_new_{r}_{model}.json" for r in ("r1", "r2")] + ["--model", model]
            results.append((f"search fix, the main run's questions again, {model}", f"fix/tables/main_{model}.md",
                            _run(mods["before_after"].main, again)))

        v16 = _beside(ROOT / "fix/v16/code/analyse.py", tmp / "v16", results=ROOT / "fix/v16/results")
        text = _run(v16.tables)                          # analysis.txt: the tables, then the four --flips lists
        for model, which in (("luna", "held"), ("luna", "fp"), ("haiku", "held"), ("haiku", "fp")):
            text += f"\n## --flips {model} {which}\n" + _run(lambda: v16.flips(model, which))
        results.append(("change of 2026-12-10 (v1.6)", "fix/v16/code/analysis.txt", text))

        premise = _beside(ROOT / "premise/code/analyse.py", tmp / "premise", results=ROOT / "premise/results",
                          labels=ROOT / "premise/labels", **{"noted_ids.txt": ROOT / "premise/code/noted_ids.txt"})
        results.append(("ablation, four conditions", "premise/code/analysis.txt",
                        _run(lambda: premise.main([]))))

    frames = subprocess.run([sys.executable, str(ROOT / "code/frame_difference.py")], cwd=ROOT,
                            capture_output=True, text=True, check=True).stdout

    bad = 0
    for what, path, text in results:
        same = text.strip() == (ROOT / path).read_text(encoding="utf-8").strip()
        bad += not same
        print(f"{'same     ' if same else 'DIFFERENT'}  {what:55s} {path}")
        if show:
            print(text)
    print(f"printed    {'hearsay against given (no committed table)':55s} code/frame_difference.py")
    if show:
        print(frames)
    print("\nAll recomputed tables equal the committed files." if not bad else f"\n{bad} table(s) differ.")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
