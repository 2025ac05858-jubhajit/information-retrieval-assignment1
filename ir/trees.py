"""In-memory binary search tree and B-tree over the term dictionary."""

from __future__ import annotations

import time
from dataclasses import dataclass


class BSTNode:
    def __init__(self, key: str, value: dict):
        self.key = key
        self.value = value
        self.left: BSTNode | None = None
        self.right: BSTNode | None = None


class BinarySearchTree:
    def __init__(self) -> None:
        self.root: BSTNode | None = None
        self.size = 0

    def insert(self, key: str, value: dict) -> None:
        if self.root is None:
            self.root = BSTNode(key, value)
            self.size = 1
            return
        node = self.root
        while True:
            if key == node.key:
                node.value = value
                return
            if key < node.key:
                if node.left is None:
                    node.left = BSTNode(key, value)
                    self.size += 1
                    return
                node = node.left
            else:
                if node.right is None:
                    node.right = BSTNode(key, value)
                    self.size += 1
                    return
                node = node.right

    def search(self, key: str):
        node = self.root
        while node is not None:
            if key == node.key:
                return node.value
            node = node.left if key < node.key else node.right
        return None

    def comparisons(self, key: str) -> int:
        node = self.root
        count = 0
        while node is not None:
            count += 1
            if key == node.key:
                return count
            node = node.left if key < node.key else node.right
        return count

    def height(self) -> int:
        def walk(node: BSTNode | None) -> int:
            if node is None:
                return 0
            return 1 + max(walk(node.left), walk(node.right))

        return walk(self.root)


def build_balanced_bst(items: list[tuple[str, dict]]) -> BinarySearchTree:
    """Insert medians first so the tree height stays near log n."""
    ordered = sorted(items, key=lambda item: item[0])
    tree = BinarySearchTree()

    def insert_range(start: int, end: int) -> None:
        if start > end:
            return
        mid = (start + end) // 2
        key, value = ordered[mid]
        tree.insert(key, value)
        insert_range(start, mid - 1)
        insert_range(mid + 1, end)

    if ordered:
        insert_range(0, len(ordered) - 1)
    return tree


class BTreeNode:
    def __init__(self, leaf: bool):
        self.keys: list[str] = []
        self.values: list[dict] = []
        self.children: list[BTreeNode] = []
        self.leaf = leaf


class BTree:
    def __init__(self, minimum_degree: int = 8):
        if minimum_degree < 2:
            raise ValueError("minimum degree must be at least 2")
        self.t = minimum_degree
        self.root = BTreeNode(leaf=True)
        self.size = 0

    def insert(self, key: str, value: dict) -> None:
        root = self.root
        if len(root.keys) == 2 * self.t - 1:
            grown = BTreeNode(leaf=False)
            grown.children.append(root)
            self.root = grown
            self._split(grown, 0)
            self._insert_nonfull(grown, key, value)
        else:
            self._insert_nonfull(root, key, value)
        self.size += 1

    def _split(self, parent: BTreeNode, index: int) -> None:
        degree = self.t
        node = parent.children[index]
        sibling = BTreeNode(leaf=node.leaf)
        median_key = node.keys[degree - 1]
        median_value = node.values[degree - 1]
        sibling.keys = node.keys[degree:]
        sibling.values = node.values[degree:]
        node.keys = node.keys[: degree - 1]
        node.values = node.values[: degree - 1]
        if not node.leaf:
            sibling.children = node.children[degree:]
            node.children = node.children[:degree]
        parent.keys.insert(index, median_key)
        parent.values.insert(index, median_value)
        parent.children.insert(index + 1, sibling)

    def _insert_nonfull(self, node: BTreeNode, key: str, value: dict) -> None:
        index = len(node.keys) - 1
        if node.leaf:
            node.keys.append("")
            node.values.append({})
            while index >= 0 and key < node.keys[index]:
                node.keys[index + 1] = node.keys[index]
                node.values[index + 1] = node.values[index]
                index -= 1
            node.keys[index + 1] = key
            node.values[index + 1] = value
            return
        while index >= 0 and key < node.keys[index]:
            index -= 1
        index += 1
        if len(node.children[index].keys) == 2 * self.t - 1:
            self._split(node, index)
            if key > node.keys[index]:
                index += 1
        self._insert_nonfull(node.children[index], key, value)

    def search(self, key: str):
        node = self.root
        while True:
            index = 0
            while index < len(node.keys) and key > node.keys[index]:
                index += 1
            if index < len(node.keys) and key == node.keys[index]:
                return node.values[index]
            if node.leaf:
                return None
            node = node.children[index]

    def comparisons(self, key: str) -> int:
        node = self.root
        count = 0
        while True:
            index = 0
            while index < len(node.keys) and key > node.keys[index]:
                count += 1
                index += 1
            if index < len(node.keys):
                count += 1
            if index < len(node.keys) and key == node.keys[index]:
                return count
            if node.leaf:
                return count
            node = node.children[index]

    def height(self) -> int:
        height = 1
        node = self.root
        while not node.leaf:
            height += 1
            node = node.children[0]
        return height


