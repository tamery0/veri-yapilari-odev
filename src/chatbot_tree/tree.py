"""Karar ağacını oluşturma, doğrulama ve sentetik ağaç üretme.

İki veri biçimi desteklenir:

1. İç içe JSON (insanın elle yazdığı biçim, ``data/bank_chatbot.json``)::

       {"text": "Soru?", "no": {...}, "yes": {...}}     # soru düğümü
       {"text": "Yanıt."}                                # yanıt (yaprak)

   ``code`` alanı verilmezse kodlar inorder sırayla 1..n atanır.

2. Preorder dışa aktarım tablosu (``operations.export_preorder`` çıktısı)::

       {"format": "chatbot-tree/preorder-v1",
        "nodes": [{"code": 8, "text": "...", "parent": null, "side": null},
                  {"code": 4, "text": "...", "parent": 8,    "side": "no"}, ...]}

   Satırlar preorder sırada olduğu için her satırın ebeveyni kendisinden önce
   tanımlanmıştır; içe aktarım tek geçişte, O(n) zamanda yapılır.

Tüm yükleme/doğrulama işlemleri iteratiftir; çok derin ağaçlar da güvenle
okunur (Python özyineleme sınırına takılmaz).
"""

from __future__ import annotations

import json
import random
from pathlib import Path

from .node import Node
from .structures import Queue, Stack

EXPORT_FORMAT = "chatbot-tree/preorder-v1"


class TreeFormatError(ValueError):
    """Girdi ağacı yapısal olarak hatalı olduğunda fırlatılır."""


# ----------------------------------------------------------------- yardımcılar

def assign_codes_inorder(root: Node | None) -> int:
    """Düğümlere inorder sırayla 1..n kodları atar, n'yi döndürür."""
    stack = Stack()
    current = root
    code = 0
    while current is not None or not stack.is_empty():
        while current is not None:
            stack.push(current)
            current = current.no
        node = stack.pop()
        code += 1
        node.code = code
        current = node.yes
    return code


def size(root: Node | None) -> int:
    count = 0
    stack = Stack()
    if root is not None:
        stack.push(root)
    while not stack.is_empty():
        node = stack.pop()
        count += 1
        if node.no is not None:
            stack.push(node.no)
        if node.yes is not None:
            stack.push(node.yes)
    return count


def height(root: Node | None) -> int:
    """Kenar sayısı cinsinden yükseklik; boş ağaç -1, tek düğüm 0."""
    if root is None:
        return -1
    queue = Queue()
    queue.enqueue(root)
    levels = 0
    while not queue.is_empty():
        for _ in range(len(queue)):
            node = queue.dequeue()
            if node.no is not None:
                queue.enqueue(node.no)
            if node.yes is not None:
                queue.enqueue(node.yes)
        levels += 1
    return levels - 1


def max_width(root: Node | None) -> int:
    if root is None:
        return 0
    queue = Queue()
    queue.enqueue(root)
    best = 0
    while not queue.is_empty():
        width = len(queue)
        best = max(best, width)
        for _ in range(width):
            node = queue.dequeue()
            if node.no is not None:
                queue.enqueue(node.no)
            if node.yes is not None:
                queue.enqueue(node.yes)
    return best


def build_index(root: Node | None) -> dict:
    """kod -> düğüm sözlüğü (O(n))."""
    index: dict = {}
    stack = Stack()
    if root is not None:
        stack.push(root)
    while not stack.is_empty():
        node = stack.pop()
        index[node.code] = node
        if node.no is not None:
            stack.push(node.no)
        if node.yes is not None:
            stack.push(node.yes)
    return index


def find_parent(root: Node | None, code: int) -> tuple[Node | None, str | None]:
    """Verilen koddaki düğümün ebeveynini ve hangi tarafta olduğunu bulur."""
    stack = Stack()
    if root is not None:
        stack.push(root)
    while not stack.is_empty():
        node = stack.pop()
        for side in ("no", "yes"):
            child = getattr(node, side)
            if child is not None:
                if child.code == code:
                    return node, side
                stack.push(child)
    return None, None


def check_inorder_codes(root: Node | None) -> None:
    """Kodların 'hayır dalı < soru < evet dalı' kuralına uyduğunu doğrular."""
    stack = Stack()
    current = root
    previous = None
    while current is not None or not stack.is_empty():
        while current is not None:
            stack.push(current)
            current = current.no
        node = stack.pop()
        if previous is not None and node.code <= previous:
            raise TreeFormatError(
                f"Düğüm kodu sırası bozuk: {node.code} kodu {previous} kodundan sonra gelmeli "
                "(kural: hayır dalı < soru < evet dalı)"
            )
        previous = node.code
        current = node.yes


