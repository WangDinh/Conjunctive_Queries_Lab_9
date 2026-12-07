"""Join-tree utilities for Part 4."""
from typing import Dict, List, Optional

Tree = Dict[int, Optional[int]]  # {atom index: parent atom index, root: None}


def children_of(tree: Tree) -> Dict[int, List[int]]:
    ch: Dict[int, List[int]] = {i: [] for i in tree}
    for i, p in tree.items():
        if p is not None:
            ch[p].append(i)
    return ch


def root_of(tree: Tree) -> int:
    return next(i for i, p in tree.items() if p is None)


def bottom_up_order(tree: Tree) -> List[int]:
    """Every node after all of its children (post-order); the root is last."""
    ch, out = children_of(tree), []

    def visit(n):
        for c in sorted(ch[n]):
            visit(c)
        out.append(n)
    visit(root_of(tree))
    return out