def build_btree(items: list[tuple[str, dict]], minimum_degree: int = 8) -> BTree:
    tree = BTree(minimum_degree=minimum_degree)
    for key, value in sorted(items, key=lambda item: item[0]):
        tree.insert(key, value)
    return tree


def _touch(postings: dict | None) -> int:
    if not postings:
        return 0
    return sum(len(positions) for positions in postings.values())


def _time_us(function, repeats: int) -> float:
    function()
    started = time.perf_counter()
    for _ in range(repeats):
        function()
    return (time.perf_counter() - started) / repeats * 1_000_000


@dataclass
class TreeBenchmark:
    rows: list[dict]
    bst_height: int
    btree_height: int
    terms: int
    minimum_degree: int
    repeats: int
    mean_bst_search: float
    mean_btree_search: float
    mean_bst_retrieval: float
    mean_btree_retrieval: float
    mean_bst_comparisons: float
    mean_btree_comparisons: float


def benchmark_trees(
    postings: dict[str, dict[str, list[int]]],
    extra_queries: list[str] | None = None,
    repeats: int = 300,
    minimum_degree: int = 8,
) -> TreeBenchmark:
    items = list(postings.items())
    bst = build_balanced_bst(items)
    btree = build_btree(items, minimum_degree=minimum_degree)
    ordered = sorted(postings)
    if not ordered:
        raise ValueError("The dictionary is empty")
    step = max(1, len(ordered) // 12)
    queries = [ordered[index] for index in range(0, len(ordered), step)][:12]
    queries.extend(["zzzznoterm", "qqqxxy", "retrievel"])
    for query in extra_queries or []:
        for term in query.lower().split():
            if term and term not in queries:
                queries.append(term)

    rows = []
    for query in queries:
        bst_search = _time_us(lambda query=query: bst.search(query), repeats)
        btree_search = _time_us(lambda query=query: btree.search(query), repeats)
        bst_retrieval = _time_us(lambda query=query: _touch(bst.search(query)), repeats)
        btree_retrieval = _time_us(
            lambda query=query: _touch(btree.search(query)), repeats
        )
        found = bst.search(query) is not None
        rows.append(
            {
                "query": query,
                "found": "yes" if found else "no",
                "postings": len(postings.get(query, {})),
                "bst_search_us": round(bst_search, 2),
                "btree_search_us": round(btree_search, 2),
                "bst_retrieval_us": round(bst_retrieval, 2),
                "btree_retrieval_us": round(btree_retrieval, 2),
                "bst_comparisons": bst.comparisons(query),
                "btree_comparisons": btree.comparisons(query),
            }
        )

    def mean(column: str) -> float:
        return round(sum(row[column] for row in rows) / len(rows), 2)

    return TreeBenchmark(
        rows=rows,
        bst_height=bst.height(),
        btree_height=btree.height(),
        terms=len(ordered),
        minimum_degree=minimum_degree,
        repeats=repeats,
        mean_bst_search=mean("bst_search_us"),
        mean_btree_search=mean("btree_search_us"),
        mean_bst_retrieval=mean("bst_retrieval_us"),
        mean_btree_retrieval=mean("btree_retrieval_us"),
        mean_bst_comparisons=mean("bst_comparisons"),
        mean_btree_comparisons=mean("btree_comparisons"),
    )
