"""Core CQ toolkit: terms, atoms, CQs, parsing, databases, relations, joins.
Given code -- students use it, they do not edit it."""
from __future__ import annotations

import csv
import os
import re
from dataclasses import dataclass, field
from typing import Dict, FrozenSet, Iterable, List, Optional, Set, Tuple



# --------------------------------------------------------------------------- terms
@dataclass(frozen=True, order=True)
class Var:
    """A query variable. Constants are plain Python strings."""
    name: str

    def __repr__(self) -> str:
        return self.name


def is_var(t) -> bool:
    return isinstance(t, Var)


def fmt_term(t) -> str:
    if is_var(t):
        return t.name
    s = str(t)
    if re.fullmatch(r"[A-Z0-9][A-Za-z0-9_.\-]*", s):
        return s
    return "'" + s.replace("'", "\\'") + "'"


# --------------------------------------------------------------------------- atoms & queries
@dataclass(frozen=True)
class Atom:
    rel: str
    args: Tuple  # of Var | str

    def vars(self) -> FrozenSet[Var]:
        return frozenset(a for a in self.args if is_var(a))

    def __repr__(self) -> str:
        return f"{self.rel}({','.join(fmt_term(a) for a in self.args)})"


@dataclass(frozen=True)
class CQ:
    """A conjunctive query  name(head) :- body.

    head : tuple of Var (the distinguished / output variables; may repeat)
    body : tuple of Atom (order is kept, but semantically the body is a SET of atoms)
    """
    head: Tuple
    body: Tuple
    name: str = "Q"

    def vars(self) -> FrozenSet[Var]:
        s = set(v for v in self.head if is_var(v))
        for a in self.body:
            s |= a.vars()
        return frozenset(s)

    def constants(self) -> FrozenSet[str]:
        return frozenset(t for a in self.body for t in a.args if not is_var(t))

    @property
    def is_boolean(self) -> bool:
        return len(self.head) == 0

    @property
    def arity(self) -> int:
        return len(self.head)

    def with_body(self, body: Iterable[Atom]) -> "CQ":
        return CQ(self.head, tuple(body), self.name)

    def __len__(self) -> int:
        return len(set(self.body))

    def __repr__(self) -> str:
        h = f"{self.name}({','.join(fmt_term(v) for v in self.head)})" if self.head else self.name
        return f"{h} :- {', '.join(repr(a) for a in self.body)}"


# --------------------------------------------------------------------------- parsing
_TERM = r"""'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"|[^,()\s]+"""
_ATOM_RE = re.compile(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*\(([^()]*)\)\s*")


def _parse_term(tok: str, all_constants: bool = False):
    tok = tok.strip()
    if not tok:
        raise ValueError("empty term")
    if tok[0] in "'\"":
        return tok[1:-1].replace("\\" + tok[0], tok[0])
    if not all_constants and (tok[0].islower() or tok[0] == "_"):
        return Var(tok)
    return tok


def _split_args(s: str) -> List[str]:
    s = s.strip()
    if not s:
        return []
    return [m.group(0) for m in re.finditer(_TERM, s)]


def parse_atom(s: str, all_constants: bool = False) -> Atom:
    m = _ATOM_RE.fullmatch(s)
    if not m:
        raise ValueError(f"not an atom: {s!r}")
    return Atom(m.group(1), tuple(_parse_term(t, all_constants) for t in _split_args(m.group(2))))


def _split_body(s: str) -> List[str]:
    out, depth, cur, quote = [], 0, [], None
    for ch in s:
        if quote:
            cur.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in "'\"":
            quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    if "".join(cur).strip():
        out.append("".join(cur))
    return [x.strip() for x in out if x.strip()]


def parse_cq(text: str) -> CQ:
    """Parse 'Q(x,y) :- R(x,z), S(z,y)'.  A trailing '.' is allowed."""
    text = " ".join(text.strip().rstrip(".").split())
    if ":-" not in text:
        raise ValueError(f"missing ':-' in {text!r}")
    head_s, body_s = text.split(":-", 1)
    head_s = head_s.strip()
    m = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)\s*(?:\((.*)\))?", head_s)
    if not m:
        raise ValueError(f"bad head: {head_s!r}")
    name = m.group(1)
    head = tuple(_parse_term(t) for t in _split_args(m.group(2) or ""))
    for h in head:
        if not is_var(h):
            raise ValueError(f"head may contain only variables, got constant {h!r}")
    body = tuple(parse_atom(a) for a in _split_body(body_s))
    if not body:
        raise ValueError("a CQ needs at least one body atom")
    bv = set().union(*(a.vars() for a in body))
    for h in head:
        if h not in bv:
            raise ValueError(f"head variable {h} does not occur in the body (unsafe query)")
    return CQ(head, body, name)


