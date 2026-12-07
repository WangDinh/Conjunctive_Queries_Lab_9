"""
cqlab -- support code for the COMP5330 Week 9 lab on conjunctive queries.

You do not edit this package. The notebook imports what it needs:

    core     Var, Atom, CQ, parse_cq, Database, Rel, atom_relation, natural_join, ...
    data     LECTURE, FLIGHTS, K3, build_blowup()
    trees    children_of, bottom_up_order, root_of
    checks   the "check" calls after each exercise
    bench    the measurement cells

Syntax used everywhere: an identifier starting with a lowercase letter is a VARIABLE,
anything else is a constant. Quote lowercase constants:  Profession(x,'actor').
"""
from .core import (CQ, Atom, Database, Rel, Var, atom_relation, direct_product,  # noqa: F401
                   fmt_term, is_var, left_deep_join, load_csv_dir, load_facts,
                   natural_join, parse_atom, parse_cq, project)
from .data import FLIGHTS, K3, LECTURE, build_blowup  # noqa: F401
from .trees import bottom_up_order, children_of, root_of  # noqa: F401

P = parse_cq  # short alias used in the notebook
