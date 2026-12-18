"""Chatbot yönetim işlemleri: her biri bir gezinmenin uygulamadaki karşılığıdır.

| İşlem              | Gezinme     | Neden bu gezinme?                                        |
|--------------------|-------------|----------------------------------------------------------|
| Dışa aktarma       | Preorder    | Ebeveyn her zaman çocuklarından önce yazılır; içe        |
|                    |             | aktarırken her satırın ebeveyni zaten tanımlıdır.        |
| Sıralı raporlama   | Inorder     | Kodlar 'hayır < soru < evet' kuralıyla verildiği için    |
|                    |             | sıralama yapmadan, O(n) zamanda koda göre sıralı rapor.  |
| Güvenli silme      | Postorder   | Bir düğüm, iki çocuğu silinmeden asla silinmez; sahipsiz |
|                    |             | (yetim) alt ağaç kalmaz.                                 |
| Menü seviyeleri    | Level order | Kökten itibaren kaç adımda hangi sorulara ulaşıldığını   |
|                    |             | seviye seviye listeler.                                  |
"""

from __future__ import annotations

import sys
import time
from dataclasses import dataclass, field

from . import traversals as T
from .node import ANSWER, Node
from .tree import EXPORT_FORMAT, build_index, find_parent

AGENT_TEXT = "Sizi bir müşteri temsilcisine aktarıyorum."


@dataclass
class SafeRun:
    """Bir gezinmenin, çökme durumunu da içeren sonucu."""
    name: str
    ok: bool
    result: T.TraversalResult | None = None
    error: str | None = None
    seconds: float = 0.0


def run_safe(name: str, root: Node | None, collect: bool = True) -> SafeRun:
    func = T.TRAVERSALS[name]
    start = time.perf_counter()
    try:
        res = func(root, collect=collect)
    except RecursionError:
        return SafeRun(
            name, False,
            error=f"RecursionError: Python özyineleme sınırı ({sys.getrecursionlimit()}) aşıldı",
            seconds=time.perf_counter() - start,
        )
    return SafeRun(name, True, res, seconds=time.perf_counter() - start)


def _method(base: str, method: str) -> str:
    if method not in ("recursive", "iterative"):
        raise ValueError("method 'recursive' ya da 'iterative' olmalı")
    return f"{base}_{method}"


# ------------------------------------------------------------- dışa aktarma

def export_preorder(root: Node | None, method: str = "iterative") -> dict:
    """Ağacı preorder sıralı bir satır tablosuna çevirir (from_export ile geri kurulur)."""
    order = T.TRAVERSALS[_method("preorder", method)](root).order
    index = build_index(root)
    parent_of: dict = {}
    for node in index.values():
        if node.no is not None:
            parent_of[node.no.code] = (node.code, "no")
            parent_of[node.yes.code] = (node.code, "yes")
    rows = []
    for code in order:
        parent, side = parent_of.get(code, (None, None))
        rows.append({"code": code, "text": index[code].text, "parent": parent, "side": side})
    return {"format": EXPORT_FORMAT, "nodes": rows}


# ----------------------------------------------------------- sıralı raporlama

def inorder_report(root: Node | None, method: str = "iterative") -> list[dict]:
    """Koda göre sıralı rapor. Her satır: kod, tür, metin, derinlik."""
    order = T.TRAVERSALS[_method("inorder", method)](root).order
    index = build_index(root)
    depth = _depths(root)
    return [
        {"code": c, "kind": index[c].kind, "text": index[c].text, "depth": depth[c]}
        for c in order
    ]


def _depths(root: Node | None) -> dict:
    out: dict = {}
    if root is None:
        return out
    frontier = [(root, 0)]
    while frontier:
        node, d = frontier.pop()
        out[node.code] = d
        if node.no is not None:
            frontier.append((node.no, d + 1))
            frontier.append((node.yes, d + 1))
    return out


# --------------------------------------------------------------- güvenli silme

@dataclass
class DeleteReport:
    order: list = field(default_factory=list)
    deleted: int = 0
    invariant_ok: bool = True  # her düğüm silinirken çocukları önceden silinmiş miydi?


def safe_delete(root: Node | None, method: str = "iterative") -> DeleteReport:
    """Alt ağacı postorder sırada siler: önce çocuklar, sonra ebeveyn.
    Silme, düğümün bağlantılarını koparıp metnini temizlemek olarak modellenir."""
    order = T.TRAVERSALS[_method("postorder", method)](root).order
    index = build_index(root)
    deleted: set = set()
    report = DeleteReport()
    for code in order:
        node = index[code]
        if node.no is not None and not (node.no.code in deleted and node.yes.code in deleted):
            report.invariant_ok = False
        node.no = node.yes = None
        node.text = ""
        deleted.add(code)
        report.order.append(code)
    report.deleted = len(deleted)
    return report


def delete_branch(root: Node, code: int, method: str = "iterative") -> tuple[Node, DeleteReport]:
    """Bir menü dalını (alt ağacı) postorder ile siler ve yerine 'temsilciye aktar'
    yanıtı koyar; böylece ağaç tam (her soru iki dallı) kalır. Kök silinirse
    ağaç tek bir 'temsilciye aktar' yanıtına dönüşür."""
    if root.code == code:
        report = safe_delete(root, method)
        return Node(code, AGENT_TEXT), report
    parent, side = find_parent(root, code)
    if parent is None:
        raise KeyError(f"{code} kodlu düğüm bulunamadı")
    target = getattr(parent, side)
    report = safe_delete(target, method)
    setattr(parent, side, Node(code, AGENT_TEXT))
    return root, report


# ------------------------------------------------------------- menü seviyeleri

def menu_levels(root: Node | None) -> list[list[dict]]:
    res = T.level_order(root)
    index = build_index(root)
    return [
        [{"code": c, "kind": index[c].kind, "text": index[c].text} for c in level]
        for level in res.levels
    ]


# ------------------------------------------------------------- sohbet akışı

def chat_step(root: Node, path: list[str]) -> tuple[Node, list[tuple[Node, str]]]:
    """Kökten başlayıp verilen cevaplar ('e'/'h') dizisini izler.
    Dönen değer: (şu anki düğüm, [(sorulan düğüm, verilen cevap), ...])."""
    node = root
    history = []
    for answer in path:
        if node.kind == ANSWER:
            break
        if answer == "e":
            history.append((node, "Evet"))
            node = node.yes
        elif answer == "h":
            history.append((node, "Hayır"))
            node = node.no
        else:
            raise ValueError("Cevap 'e' (evet) ya da 'h' (hayır) olmalı")
    return node, history