# ------------------------------------------------------------- iç içe JSON

def from_nested(data) -> Node:
    """İç içe JSON nesnesinden ağaç kurar ve doğrular."""
    if not isinstance(data, dict):
        raise TreeFormatError("Kök düğüm bir JSON nesnesi olmalı")

    any_code = False
    all_code = True
    root: Node | None = None
    stack = Stack()
    stack.push((data, None, None, "kök"))
    while not stack.is_empty():
        raw, parent, side, path = stack.pop()
        if not isinstance(raw, dict):
            raise TreeFormatError(f"{path}: düğüm bir JSON nesnesi olmalı")
        text = raw.get("text")
        if not isinstance(text, str) or not text.strip():
            raise TreeFormatError(f"{path}: 'text' alanı boş olamaz")
        has_no, has_yes = raw.get("no") is not None, raw.get("yes") is not None
        if has_no != has_yes:
            raise TreeFormatError(
                f"{path}: soru düğümünün hem 'evet' hem 'hayır' dalı olmalı (eksik dal)"
            )
        code = raw.get("code")
        if code is None:
            all_code = False
        else:
            if not isinstance(code, int) or isinstance(code, bool):
                raise TreeFormatError(f"{path}: 'code' bir tam sayı olmalı")
            any_code = True
        node = Node(code if code is not None else 0, text.strip())
        if parent is None:
            root = node
        else:
            setattr(parent, side, node)
        if has_no:
            stack.push((raw["yes"], node, "yes", path + " > evet"))
            stack.push((raw["no"], node, "no", path + " > hayır"))

    if any_code and not all_code:
        raise TreeFormatError("Kodlar ya tüm düğümlerde verilmeli ya da hiç verilmemeli")
    if all_code:
        index_codes = Stack()
        seen: set = set()
        index_codes.push(root)
        while not index_codes.is_empty():
            n = index_codes.pop()
            if n.code in seen:
                raise TreeFormatError(f"Tekrarlanan düğüm kodu: {n.code}")
            seen.add(n.code)
            if n.no is not None:
                index_codes.push(n.no)
                index_codes.push(n.yes)
        check_inorder_codes(root)
    else:
        assign_codes_inorder(root)
    return root


def load_nested_file(path: str | Path) -> Node:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise TreeFormatError(f"Geçersiz JSON: {exc}") from exc
    return from_nested(data)


def to_nested(root: Node | None) -> dict | None:
    """Ağacı iç içe JSON nesnesine çevirir (iteratif)."""
    if root is None:
        return None
    out = {"code": root.code, "text": root.text}
    stack = Stack()
    stack.push((root, out))
    while not stack.is_empty():
        node, obj = stack.pop()
        if node.no is not None:
            obj["no"] = {"code": node.no.code, "text": node.no.text}
            obj["yes"] = {"code": node.yes.code, "text": node.yes.text}
            stack.push((node.no, obj["no"]))
            stack.push((node.yes, obj["yes"]))
    return out


# --------------------------------------------------- preorder tablosu (içe aktar)