# --------------------------------------------------------------------------- databases
class Database:
    """A set of facts, stored as  relation name -> set of tuples of constants."""

    def __init__(self, facts: Optional[Dict[str, Iterable[Tuple]]] = None):
        self.rels: Dict[str, Set[Tuple]] = {}
        for r, rows in (facts or {}).items():
            for row in rows:
                self.add(r, row)

    # building -----------------------------------------------------------
    def add(self, rel: str, row: Tuple) -> None:
        row = tuple(row)
        for t in row:
            if is_var(t):
                raise TypeError(f"databases contain constants only, got variable {t} in {rel}{row}")
        self.rels.setdefault(rel, set()).add(row)

    @classmethod
    def from_atoms(cls, atoms: Iterable[Atom]) -> "Database":
        d = cls()
        for a in atoms:
            d.add(a.rel, a.args)
        return d

    # reading ------------------------------------------------------------
    def __getitem__(self, rel: str) -> Set[Tuple]:
        return self.rels.get(rel, set())

    def __contains__(self, fact) -> bool:  # fact = (rel, tuple)
        rel, row = fact
        return tuple(row) in self.rels.get(rel, ())

    def facts(self):
        for r in sorted(self.rels):
            for row in sorted(self.rels[r], key=lambda t: tuple(map(str, t))):
                yield r, row

    def domain(self) -> Set:
        return {c for rows in self.rels.values() for row in rows for c in row}

    def size(self) -> int:
        """||D|| measured as the number of facts."""
        return sum(len(v) for v in self.rels.values())

    def issubset(self, other: "Database") -> bool:
        return all(row in other[r] for r, rows in self.rels.items() for row in rows)

    def copy(self) -> "Database":
        return Database({r: set(v) for r, v in self.rels.items()})

    def __repr__(self) -> str:
        parts = [f"{r}({','.join(map(str, row))})" for r, row in self.facts()]
        if len(parts) > 12:
            parts = parts[:12] + [f"... ({len(parts) - 12} more)"]
        return "{" + ", ".join(parts) + "}"


def load_facts(path: str) -> Database:
    """Read a .facts file: one fact per line, '%' or '#' starts a comment."""
    d = Database()
    with open(path, encoding="utf-8") as f:
        for ln, line in enumerate(f, 1):
            line = re.split(r"[%#]", line, 1)[0].strip().rstrip(".")
            if not line:
                continue
            try:
                a = parse_atom(line, all_constants=True)
            except ValueError as e:
                raise ValueError(f"{path}:{ln}: {e}") from None
            d.add(a.rel, a.args)
    return d


def load_csv_dir(path: str) -> Database:
    """Every <Name>.csv in a directory becomes relation <Name> (header row skipped)."""
    d = Database()
    for fn in sorted(os.listdir(path)):
        if fn.endswith(".csv"):
            rel = fn[:-4]
            with open(os.path.join(path, fn), newline="", encoding="utf-8") as f:
                rd = csv.reader(f)
                next(rd, None)
                for row in rd:
                    d.add(rel, tuple(row))
    return d


