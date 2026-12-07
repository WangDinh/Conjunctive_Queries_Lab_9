"""Measurement cells for Parts 2 and 4. They call YOUR functions, passed in as arguments."""
import random
import sqlite3
import time

from .core import Database, left_deep_join, parse_cq
from .data import FLIGHTS, K3, build_blowup


def timed(f, *a):
    t = time.perf_counter()
    r = f(*a)
    return r, time.perf_counter() - t


def _row(cols, widths):
    return " ".join(f"{c:>{w}}" for c, w in zip(cols, widths))


# =========================================================================== Part 2a
def complexity(three_col_cq, is_answer, evaluate, limit=3.0):
    """Series A: database fixed (K3), query grows  -> combined complexity.
       Series B: query fixed (triangle), database grows -> data complexity.
    Each series stops once a single run takes more than `limit` seconds."""
    print("Series A -- COMBINED complexity: database fixed (K3), query grows")
    print("  G_n = a path on n vertices + a disjoint K4  (never 3-colourable)")
    print(_row(("n", "atoms", "seconds", "x prev"), (4, 6, 9, 7)))
    prev = None
    for n in range(2, 21, 2):
        E = [(f"p{i}", f"p{i + 1}") for i in range(n - 1)]
        E += [(f"k{i}", f"k{j}") for i in range(4) for j in range(i + 1, 4)]
        q = three_col_cq(E)
        ans, dt = timed(is_answer, q, K3, ())
        assert ans is False, "G_n contains a K4, so it is never 3-colourable"
        print(_row((n, len(q.body), f"{dt:.3f}", f"{dt / prev:.1f}" if prev else "-"), (4, 6, 9, 7)))
        prev = dt
        if dt > limit:
            break

    print("\nSeries B -- DATA complexity: query fixed (triangle), database grows")
    tri = parse_cq("Q(x,y,z) :- E(x,y), E(y,z), E(z,x)")
    print(_row(("facts", "answers", "seconds", "x prev"), (7, 8, 9, 7)))
    prev = None
    for m in (100, 200, 400, 800, 1600, 3200):
        r = random.Random(m)
        D = Database({"E": [(str(r.randrange(m // 4)), str(r.randrange(m // 4))) for _ in range(m)]})
        ans, dt = timed(evaluate, tri, D)
        print(_row((D.size(), len(ans), f"{dt:.3f}", f"{dt / prev:.1f}" if prev else "-"), (7, 8, 9, 7)))
        prev = dt
        if dt > limit:
            break


def bag_semantics_demo():
    """Optional 2c: SQLite runs a redundant self-join; compare DISTINCT (set) with bag results."""
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE Flight(origin, destination, airline)")
    con.executemany("INSERT INTO Flight VALUES (?,?,?)", FLIGHTS["Flight"])
    redundant = "SELECT {d} f1.airline FROM Flight f1, Flight f2 WHERE f1.origin = f2.origin"
    core = "SELECT {d} f1.airline FROM Flight f1"
    for name, s in (("redundant  Q(a) :- Flight(o,d,a), Flight(o,d2,a2)", redundant),
                    ("core       Q(a) :- Flight(o,d,a)", core)):
        plan = [r[-1] for r in con.execute("EXPLAIN QUERY PLAN " + s.format(d="DISTINCT"))]
        print(name)
        print("    plan:", plan)
        print("    rows with DISTINCT:", len(con.execute(s.format(d="DISTINCT")).fetchall()),
              "   rows without (bag):", len(con.execute(s.format(d="")).fetchall()))


# =========================================================================== Part 4
PATH_Q = "Q(a,d) :- R(a,b), S(b,c), T(c,d)"
PLAIN_SQL = "SELECT DISTINCT R.a, T.d FROM R, S, T WHERE R.b = S.b AND S.c = T.c"

def join_plans(full_reducer, D=None):
    """Compare both left-deep join orders with 'full reducer, then join' on the blow-up data.
    full_reducer(q, D) -> {atom index: Rel}. Returns the database used."""
    D = D or build_blowup()
    q = parse_cq(PATH_Q)
    print(f"Q = {q}")
    print(f"||D|| = {D.size():,} facts  (R={len(D['R']):,}  S={len(D['S']):,}  T={len(D['T']):,})\n")
    W = (38, 17, 8, 8)
    print(_row(("plan", "max intermediate", "answers", "seconds"), W))
    naive = None
    for name, order in (("(R join S) join T", [0, 1, 2]), ("(T join S) join R", [2, 1, 0])):
        (ans, sizes), dt = timed(left_deep_join, q, D, order)
        naive = ans
        print(_row((name, f"{max(sizes):,}", len(ans), f"{dt:.2f}"), W))
    red, dt_red = timed(full_reducer, q, D)
    reduced = Database({q.body[i].rel: r.rows for i, r in red.items()})
    (ans, sizes), dt = timed(left_deep_join, q, reduced, [0, 1, 2])
    print(_row(("full reducer, then (R join S) join T", f"{max(sizes):,}", len(ans), f"{dt + dt_red:.2f}"), W))
    print(f"\n  the full reducer kept {sum(len(r) for r in red.values()):,} of {D.size():,} facts;"
          f" same answers as the naive plans: {ans == naive}")
    return D


def sqlite_compare(D, reduced_sql):
    """Load the blow-up data into SQLite; run the plain join and YOUR semijoin-reduced SQL."""
    print("SQLite", sqlite3.sqlite_version)
    con = sqlite3.connect(":memory:")
    for t, cols in (("R", "a,b"), ("S", "b,c"), ("T", "c,d")):
        con.execute(f"CREATE TABLE {t}({cols})")
        con.executemany(f"INSERT INTO {t} VALUES (?,?)", D[t])
    con.execute("ANALYZE")
    ref = None
    for name, s in (("plain join", PLAIN_SQL), ("your semijoin-reduced SQL", reduced_sql)):
        print(f"\n{name}:")
        for row in con.execute("EXPLAIN QUERY PLAN " + s):
            print("     ", row[-1])
        best = min(timed(lambda: con.execute(s).fetchall())[1] for _ in range(3))
        rows = set(con.execute(s).fetchall())
        ref = ref or rows
        print(f"  -> {len(rows)} rows, best of 3: {best:.3f} s" + ("" if rows == ref else "  ** DIFFERENT ANSWER **"))
