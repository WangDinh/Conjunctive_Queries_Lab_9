"""Self-checks called from the notebook. Each prints what it tested and ends with OK,
or stops with an AssertionError that says what went wrong. These are for feedback, not grading.

The reference used for comparison is core.left_deep_join (join every atom, then project):
slow but obviously correct.
"""
import random
import sqlite3

from .core import CQ, Database, Rel, Var, direct_product, is_var, left_deep_join, parse_cq
from .data import FLIGHTS, K3, LECTURE, build_blowup

P = parse_cq


def _ref(q, D):
    return left_deep_join(q, D)[0]


def _ok():
    print("OK")


# =========================================================================== Part 1
def part1(QUERIES, homomorphisms, evaluate, is_answer):
    cases = [
        ("Q(z) :- Airport(x,London), Airport(y,Glasgow), Flight(x,y,z)", LECTURE, "lecture example"),
        ("Q(x) :- Flight(x,x,a)", FLIGHTS, "variable repeated inside an atom"),
        ("Q :- Flight(x,y,BA), Airport(y,Edinburgh)", FLIGHTS, "Boolean, true"),
        ("Q :- Flight(x,y,BA), Airport(y,Hanoi)", FLIGHTS, "Boolean, false"),
        ("Q(x,y) :- Airport(x,Glasgow), Airport(y,Larnaca)", FLIGHTS, "atoms sharing no variable"),
        ("Q(c,d) :- Airport(x,c), Airport(y,d), Flight(x,y,VN)", FLIGHTS, "constant in the middle"),
    ]
    for s, D, what in cases:
        got, exp = evaluate(P(s), D), _ref(P(s), D)
        assert got == exp, f"evaluate() wrong ({what}): {s}\n  got {sorted(got)[:4]}..., expected {sorted(exp)[:4]}..."
    n = len(list(homomorphisms(P("Q :- Flight(x,y,a)").body, FLIGHTS)))
    assert n == len(FLIGHTS["Flight"]), f"homomorphisms() yielded {n} matches, expected one per flight"
    fixed = list(homomorphisms(P("Q :- Flight(x,y,a)").body, FLIGHTS, {Var("a"): "VJ"}))
    assert len(fixed) == sum(1 for f in FLIGHTS["Flight"] if f[2] == "VJ"), "the `fixed` argument is ignored"
    q = P("Q(x,x) :- Airport(x,London)")
    assert is_answer(q, FLIGHTS, ("LHR", "LHR")), "is_answer(Q(x,x), (LHR,LHR)) should be True"
    assert not is_answer(q, FLIGHTS, ("LHR", "LGW")), "is_answer(Q(x,x), (LHR,LGW)) must be False"
    expect = {"Q1": 3, "Q2": 11}
    for k, s in QUERIES.items():
        assert s.strip() != "TODO", f"{k} is still TODO"
        q = P(s)
        res = sorted(evaluate(q, FLIGHTS))
        assert res == sorted(_ref(q, FLIGHTS)), f"{k}: evaluate() disagrees with the reference"
        assert len(res) == expect[k], f"{k}: {len(res)} answers on FLIGHTS, expected {expect[k]} -- check the query"
        print(k, res)
    _ok()


def part1c(not_a_cq_monotone, not_a_cq_product):
    N = lambda d: {(x,) for (x, _) in d["Airport"]} - {(o,) for (o, _, _) in d["Flight"]}  # noqa: E731
    U = lambda d: any(c in ("London", "Glasgow") for (_, c) in d["Airport"])  # noqa: E731
    D, D2 = not_a_cq_monotone()
    assert D.issubset(D2), "D must be a subset of D2"
    assert not N(D) <= N(D2), f"N(D)={N(D)} is a subset of N(D2)={N(D2)}: that is not a violation"
    print(f"  N(D) = {N(D)},  N(D2) = {N(D2)}")
    D1, D2 = not_a_cq_product()
    prod = direct_product(D1, D2)
    assert U(D1) and U(D2), "U must be true on both D1 and D2"
    assert not U(prod), f"U is still true on the product {prod}"
    print(f"  D1 (x) D2 = {prod}")
    _ok()