# --------------------------------------------------------------------------- relations over variables
@dataclass
class Rel:
    """A relation whose columns are named by query variables (the 'named' RA view).

    Used in Task 4: the relation q_s(D) attached to a join-tree node s.
    """
    vars: Tuple  # tuple of distinct Var
    rows: Set[Tuple] = field(default_factory=set)

    def __len__(self) -> int:
        return len(self.rows)

    def __repr__(self) -> str:
        return f"Rel({list(self.vars)}, {len(self.rows)} rows)"


def atom_relation(atom: Atom, D: Database) -> Rel:
    """q_s(D) for a single atom: the set of bindings of the atom's variables that
    turn the atom into a fact of D. Handles constants and repeated variables,
    e.g. R(x,'a',x) keeps only rows whose 2nd column is 'a' and 1st == 3rd.
    Columns are the atom's distinct variables in order of first occurrence."""
    vs: List[Var] = []
    for t in atom.args:
        if is_var(t) and t not in vs:
            vs.append(t)
    out = set()
    for row in D[atom.rel]:
        if len(row) != len(atom.args):
            continue
        b: Dict[Var, str] = {}
        ok = True
        for t, c in zip(atom.args, row):
            if is_var(t):
                if b.setdefault(t, c) != c:
                    ok = False
                    break
            elif t != c:
                ok = False
                break
        if ok:
            out.add(tuple(b[v] for v in vs))
    return Rel(tuple(vs), out)


def natural_join(r: Rel, s: Rel) -> Rel:
    """r JOIN s on their common variables (hash join, builds on s)."""
    common = [v for v in r.vars if v in s.vars]
    extra = [v for v in s.vars if v not in r.vars]
    ri = [r.vars.index(v) for v in common]
    si = [s.vars.index(v) for v in common]
    se = [s.vars.index(v) for v in extra]
    index: Dict[Tuple, List[Tuple]] = {}
    for row in s.rows:
        index.setdefault(tuple(row[i] for i in si), []).append(tuple(row[i] for i in se))
    out = set()
    for row in r.rows:
        for tail in index.get(tuple(row[i] for i in ri), ()):
            out.add(row + tail)
    return Rel(tuple(r.vars) + tuple(extra), out)


def project(r: Rel, vs: Iterable[Var]) -> Rel:
    """pi_vs(r), set semantics. vs may repeat or reorder variables."""
    vs = tuple(vs)
    idx = [r.vars.index(v) for v in vs]
    return Rel(vs, {tuple(row[i] for i in idx) for row in r.rows})


def left_deep_join(q: CQ, D: Database, order: Optional[List[int]] = None):
    """The 'textbook' plan: ((A1 JOIN A2) JOIN A3) ... in body order (or `order`),
    then project on the head. Returns (answers, sizes) where sizes[i] is the number
    of rows after joining the first i+1 atoms -- the intermediate results."""
    order = list(range(len(q.body))) if order is None else order
    acc = atom_relation(q.body[order[0]], D)
    sizes = [len(acc)]
    for i in order[1:]:
        acc = natural_join(acc, atom_relation(q.body[i], D))
        sizes.append(len(acc))
    return project(acc, q.head).rows, sizes


# --------------------------------------------------------------------------- direct product (DBT ch. 13)
def _pair(a, b):
    # The pairing function tau. Identifying (a,a) with a keeps constants of the
    # query meaningful, which is the version needed for CQs that mention constants.
    return a if a == b else f"<{a},{b}>"


def direct_product(D1: Database, D2: Database) -> Database:
    """D1 (x) D2: for every n-ary R, R(tau(a1,b1),...,tau(an,bn)) whenever
    R(a1..an) in D1 and R(b1..bn) in D2.  (DBT, Preservation under Direct Products.)"""
    out = Database()
    for r in set(D1.rels) & set(D2.rels):
        for t1 in D1[r]:
            for t2 in D2[r]:
                if len(t1) == len(t2):
                    out.add(r, tuple(_pair(a, b) for a, b in zip(t1, t2)))
    return out
