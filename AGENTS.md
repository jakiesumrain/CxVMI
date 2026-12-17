# CxVMI

- Use Python 3.13 or later with `uv`. Run commands from the repository root.
- Keep the physics in `cxvmi/simulation.py`. The CLI and browser share this model.
- Use mm, ns, and eV internally. Express field strength in V/mm.
- Add a regression test for each physics fix. Update `VALIDATION.md` and the simulation guide when assumptions or scoring rules change.
- Run `uv run --locked python -m unittest discover -s tests` before committing.
- For viewer changes, run `uv run --locked python -m cxvmi serve` and check both beam stops.
