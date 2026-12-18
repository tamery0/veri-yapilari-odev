"""Dört ağaç gezinmesi: 3 özyinelemeli + 3 iteratif + kuyruk tabanlı level order.

Her fonksiyon bir ``TraversalResult`` döndürür:
- ``order``    : ziyaret edilen düğüm kodları (``collect=False`` ise boş)
- ``metrics``  : visited (ziyaret edilen düğüm), max_aux (yığın/kuyruk ya da
                 çağrı yığınının ulaştığı en büyük boyut), max_depth (özyineleme
                 derinliği; iteratif sürümlerde 0)
- ``levels``   : yalnızca level order için, seviye seviye düğüm kodları

Teorik karmaşıklık (n = düğüm sayısı, h = yükseklik, w = en geniş seviye):
- Tüm gezinmeler: O(n) zaman.
- Özyinelemeli pre/in/post: O(h) çağrı yığını. Çarpık ağaçta h ~ n.
- İteratif pre/in/post: O(h) açık yığın.
- Level order: O(w) kuyruk. Tam dengeli ağaçta w ~ n/2.

Özyinelemeli sürümler Python'un özyineleme sınırını (varsayılan ~1000) aşan
ağaçlarda ``RecursionError`` fırlatır; bu davranış bilinçli olarak
yakalanmaz, üst katman (operations / web) kullanıcıya raporlar.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .node import Node
from .structures import Queue, Stack


@dataclass
class Metrics:
    visited: int = 0
    max_aux: int = 0
    max_depth: int = 0


@dataclass
class TraversalResult:
    name: str
    order: list = field(default_factory=list)
    metrics: Metrics = field(default_factory=Metrics)
    levels: list | None = None


# ---------------------------------------------------------------- özyinelemeli

def preorder_recursive(root: Node | None, collect: bool = True) -> TraversalResult:
    m = Metrics()
    out: list = []

    def rec(node: Node, depth: int) -> None:
        if depth > m.max_depth:
            m.max_depth = depth
        m.visited += 1
        if collect:
            out.append(node.code)
        if node.no is not None:
            rec(node.no, depth + 1)
        if node.yes is not None:
            rec(node.yes, depth + 1)

    if root is not None:
        rec(root, 1)
    m.max_aux = m.max_depth
    return TraversalResult("preorder_recursive", out, m)


def inorder_recursive(root: Node | None, collect: bool = True) -> TraversalResult:
    m = Metrics()
    out: list = []

    def rec(node: Node, depth: int) -> None:
        if depth > m.max_depth:
            m.max_depth = depth
        if node.no is not None:
            rec(node.no, depth + 1)
        m.visited += 1
        if collect:
            out.append(node.code)
        if node.yes is not None:
            rec(node.yes, depth + 1)

    if root is not None:
        rec(root, 1)
    m.max_aux = m.max_depth
    return TraversalResult("inorder_recursive", out, m)


def postorder_recursive(root: Node | None, collect: bool = True) -> TraversalResult:
    m = Metrics()
    out: list = []

    def rec(node: Node, depth: int) -> None:
        if depth > m.max_depth:
            m.max_depth = depth
        if node.no is not None:
            rec(node.no, depth + 1)
        if node.yes is not None:
            rec(node.yes, depth + 1)
        m.visited += 1
        if collect:
            out.append(node.code)

    if root is not None:
        rec(root, 1)
    m.max_aux = m.max_depth
    return TraversalResult("postorder_recursive", out, m)


# -------------------------------------------------------------------- iteratif

def preorder_iterative(root: Node | None, collect: bool = True) -> TraversalResult:
    """Tek yığın: düğümü ziyaret et, önce sağ (evet) sonra sol (hayır) çocuğu it.
    Sol çocuk en üstte kaldığı için önce o işlenir (kök-sol-sağ)."""
    m = Metrics()
    out: list = []
    if root is None:
        return TraversalResult("preorder_iterative", out, m)
    stack = Stack()
    stack.push(root)
    while not stack.is_empty():
        node = stack.pop()
        m.visited += 1
        if collect:
            out.append(node.code)
        if node.yes is not None:
            stack.push(node.yes)
        if node.no is not None:
            stack.push(node.no)
    m.max_aux = stack.max_size
    return TraversalResult("preorder_iterative", out, m)


def inorder_iterative(root: Node | None, collect: bool = True) -> TraversalResult:
    """Sola gidebildiğin kadar git ve yolu yığına it; yığından çıkarınca ziyaret
    et ve sağ alt ağaca geç."""
    m = Metrics()
    out: list = []
    stack = Stack()
    current = root
    while current is not None or not stack.is_empty():
        while current is not None:
            stack.push(current)
            current = current.no
        node = stack.pop()
        m.visited += 1
        if collect:
            out.append(node.code)
        current = node.yes
    m.max_aux = stack.max_size
    return TraversalResult("inorder_iterative", out, m)


def postorder_iterative(root: Node | None, collect: bool = True) -> TraversalResult:
    """Tek yığın + 'son ziyaret edilen' işaretçisi. Bir düğüm ancak sağ alt ağacı
    bittiyse (ya da yoksa) ziyaret edilir. İki yığınlı sürüme göre yardımcı
    bellek O(n) yerine O(h)'dir."""
    m = Metrics()
    out: list = []
    stack = Stack()
    current = root
    last_visited: Node | None = None
    while current is not None or not stack.is_empty():
        if current is not None:
            stack.push(current)
            current = current.no
        else:
            top = stack.peek()
            if top.yes is not None and last_visited is not top.yes:
                current = top.yes
            else:
                m.visited += 1
                if collect:
                    out.append(top.code)
                last_visited = stack.pop()
    m.max_aux = stack.max_size
    return TraversalResult("postorder_iterative", out, m)


def level_order(root: Node | None, collect: bool = True) -> TraversalResult:
    """Kuyruk tabanlı genişlik öncelikli gezinme. Her turda kuyruktaki eleman
    sayısı kadar düğüm işlenerek seviyeler ayrı ayrı elde edilir."""
    m = Metrics()
    out: list = []
    levels: list = []
    if root is None:
        return TraversalResult("level_order", out, m, levels)
    queue = Queue()
    queue.enqueue(root)
    while not queue.is_empty():
        level_size = len(queue)
        current_level = [] if collect else None
        for _ in range(level_size):
            node = queue.dequeue()
            m.visited += 1
            if collect:
                out.append(node.code)
                current_level.append(node.code)
            if node.no is not None:
                queue.enqueue(node.no)
            if node.yes is not None:
                queue.enqueue(node.yes)
        if collect:
            levels.append(current_level)
    m.max_aux = queue.max_size
    return TraversalResult("level_order", out, m, levels)


TRAVERSALS = {
    "preorder_recursive": preorder_recursive,
    "preorder_iterative": preorder_iterative,
    "inorder_recursive": inorder_recursive,
    "inorder_iterative": inorder_iterative,
    "postorder_recursive": postorder_recursive,
    "postorder_iterative": postorder_iterative,
    "level_order": level_order,
}

LABELS = {
    "preorder_recursive": "Preorder (özyinelemeli)",
    "preorder_iterative": "Preorder (iteratif)",
    "inorder_recursive": "Inorder (özyinelemeli)",
    "inorder_iterative": "Inorder (iteratif)",
    "postorder_recursive": "Postorder (özyinelemeli)",
    "postorder_iterative": "Postorder (iteratif)",
    "level_order": "Level order (kuyruk)",
}

RECURSIVE = {"preorder_recursive", "inorder_recursive", "postorder_recursive"}
