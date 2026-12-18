"""BLM203-31 test senaryoları.

Test adlarındaki T-xx numaraları rapordaki test tablosuyla birebir eşleşir.
Çalıştırma:  python -m pytest -v
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import pytest

from chatbot_tree import operations as ops
from chatbot_tree import traversals as T
from chatbot_tree import tree as TR
from chatbot_tree.node import Node
from chatbot_tree.structures import EmptyStructureError, Queue, Stack

DATA = Path(__file__).resolve().parents[1] / "data" / "bank_chatbot.json"
PAIRS = [("preorder_recursive", "preorder_iterative"),
         ("inorder_recursive", "inorder_iterative"),
         ("postorder_recursive", "postorder_iterative")]


@pytest.fixture
def bank():
    return TR.load_nested_file(DATA)


def small_tree():
    #        4
    #      /   \
    #     2     6         (sol = hayır, sağ = evet)
    #    / \   / \
    #   1   3 5   7
    return Node(4, "K", Node(2, "A", Node(1, "a"), Node(3, "b")),
                Node(6, "B", Node(5, "c"), Node(7, "d")))


# ------------------------------------------------------------ normal girdiler

def test_T01_small_tree_all_four_traversals():
    root = small_tree()
    expected = {
        "preorder": [4, 2, 1, 3, 6, 5, 7],
        "inorder": [1, 2, 3, 4, 5, 6, 7],
        "postorder": [1, 3, 2, 5, 7, 6, 4],
    }
    for base, order in expected.items():
        assert T.TRAVERSALS[f"{base}_recursive"](root).order == order
        assert T.TRAVERSALS[f"{base}_iterative"](root).order == order
    res = T.level_order(root)
    assert res.order == [4, 2, 6, 1, 3, 5, 7]
    assert res.levels == [[4], [2, 6], [1, 3, 5, 7]]


def test_T02_bank_preorder_export_order(bank):
    expected = [16, 8, 4, 2, 1, 3, 6, 5, 7, 12, 10, 9, 11, 14, 13, 15,
                24, 20, 18, 17, 19, 22, 21, 23, 26, 25, 27]
    assert T.preorder_recursive(bank).order == expected
    assert T.preorder_iterative(bank).order == expected


def test_T03_bank_inorder_report_is_sorted(bank):
    for method in ("recursive", "iterative"):
        codes = [row["code"] for row in ops.inorder_report(bank, method)]
        assert codes == list(range(1, 28))


def test_T04_bank_menu_levels(bank):
    levels = ops.menu_levels(bank)
    assert [len(level) for level in levels] == [1, 2, 4, 8, 12]
    assert levels[0][0]["text"].startswith("Sorununuz bir banka kartı")
    assert all(item["kind"] == "yanit" for item in levels[-1])


def test_T05_recursive_equals_iterative_on_random_trees():
    rng = random.Random(2026)
    for _ in range(60):
        n = rng.randrange(1, 801, 2)
        root = TR.generate_random(n, seed=rng.randrange(10**6))
        for rec, it in PAIRS:
            r1, r2 = T.TRAVERSALS[rec](root), T.TRAVERSALS[it](root)
            assert r1.order == r2.order
            assert r1.metrics.visited == r2.metrics.visited == n
        assert sorted(T.level_order(root).order) == list(range(1, n + 1))


def test_T06_export_import_roundtrip(bank):
    exported = ops.export_preorder(bank)
    text = json.dumps(exported, ensure_ascii=False)
    rebuilt = TR.from_export(json.loads(text))
    for name in T.TRAVERSALS:
        assert T.TRAVERSALS[name](rebuilt).order == T.TRAVERSALS[name](bank).order
    assert TR.to_nested(rebuilt) == TR.to_nested(bank)
    # recursive ve iterative dışa aktarım aynı tabloyu üretir
    assert ops.export_preorder(bank, "recursive") == exported


def test_T07_safe_delete_postorder_children_first(bank):
    expected_order = T.postorder_iterative(bank).order
    report = ops.safe_delete(bank)
    assert report.order == expected_order
    assert report.deleted == 27
    assert report.invariant_ok
    assert bank.is_leaf() and bank.text == ""


def test_T08_chat_flow_reaches_answer(bank):
    node, history = ops.chat_step(bank, list("eee"))
    assert node.kind == "yanit"
    assert node.text.startswith("Kartınız geçici olarak kapatıldı")
    assert [a for _, a in history] == ["Evet", "Evet", "Evet"]
    node, _ = ops.chat_step(bank, list("hh"))
    assert node.text == "Kredi veya kredi başvurusuyla mı ilgili?"


# --------------------------------------------------------------- sınır durumlar

def test_T09_empty_tree():
    for name, func in T.TRAVERSALS.items():
        res = func(None)
        assert res.order == [] and res.metrics.visited == 0
    assert TR.height(None) == -1 and TR.size(None) == 0


def test_T10_single_node_tree():
    root = Node(1, "Tek yanıt")
    for name, func in T.TRAVERSALS.items():
        res = func(root)
        assert res.order == [1]
        assert res.metrics.max_aux == 1
    assert TR.height(root) == 0


def test_T11_deep_chain_recursive_crashes_iterative_survives():
    deep = TR.generate_skewed(5001, "no")  # yükseklik 2500 > sınır (1000)
    assert TR.height(deep) == 2500
    for rec, it in PAIRS:
        with pytest.raises(RecursionError):
            T.TRAVERSALS[rec](deep)
        res = T.TRAVERSALS[it](deep)
        assert res.metrics.visited == 5001
        run = ops.run_safe(rec, deep)
        assert not run.ok and "RecursionError" in run.error
    assert T.level_order(deep).metrics.visited == 5001


def test_T12_auxiliary_memory_matches_theory():
    balanced = TR.generate_balanced(1023)        # h = 9, en geniş seviye = 512
    assert T.inorder_recursive(balanced).metrics.max_depth == 10
    for name in ("preorder_iterative", "inorder_iterative", "postorder_iterative"):
        assert T.TRAVERSALS[name](balanced).metrics.max_aux == 10   # O(h)
    assert T.level_order(balanced).metrics.max_aux == 512           # O(w)

    left = TR.generate_skewed(1001, "no")          # hayır zinciri, h = 500
    right = TR.generate_skewed(1001, "yes")        # evet zinciri, h = 500
    assert T.inorder_iterative(left).metrics.max_aux == 501
    assert T.inorder_iterative(right).metrics.max_aux == 2
    assert T.preorder_iterative(right).metrics.max_aux == 2
    assert T.postorder_iterative(right).metrics.max_aux == 501
    assert T.level_order(left).metrics.max_aux <= 3


def test_T13_delete_branch_keeps_tree_full(bank):
    root, report = ops.delete_branch(bank, 24)
    assert report.deleted == 11 and report.invariant_ok
    replaced = TR.build_index(root)[24]
    assert replaced.is_leaf() and replaced.text == ops.AGENT_TEXT
    for node in TR.build_index(root).values():
        assert (node.no is None) == (node.yes is None)
    remaining = TR.size(root)
    root2, report2 = ops.delete_branch(root, root.code)
    assert root2.is_leaf() and report2.deleted == remaining == 17
    with pytest.raises(KeyError):
        ops.delete_branch(TR.load_nested_file(DATA), 999)


# ---------------------------------------------------------------- hatalı girdiler

def test_T14_nested_json_missing_branch_rejected():
    with pytest.raises(TR.TreeFormatError, match="eksik dal"):
        TR.from_nested({"text": "Soru?", "yes": {"text": "Yanıt"}})
    with pytest.raises(TR.TreeFormatError, match="boş olamaz"):
        TR.from_nested({"text": "  "})
    with pytest.raises(TR.TreeFormatError):
        TR.from_nested(["liste", "değil", "nesne"])


@pytest.mark.parametrize("rows, message", [
    ([{"code": 2, "text": "Soru?", "parent": None, "side": None},
      {"code": 3, "text": "E", "parent": 2, "side": "yes"},
      {"code": 1, "text": "H", "parent": 9, "side": "no"}], "henüz tanımlanmamış"),
    ([{"code": 2, "text": "Soru?", "parent": None, "side": None},
      {"code": 2, "text": "Tekrar", "parent": 2, "side": "no"}], "tekrarlanan"),
    ([{"code": 2, "text": "Soru?", "parent": None, "side": None},
      {"code": 1, "text": "H", "parent": 2, "side": "no"},
      {"code": 0, "text": "H2", "parent": 2, "side": "no"}], "zaten dolu"),
    ([{"code": 1, "text": "A", "parent": None, "side": None},
      {"code": 2, "text": "B", "parent": None, "side": None}], "birden fazla kök"),
    ([{"code": 2, "text": "Soru?", "parent": None, "side": None},
      {"code": 1, "text": "H", "parent": 2, "side": "no"}], "dalı eksik"),
    ([{"code": 2, "text": "Soru?", "parent": None, "side": None},
      {"code": 1, "text": "H", "parent": 2, "side": "sol"}], "'side'"),
], ids=["ebeveyn-tanimsiz", "tekrar-kod", "dal-dolu", "iki-kok", "eksik-dal", "gecersiz-taraf"])
def test_T15_corrupted_export_table_rejected(rows, message):
    with pytest.raises(TR.TreeFormatError, match=message):
        TR.from_export({"format": TR.EXPORT_FORMAT, "nodes": rows})


def test_T16_invalid_files_and_codes_rejected(tmp_path):
    bad = tmp_path / "bozuk.json"
    bad.write_text('{"text": "Soru?", "no": ', encoding="utf-8")
    with pytest.raises(TR.TreeFormatError, match="Geçersiz JSON"):
        TR.load_nested_file(bad)
    with pytest.raises(TR.TreeFormatError, match="tam sayı"):
        TR.from_nested({"code": "bir", "text": "Yanıt"})
    with pytest.raises(TR.TreeFormatError, match="kodu sırası bozuk"):
        TR.from_nested({"code": 1, "text": "Soru?",
                        "no": {"code": 2, "text": "H"}, "yes": {"code": 3, "text": "E"}})
    with pytest.raises(TR.TreeFormatError, match="Beklenen biçim"):
        TR.from_export({"nodes": []})


def test_T17_invalid_parameters_rejected(bank):
    with pytest.raises(ValueError):
        TR.generate_balanced(10)  # çift sayı: tam ağaç olamaz
    with pytest.raises(ValueError):
        ops.chat_step(bank, ["x"])
    with pytest.raises(ValueError):
        ops.inorder_report(bank, "hizli")


def test_T18_stack_and_queue_behaviour():
    s, q = Stack(), Queue()
    for i in range(5):
        s.push(i)
        q.enqueue(i)
    assert [s.pop() for _ in range(5)] == [4, 3, 2, 1, 0]       # LIFO
    assert [q.dequeue() for _ in range(5)] == [0, 1, 2, 3, 4]   # FIFO
    assert s.max_size == q.max_size == 5
    with pytest.raises(EmptyStructureError):
        s.pop()
    with pytest.raises(EmptyStructureError):
        q.dequeue()
    q.enqueue("x")
    assert q.peek() == "x" and len(q) == 1


def test_T19_web_interface_reports_crash_and_bad_input():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import app as web
    client = web.app.test_client()
    page = client.get("/gezinmeler?source=sentetik&shape=sola_carpik&n=5001").get_data(as_text=True)
    assert "Çöktü" in page and "RecursionError" in page
    page = client.get("/gezinmeler?source=sentetik&shape=dengeli&n=abc").get_data(as_text=True)
    assert "tam sayı olmalı" in page
    assert client.get("/?p=eee").status_code == 200
    export = client.get("/agac/disa-aktar").get_json()
    assert export["format"] == TR.EXPORT_FORMAT and len(export["nodes"]) == 27