def from_export(data) -> Node:
    """``export_preorder`` çıktısından ağacı tek geçişte geri kurar.

    Yakalanan hatalar: yanlış biçim, boş liste, tekrarlanan kod, henüz
    tanımlanmamış ebeveyn, geçersiz taraf, aynı dalın iki kez doldurulması,
    birden fazla kök ve tek çocuklu soru düğümü.
    """
    if not isinstance(data, dict) or data.get("format") != EXPORT_FORMAT:
        raise TreeFormatError(f"Beklenen biçim: {EXPORT_FORMAT}")
    rows = data.get("nodes")
    if not isinstance(rows, list) or not rows:
        raise TreeFormatError("'nodes' listesi boş olamaz")

    nodes: dict = {}
    root: Node | None = None
    for i, row in enumerate(rows, start=1):
        where = f"{i}. satır"
        if not isinstance(row, dict):
            raise TreeFormatError(f"{where}: satır bir JSON nesnesi olmalı")
        code, text = row.get("code"), row.get("text")
        parent_code, side = row.get("parent"), row.get("side")
        if not isinstance(code, int) or isinstance(code, bool):
            raise TreeFormatError(f"{where}: 'code' bir tam sayı olmalı")
        if code in nodes:
            raise TreeFormatError(f"{where}: tekrarlanan düğüm kodu {code}")
        if not isinstance(text, str) or not text.strip():
            raise TreeFormatError(f"{where}: 'text' alanı boş olamaz")
        node = Node(code, text.strip())
        if parent_code is None:
            if root is not None:
                raise TreeFormatError(f"{where}: birden fazla kök düğüm var")
            root = node
        else:
            parent = nodes.get(parent_code)
            if parent is None:
                raise TreeFormatError(
                    f"{where}: ebeveyn {parent_code} henüz tanımlanmamış (satırlar preorder sırada olmalı)"
                )
            if side not in ("no", "yes"):
                raise TreeFormatError(f"{where}: 'side' alanı 'no' ya da 'yes' olmalı")
            if getattr(parent, side) is not None:
                raise TreeFormatError(f"{where}: {parent_code} düğümünün '{side}' dalı zaten dolu")
            setattr(parent, side, node)
        nodes[code] = node

    for node in nodes.values():
        if (node.no is None) != (node.yes is None):
            raise TreeFormatError(f"{node.code} kodlu soru düğümünün bir dalı eksik")
    check_inorder_codes(root)
    return root


# ------------------------------------------------------------ sentetik ağaçlar

def _require_odd(n: int) -> None:
    if n < 1 or n % 2 == 0:
        raise ValueError("Tam (full) karar ağacı için düğüm sayısı pozitif ve tek olmalı")


def _label(root: Node) -> None:
    stack = Stack()
    stack.push(root)
    while not stack.is_empty():
        node = stack.pop()
        if node.is_leaf():
            node.text = f"Yanıt #{node.code}"
        else:
            node.text = f"Soru #{node.code}?"
            stack.push(node.no)
            stack.push(node.yes)


def generate_balanced(n: int) -> Node:
    """n düğümlü tam dengeli (complete) karar ağacı. Yükseklik ~ log2(n)."""
    _require_odd(n)
    nodes = [Node(0, "") for _ in range(n)]
    for i in range(n):
        left, right = 2 * i + 1, 2 * i + 2
        if right < n:
            nodes[i].no = nodes[left]
            nodes[i].yes = nodes[right]
    assign_codes_inorder(nodes[0])
    _label(nodes[0])
    return nodes[0]


def generate_skewed(n: int, side: str = "no") -> Node:
    """Uzun tek yönlü soru zinciri: her sorunun bir dalı yanıta, diğer dalı bir
    sonraki soruya gider. ``side='no'`` -> sola çarpık (hayır zinciri),
    ``side='yes'`` -> sağa çarpık (evet zinciri). Yükseklik (n-1)/2."""
    _require_odd(n)
    if side not in ("no", "yes"):
        raise ValueError("side 'no' ya da 'yes' olmalı")
    other = "yes" if side == "no" else "no"
    root = Node(0, "")
    current = root
    for _ in range((n - 1) // 2):
        setattr(current, other, Node(0, ""))
        nxt = Node(0, "")
        setattr(current, side, nxt)
        current = nxt
    assign_codes_inorder(root)
    _label(root)
    return root


def generate_random(n: int, seed: int = 42) -> Node:
    """Rastgele tam karar ağacı: rastgele bir yaprak seçilip soruya dönüştürülür."""
    _require_odd(n)
    rng = random.Random(seed)
    root = Node(0, "")
    leaves = [root]
    while len(leaves) * 2 - 1 < n:
        i = rng.randrange(len(leaves))
        leaf = leaves[i]
        leaf.no, leaf.yes = Node(0, ""), Node(0, "")
        leaves[i] = leaf.no
        leaves.append(leaf.yes)
    assign_codes_inorder(root)
    _label(root)
    return root


GENERATORS = {
    "dengeli": generate_balanced,
    "sola_carpik": lambda n: generate_skewed(n, "no"),
    "saga_carpik": lambda n: generate_skewed(n, "yes"),
    "rastgele": generate_random,
}

SHAPE_LABELS = {
    "dengeli": "Dengeli",
    "sola_carpik": "Sola çarpık (hayır zinciri)",
    "saga_carpik": "Sağa çarpık (evet zinciri)",
    "rastgele": "Rastgele",
}
