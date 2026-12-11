# Vexadyne SysView — fork notice

**Vexadyne SysView** is a modified version of
[TRCC Linux](https://github.com/Lexonight1/thermalright-trcc-linux) by
Lexonight1 and the TRCC Linux Contributors.

Forked **2026-09-08** from upstream commit `d1cd30db`.

This is an unofficial fork. It is **not** affiliated with, endorsed by, or
supported by the upstream project, nor by Thermalright. Please do not file bugs
about Vexadyne SysView on the upstream issue tracker — report them here instead.

## License

Vexadyne SysView is licensed **GPL-3.0-or-later**, the same as upstream, and
that cannot change. Under GPL-3.0 §5 this fork:

- keeps upstream's copyright notices and `LICENSE` intact
- carries this notice stating the work is modified, and the date
- ships under the same licence, with source available to anyone who receives it

Upstream's copyright is retained in full. Modifications in this fork are
copyright their respective authors and released under the same terms.

## Relationship to upstream

The Python package is still named `trcc`, and the `trcc` command still works.
That is deliberate: renaming the module tree would conflict with every upstream
merge, and upstream is actively developed. The distribution and the primary
command are ours; the internals track upstream so improvements keep flowing in.

    git fetch upstream
    git merge upstream/main        # or: git rebase upstream/main

## Changes from upstream

<!-- Keep this list current — GPL §5(a) wants modifications identified. -->

- Renamed the distribution to `vexadyne-sysview`; added `sysview` and
  `sysview-gui` entry points alongside the retained `trcc` ones.
- Added `__product__` to `src/trcc/__version__.py` as the single source of the
  fork's display name; `--version` and `version` now report it.
- `.github/workflows/release.yml`: package the new binaries, and track the
  renamed `vexadyne_sysview-*.dist-info` directory.
- `tests/test_packaging_entrypoints.py`: the packaged-binary regexes were
  hardcoded to a `trcc` prefix, so any fork-named script read as "not packaged".
  Now driven by `_BIN_PREFIXES`.
- Regenerated `doc/REFERENCE_CLI.md` and `man/man1/trcc.1`.
- Power bar: a thin CPU · GPU · iGPU wattage strip along the bottom of every
  LCD frame and the System Info view — numbered watts, filled 0-100% of each
  part's rated max, green/yellow/red at 60%/85% (`POWER_BAR_*` in
  `core/models.py`, `DisplayService._draw_power_bar`, `PowerBarStrip`).
  Adds a `gpu:igpu:power` sensor alias and an hwmon `power1_input` fallback.
- _(features to come)_

### Test baseline

`pytest tests/ -q` → **4121 passed, 6 failed, 59 skipped, 32 errors**.

Those 6 failures and 32 errors are **pre-existing on clean upstream** — verified
by stashing this fork's changes and re-running. Do not chase them as fork
regressions:

- `test_desktop_entry.py::test_not_installed_on_a_clean_home`
- `test_docs_ports_consistency.py` (3 tests)
- `test_gui_panels.py::test_offscreen_qpa_is_set`
- `test_ui_surfaces_smoke.py::test_api_lists_and_connects_device`
- the 32 errors are an `anyio.abc.BlockingPortal` DeprecationWarning promoted to
  an error by `filterwarnings = ["error", …]`, from a newer anyio than upstream
  pins

Upstream's pytest config also needs `pytest-xdist` and `pytest-timeout`, which
the `[dev]` extra does not declare — install them or the suite refuses to start.
