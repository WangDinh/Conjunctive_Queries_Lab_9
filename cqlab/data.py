"""Datasets for the lab. Everything is either read from data/ or generated with a fixed seed."""
import os
import random

from .core import Database, load_facts

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

#: The database from Edinburgh ADBS Lecture 23 ("A Quick Recap"): 4 flights, 6 airports.
LECTURE = load_facts(os.path.join(DATA_DIR, "lecture.facts"))

#: A larger flight network that contains the lecture database.
FLIGHTS = load_facts(os.path.join(DATA_DIR, "flights.facts"))

#: The triangle K3, stored in both directions (graphs in the 3COL reduction are undirected).
K3 = Database({"E": [(a, b) for a in "RGB" for b in "RGB" if a != b]})


def build_blowup(block: int = 300, fan: int = 20, bridges: int = 5, seed: int = 5330) -> Database:
    """The Part 4 dataset for  Q(a,d) :- R(a,b), S(b,c), T(c,d).

    S = (B1 x C1) U (B2 x C2) U {a few bridges B1 -> C2};  R touches only B1, T only C2.
    So R join S and S join T are both huge, R join T is a Cartesian product, and the
    answer only flows through the bridges. Deterministic (seeded).
    Defaults give ~192k facts; use block=100, fan=10 on a slow laptop."""
    rnd = random.Random(seed)
    B1, B2 = [f"b{i}" for i in range(block)], [f"b{i}" for i in range(block, 2 * block)]
    C1, C2 = [f"c{i}" for i in range(block)], [f"c{i}" for i in range(block, 2 * block)]
    S = {(b, c) for b in B1 for c in C1} | {(b, c) for b in B2 for c in C2}
    while len(S) < 2 * block * block + bridges:
        S.add((rnd.choice(B1), rnd.choice(C2)))
    R = {(f"a{i}", rnd.choice(B1)) for i in range(block * fan)}
    T = {(rnd.choice(C2), f"d{i}") for i in range(block * fan)}
    return Database({"R": R, "S": S, "T": T})