# =========================================================================== Part 2
_K4 = [(i, j) for i in range(4) for j in range(i + 1, 4)]
_C5 = [(i, (i + 1) % 5) for i in range(5)]
_W5 = _C5 + [("hub", i) for i in range(5)]
_PET = _C5 + [(i, i + 5) for i in range(5)] + [(5 + i, 5 + (i + 2) % 5) for i in range(5)]


def part2a(three_col_cq, is_answer):
    for name, E, exp in (("K4", _K4, False), ("C5", _C5, True), ("odd wheel W5", _W5, False),
                         ("Petersen", _PET, True)):
        q = three_col_cq(E)
        assert isinstance(q, CQ) and q.is_boolean, "three_col_cq must return a Boolean CQ"
        assert len(set(q.body)) == len(E), "one atom per edge"
        got = is_answer(q, K3, ())
        print(f"  {name:13s} 3-colourable: {got}")
        assert got == exp, f"{name}: expected {exp}"
    _ok()


def part2b(canonical_db, contained, equivalent):
    q1, q2 = P("Q1(x,y) :- R(x,z), S(z,z), R(z,y)"), P("Q2(a,b) :- R(a,c), S(c,d), R(d,b)")
    D, h = canonical_db(q1)
    print("  D[Q1] =", D, " head ->", h)
    assert D.size() == 3 and len(set(h)) == 2, "canonical_db: one fact per atom, distinct frozen head"
    assert contained(q1, q2) and not contained(q2, q1), "Lecture 24 example: Q1 is strictly inside Q2"
    la = P("Q(y1) :- Person(x1,y1,z1), Profession(x1,'actor'), City(z1,'Los Angeles','United States')")
    pr = P("Q(y2) :- Person(x2,y2,z2), Profession(x2,w2)")
    assert contained(la, pr) and not contained(pr, la), "DBT Example 15.2"
    assert contained(P("Q(x) :- E(x,x)"), P("Q(x) :- E(x,y), E(y,z), E(z,x)")), "a self-loop contains a triangle"
    assert not contained(P("Q(x) :- E(x,y)"), P("Q(x,y) :- E(x,y)")), "different arities are never contained"
    assert equivalent(P("Q(y) :- Person(x,y,z), Profession(x,'actor'), Profession(x,w)"),
                      P("Q(y) :- Person(x,y,z), Profession(x,'actor')")), "DBT Example 15.1"
    _ok()


def part2c(minimize, equivalent):
    slide = P("Q(x) :- R(x,y), R(x,'b'), R('a','b'), R(u,'c'), R(u,v), S('a','c','d')")
    core = minimize(slide)
    print("  core of the Lecture 24 example:", core)
    assert len(core) == 4, f"core should have 4 atoms, got {len(core)}"
    assert set(core.body) <= set(slide.body) and core.head == slide.head, "only delete atoms; keep the head"
    assert equivalent(core, slide)
    assert len(minimize(P("Q :- E(x,y), E(y,z), E(z,x), E(u,u)"))) == 1
    assert len(minimize(P("Q(x) :- E(x,y), E(y,z), E(z,w)"))) == 3, "already minimal: nothing to delete"
    _ok()


# =========================================================================== Part 3
def valid_join_tree(q, tree):
    assert tree is not None and set(tree) == set(range(len(q.body))), "the tree must cover every atom index"
    assert sum(p is None for p in tree.values()) == 1, "exactly one root"
    adj = {i: set() for i in tree}
    for i, p in tree.items():
        if p is not None:
            adj[i].add(p)
            adj[p].add(i)
    for v in q.vars():
        nodes = {i for i, a in enumerate(q.body) if v in a.vars()}
        seen, todo = set(), [min(nodes)]
        while todo:
            n = todo.pop()
            seen.add(n)
            todo += [k for k in adj[n] if k in nodes and k not in seen]
        assert seen == nodes, f"atoms containing {v} are not connected in your tree {tree}"


