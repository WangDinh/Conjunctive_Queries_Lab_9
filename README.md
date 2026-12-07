# COMP5330 · Week 9 Lab — Conjunctive Queries

Conjunctive queries (CQs) are the `SELECT … FROM … WHERE … AND …` core of SQL: joins,
selections and projections, and nothing else. Database theory says three surprising
things about them:

1. **Evaluating a CQ is pattern matching.** The answers come from *homomorphisms* that map the query into the database.
2. **Evaluation is NP-complete in general, yet questions about queries are decidable.** You can test whether one CQ always returns a subset of another (containment), and you can strip out redundant joins (minimisation).
3. **Tree-shaped ("acyclic") CQs can be evaluated fast.** Yannakakis's algorithm avoids the huge intermediate results that ordinary join plans can produce.

In this lab you **implement each of these results in a few lines of Python and measure
them**, ending on a real database system (SQLite). About **90 minutes**.

Reference: *Database Theory* by Arenas, Barceló, Libkin, Martens and Pieris (DBT),
ch. 12–20, open access at <https://github.com/pdm-book/community>.

## Get started

You need **Python 3.9+** (it ships with SQLite) and **Jupyter**: JupyterLab, Jupyter Notebook, or VS Code with the Jupyter extension. Nothing else to install.

```bash
git clone https://github.com/WangDinh/Conjunctive_Queries_Lab_9.git
cd Conjunctive_Queries_Lab_9
jupyter lab lab9_conjunctive_queries.ipynb
```

Run the first code cell. It should print a small flight database.

## What you will learn

By the end of the lab you can:

- evaluate a CQ as a homomorphism search, and prove that some natural queries are *not* CQs;
- connect the NP-completeness of CQ evaluation to running times you measure yourself, and tell *combined* complexity apart from *data* complexity;
- decide containment and equivalence of CQs with the Homomorphism Theorem, and minimise a CQ to its *core*;
- recognise acyclic CQs with the GYO algorithm and build a *join tree*;
- implement Yannakakis's algorithm, explain why it beats every ordinary join plan on a bad instance, and apply the same idea in SQL.

## The lab at a glance

All examples use a flight database with two relations: `Flight(origin, destination, airline)` and `Airport(code, city)`.

| Part | Topic | DBT | Time |
|---|---|---|---|
| 1 | Semantics: CQ evaluation as pattern matching | ch. 12–13 | 20 min |
| 2 | Complexity and static analysis | ch. 14–16 | 30 min |
| 3 | Acyclicity: GYO and join trees | ch. 18 | 15 min |
| 4 | Yannakakis's algorithm, in Python and in SQLite | ch. 19–20 | 25 min |
| — | Extension (optional): full answers with Yannakakis | ch. 20 | take-home |

### Part 1 · Semantics (20 min)
- **1a.** Write two CQs in rule syntax, e.g. `Q(z) :- Airport(x,London), Airport(y,Glasgow), Flight(x,y,z)`.
- **1b.** Implement `homomorphisms`, a backtracking search for all ways to map the query into the database. Build `evaluate` and `is_answer` on top of it.
- **1c.** Build small counterexample databases proving that *"airports with no outgoing flight"* and *"an airport in London **or** Glasgow"* are not CQs.
- **Question 1:** your Edinburgh query also returns Edinburgh itself. Can any CQ exclude it?

### Part 2 · Complexity and static analysis (30 min)
- **2a.** Turn graph 3-colouring into a CQ (`three_col_cq`). This is why CQ evaluation is NP-hard. A benchmark then runs **your** evaluator two ways: time explodes as the *query* grows, but grows only polynomially as the *database* grows.
- **2b.** Implement `canonical_db`, `contained` and `equivalent` using the Homomorphism Theorem.
- **2c.** Implement `minimize`, which deletes redundant atoms until the *core* remains.
- **2d.** See whether SQLite removes a redundant join, and why set vs bag semantics matters.
- **Questions 2, 2b, 2c:** interpret your measurements; find a homomorphism by hand; explain the optimiser's behaviour.

### Part 3 · Acyclicity (15 min)
- Implement `hypergraph` and `join_tree`: the **GYO** reduction, recording a join tree as it goes.
- Your code classifies eight queries as acyclic or cyclic. A checker verifies every join tree it builds.
- **Question 3:** why does *adding* an atom make a cyclic query acyclic?

### Part 4 · Yannakakis's algorithm (25 min)
- Implement `semijoin`, `yannakakis_boolean` and `full_reducer`.
- Run them on a generated database where **every** join order builds a ~1.8-million-row intermediate result, while the answer has only ~2,000 rows. Watch the semijoins remove the junk first.
- Rewrite the query in **SQL** so that SQLite performs the same reduction, then compare the running times.
- **Question 4:** explain the gap, and why the trick fails on cyclic queries.

### Extension (optional)
Implement `yannakakis_answers`, which computes all answers, not just yes/no, and compare it with an ordinary join plan.

## How the notebook works

| You see | What to do |
|---|---|
| `# TODO` cell | Write your code here. These are the only cells you edit |
| `checks.…(...)` cell | Run it right after your code. It prints `OK` or says exactly what is wrong. Checks give feedback; they are not the grade |
| **Hint 1 / Hint 2** (folded) | Open only if stuck. Hint 1 gives the idea, Hint 2 a skeleton. Neither contains the full solution |
| *Your answer* cell | Short written answers: **6 questions**, using your own measurements |
| `bench.…(...)` cell | Measurement code, given. Just run it and read the table |

> ⚠️ **Syntax rule.** A **lowercase** identifier is a **variable**; anything else is a constant.
> `Airport(x,London)`: `x` is a variable, `London` a constant. Quote lowercase constants: `Profession(x,'actor')`.

The notebook imports helper code from `cqlab/`. You never edit it, but you are welcome to read it:

| File | Contents |
|---|---|
| `cqlab/core.py` | the CQ parser, `Database`, relations, joins |
| `cqlab/data.py` | the flight databases and the Part 4 data generator |
| `cqlab/trees.py` | join-tree helpers used in Part 4 |
| `cqlab/checks.py`, `cqlab/bench.py` | the check cells and the measurement cells |
| `data/` | `small.facts` (4 flights) and `flights.facts` (56 flights, 17 airports) |

## Submit

1. **Kernel → Restart & Run All**, and confirm that every check cell prints `OK`.
2. Save the notebook **with its outputs**.
3. Rename it to `Lab9_<FullName>_<StudentID>.ipynb`, e.g. `Lab9_NguyenVanAn_V202312345.ipynb`.
4. Upload **only that notebook** to Canvas.

Unfinished work and the written answers can be completed at home before the deadline on Canvas.

## Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: cqlab` | Start Jupyter from inside the cloned folder (`cd Conjunctive_Queries_Lab_9` first) |
| A query returns far too many rows | A lowercase word is a variable. Quote lowercase constants: `'actor'` |
| Part 4 is slow on an old laptop | Use `bench.join_plans(full_reducer, build_blowup(100, 10))`, as the cell comment says |
| SQLite error near `MATERIALIZED` | Your Python's SQLite is older than 3.35: upgrade Python |
| Want to start over | `git checkout lab9_conjunctive_queries.ipynb` restores the original notebook. **This discards all your work**, so save a copy first |
