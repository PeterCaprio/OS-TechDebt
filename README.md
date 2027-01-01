# OS-TechDebt

Maps where recorded human attention is, and is not, in open source code, and how
that changed as AI coding tools arrived. The first project is Node.js.

- **Results:** [results/node-pilot.md](results/node-pilot.md)
- **Map:** download `results/node-map.html` and open it in a browser. It works offline.
- **Design and rules:** [docs/superpowers/specs](docs/superpowers/specs/2027-01-01-node-attention-map-design.md)

## Rebuild it

Needs Python 3.11 or newer and git. Cloning Node takes about 1.5 GB.

```bash
git clone --bare --single-branch https://github.com/nodejs/node data/node.git
```

```bash
python3 -m attention.collect data/node.git data/node.sqlite
```

```bash
python3 -m attention.page data/node.sqlite results/node-map.html
```

```bash
python3 -m attention.report data/node.sqlite results
```

`data/` holds names and email addresses from git history and is git-ignored. Keep it
out of commits. Thresholds are in `attention/settings.py`.

## Tests

Needs pytest, and Node.js with Playwright for the page tests.

```bash
python3 -m pytest
```