ACYCLICITY_CASES = [
    ("slide: cyclic",       "Q :- R(x,y,z), R(z,u,v), R(v,w,x)", False),
    ("slide: + S(x,z,v)",   "Q :- R(x,y,z), R(z,u,v), R(v,w,x), S(x,z,v)", True),
    ("DBT 18.5 q1",         "Q(x,y) :- R(x,y,z), T(y,z), S(y,w,w2), T(z,z2)", True),
    ("DBT 18.5 q3",         "Q(x,y) :- R(x,y,z), T(y,z), S(y,w,w2), T(z,z2), T(z,w)", False),
    ("Yannakakis slide",    "Q :- R1(x1,x2,x3), R2(x2,x3), R3(x2,x6), R4(x3), R5(x2,x4,x3)", True),
    ("triangle",            "Q :- E(x,y), E(y,z), E(z,x)", False),
    ("path (Part 4)",       "Q(a,d) :- R(a,b), S(b,c), T(c,d)", True),
    ("disconnected",        "Q :- R(x,y), S(u,v), T(v,w)", True),
]


def part3(hypergraph, join_tree):
    h = hypergraph(P("Q :- R(x,'a',y), S(y,y)"))
    assert [set(e) for e in h] == [{Var("x"), Var("y")}, {Var("y")}], f"hypergraph wrong: {h}"
    for name, s, exp in ACYCLICITY_CASES:
        q = P(s)
        t = join_tree(q)
        print(f"  {name:18s} acyclic={t is not None!s:5s} tree={t}")
        assert (t is not None) == exp, f"{name}: should be {'acyclic' if exp else 'cyclic'}"
        if exp:
            valid_join_tree(q, t)
    _ok()


# =========================================================================== Part 4
SLIDE_DB = Database({
    "R1": [("s1", "c2", "b1"), ("s1", "c1", "b2"), ("s3", "c3", "b1"), ("s3", "c1", "b4"), ("s2", "c2", "b3")],
    "R2": [("c1", "b2"), ("c2", "b1"), ("c4", "b6")],
    "R3": [("c1", "d2"), ("c1", "d1"), ("c3", "d1")],
    "R4": [("b1",), ("b2",)],
    "R5": [("c2", "a1", "b1"), ("c1", "a1", "b2"), ("c1", "a2", "b2")],
})
SLIDE_Q = "Q :- R1(x1,x2,x3), R2(x2,x3), R3(x2,x6), R4(x3), R5(x2,x4,x3)"


def part4(semijoin, yannakakis_boolean):
    x, y, z, w = (Var(c) for c in "xyzw")
    r = Rel((x, y, z), {("a", "b", "c"), ("d", "d", "d")})
    s = Rel((z, y, w), {("c", "b", "e"), ("d", "e", "e")})
    assert semijoin(r, s).rows == {("a", "b", "c")}, "DBT Example 19.1: r SEMIJOIN s"
    assert semijoin(s, r).rows == {("c", "b", "e")}, "DBT Example 19.1: s SEMIJOIN r"
    assert semijoin(r, s).vars == r.vars, "the result keeps r's columns"
    assert semijoin(r, Rel((w,), {("q",)})).rows == r.rows, "no shared variable, s non-empty: keep all of r"
    assert not semijoin(r, Rel((w,), set())).rows, "no shared variable, s empty: keep nothing"
    q = P(SLIDE_Q)
    assert yannakakis_boolean(q, SLIDE_DB) is True, "Lecture 25 example must be True"
    D2 = SLIDE_DB.copy()
    D2.rels["R4"] = {("b4",)}
    assert yannakakis_boolean(q, D2) is False, "with R4 = {b4} the answer must be False"
    try:
        yannakakis_boolean(P("Q :- E(x,y), E(y,z), E(z,x)"), SLIDE_DB)
        raise AssertionError("a cyclic query must raise ValueError")
    except ValueError:
        pass
    for seed in range(40):
        rnd = random.Random(seed)
        D = Database({k: {(rnd.choice("012"), rnd.choice("012")) for _ in range(5)} for k in "RST"})
        qb = P("Q :- R(a,b), S(b,c), T(c,d)")
        assert yannakakis_boolean(qb, D) == bool(_ref(qb, D)), f"wrong on random database {D}"
    print("  Lecture 25 example: True; 40 random databases agree with the reference")
    _ok()


