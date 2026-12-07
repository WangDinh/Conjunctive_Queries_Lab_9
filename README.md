# COMP5330 · Week 9 Lab — Conjunctive Queries

Hands-on lab for Week 9, following *Database Theory* (Arenas, Barceló, Libkin, Martens, Pieris; open access at
<https://github.com/pdm-book/community>), ch. 12–20.
You implement CQ evaluation, containment, minimisation, GYO and Yannakakis's algorithm in
a few lines each, and measure them. About 90 minutes of work.

## Setup (2 minutes, nothing to install)

You need **Python 3.9 or newer** (it includes SQLite) and Jupyter: JupyterLab, VS Code or
Google Colab all work.

1. Download this folder (zip or `git clone`) and unzip it.
2. Open `lab9_conjunctive_queries.ipynb` **from inside this folder**, so that `cqlab/` and `data/` sit next to it.
3. Run the first code cell. It should print a small flight database.

**Google Colab:** upload the zip, then run this in a first cell:
```
!unzip -q <the-zip-name>.zip && %cd <the-folder-name>
```

## What is here

| | |
|---|---|
| `lab9_conjunctive_queries.ipynb` | the lab: **this is the only file you edit and submit** |
| `cqlab/` | support code that the notebook imports (parser, data, checks, benchmarks). Read it, don't edit it |
| `data/` | the two flight databases |

## Submit

1. In the notebook, run **Kernel → Restart & Run All**, and check that every check cell prints `OK`.
2. Save with outputs.
3. Rename the file to `Lab9_<FullName>_<StudentID>.ipynb`, e.g. `Lab9_NguyenVanAn_V202312345.ipynb`.
4. Upload **only that notebook** to Canvas.

## Stuck?

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: cqlab` | The notebook is not inside the lab folder. Open it from the folder (in Colab, `%cd` into it) |
| A query returns far too many rows | A lowercase word is a **variable**. Quote lowercase constants: `Profession(x,'actor')` |
| Part 4 is slow (old laptop) | Use `bench.join_plans(full_reducer, build_blowup(100, 10))`, as the cell comment says |
| `MATERIALIZED` syntax error in SQLite | Your Python's SQLite is older than 3.35. Use Colab, or a newer Python |