def extension(yannakakis_answers):
    for i, s in enumerate(["Q(a,d) :- R(a,b), S(b,c), T(c,d)", "Q(x) :- R(x,y), S(y,z), S(y,w), T(w,v)"]):
        for seed in range(20):
            rnd = random.Random(100 * i + seed)
            D = Database({k: {(rnd.choice("0123"), rnd.choice("0123")) for _ in range(6)} for k in "RST"})
            assert yannakakis_answers(P(s), D) == _ref(P(s), D), f"wrong on {s} over {D}"
    _ok()


_RAND_QS = [
    "Q(a,d) :- R(a,b), S(b,c), T(c,d)",
    "Q(x) :- R(x,y), S(y,z), S(y,w), T(w,v)",
    "Q(y,z) :- U(x,y,z), R(y,w), S(z,v), T(v,u)",
]


def part4b(full_reducer):
    """After the full reducer, every node must hold EXACTLY the projection of the full join
    onto its variables (global consistency) -- no more, no fewer rows."""
    cases = [(P(SLIDE_Q.replace("Q :-", "Q(x1) :-")), SLIDE_DB)]
    for i, s in enumerate(_RAND_QS):
        for seed in range(10):
            rnd = random.Random(10 * i + seed)
            D = Database({"R": {(rnd.choice("012"), rnd.choice("012")) for _ in range(6)},
                          "S": {(rnd.choice("012"), rnd.choice("012")) for _ in range(6)},
                          "T": {(rnd.choice("012"), rnd.choice("012")) for _ in range(6)},
                          "U": {tuple(rnd.choice("012") for _ in range(3)) for _ in range(6)}})
            cases.append((P(s), D))
    for q, D in cases:
        red = full_reducer(q, D)
        for j, a in enumerate(q.body):
            vs = tuple(dict.fromkeys(t for t in a.args if is_var(t)))
            exp = _ref(CQ(vs, q.body), D)
            got = {tuple(r[red[j].vars.index(v)] for v in vs) for r in red[j].rows}
            assert got == exp, (f"{q}: node {a} keeps {len(got)} rows, but {len(exp)} rows take part "
                                f"in an answer. Did you do the top-down pass?")
    for i, r in full_reducer(P(SLIDE_Q), SLIDE_DB).items():
        print(f"  {str(P(SLIDE_Q).body[i]):14s}", sorted(r.rows))
    _ok()


def part4_sql(reduced_sql):
    """Your SQL must (1) write the semijoins explicitly and (2) return the same rows as the plain join."""
    low = " ".join(reduced_sql.lower().split())
    assert low, "REDUCED_SQL is empty"
    assert " in (" in low or " in(" in low or "exists" in low, "write the semijoins with IN (SELECT ...) or EXISTS"
    D = build_blowup(block=30, fan=5)
    con = sqlite3.connect(":memory:")
    for t, cols in (("R", "a,b"), ("S", "b,c"), ("T", "c,d")):
        con.execute(f"CREATE TABLE {t}({cols})")
        con.executemany(f"INSERT INTO {t} VALUES (?,?)", D[t])
    ref = set(con.execute("SELECT DISTINCT R.a, T.d FROM R, S, T WHERE R.b = S.b AND S.c = T.c").fetchall())
    got = set(con.execute(reduced_sql).fetchall())
    assert got == ref, f"your SQL returns {len(got)} rows on a small test database, the plain join {len(ref)}"
    print(f"  same {len(ref)} rows as the plain join on a small test database")
    _ok()
