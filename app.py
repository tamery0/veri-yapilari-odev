"""Chatbot Karar Ağacı – web arayüzü (Flask).

Çalıştırma:  python app.py   ->  http://127.0.0.1:5000
"""

from __future__ import annotations

import io
import json
import sys
import threading
from pathlib import Path

from flask import Flask, Response, redirect, render_template, request, url_for

ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from chatbot_tree import operations as ops  # noqa: E402
from chatbot_tree import traversals as T  # noqa: E402
from chatbot_tree import tree as TR  # noqa: E402
from chatbot_tree.structures import Stack  # noqa: E402

DATA_FILE = ROOT_DIR / "data" / "bank_chatbot.json"
RESULTS_DIR = ROOT_DIR / "experiments" / "results"
MAX_GENERATED = 200_001
PREVIEW = 40

app = Flask(__name__, template_folder="web/templates", static_folder="web/static")
_lock = threading.Lock()
_state = {"root": TR.load_nested_file(DATA_FILE), "message": None}


def current_root():
    return _state["root"]


def flash(msg: str, kind: str = "ok") -> None:
    _state["message"] = (kind, msg)


def pop_message():
    msg, _state["message"] = _state["message"], None
    return msg


def tree_rows(root, limit: int = 400):
    """Ağacı ekranda göstermek için iteratif preorder ile satırlara çevirir."""
    rows = []
    stack = Stack()
    if root is not None:
        stack.push((root, 0, None))
    while not stack.is_empty() and len(rows) < limit:
        node, depth, edge = stack.pop()
        rows.append({"node": node, "depth": depth, "edge": edge})
        if node.no is not None:
            stack.push((node.yes, depth + 1, "Evet"))
            stack.push((node.no, depth + 1, "Hayır"))
    return rows


@app.context_processor
def inject_globals():
    return {"nav": request.endpoint}


# ------------------------------------------------------------------ sohbet

@app.route("/")
def chat():
    path = [c for c in request.args.get("p", "") if c in "eh"]
    root = current_root()
    node, history = ops.chat_step(root, path)
    return render_template("chat.html", node=node, history=history, path="".join(path))


# ------------------------------------------------------------- ağaç işlemleri

@app.route("/agac")
def tree_page():
    root = current_root()
    method = request.args.get("method", "iterative")
    return render_template(
        "tree.html",
        rows=tree_rows(root),
        size=TR.size(root),
        height=TR.height(root),
        report=ops.inorder_report(root, method),
        levels=ops.menu_levels(root),
        method=method,
        message=pop_message(),
    )


@app.route("/agac/disa-aktar")
def export_tree():
    method = request.args.get("method", "iterative")
    data = ops.export_preorder(current_root(), method)
    body = json.dumps(data, ensure_ascii=False, indent=2)
    return Response(
        body,
        mimetype="application/json",
        headers={"Content-Disposition": "attachment; filename=chatbot_preorder.json"},
    )


@app.route("/agac/ice-aktar", methods=["POST"])
def import_tree():
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        flash("Lütfen bir JSON dosyası seçin.", "err")
        return redirect(url_for("tree_page"))
    try:
        data = json.load(io.TextIOWrapper(upload.stream, encoding="utf-8"))
        if isinstance(data, dict) and data.get("format") == TR.EXPORT_FORMAT:
            root = TR.from_export(data)
        else:
            root = TR.from_nested(data)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        flash(f"Geçersiz JSON dosyası: {exc}", "err")
        return redirect(url_for("tree_page"))
    except RecursionError:
        flash("JSON çok derin iç içe; lütfen preorder tablo biçimini kullanın.", "err")
        return redirect(url_for("tree_page"))
    except TR.TreeFormatError as exc:
        flash(f"Ağaç reddedildi: {exc}", "err")
        return redirect(url_for("tree_page"))
    with _lock:
        _state["root"] = root
    flash(f"Ağaç içe aktarıldı: {TR.size(root)} düğüm, yükseklik {TR.height(root)}.")
    return redirect(url_for("tree_page"))


@app.route("/agac/sil", methods=["POST"])
def delete_branch():
    method = request.form.get("method", "iterative")
    try:
        code = int(request.form.get("code", ""))
    except ValueError:
        flash("Geçerli bir düğüm kodu girin.", "err")
        return redirect(url_for("tree_page"))
    with _lock:
        try:
            new_root, report = ops.delete_branch(current_root(), code, method)
        except KeyError as exc:
            flash(str(exc.args[0]), "err")
            return redirect(url_for("tree_page"))
        _state["root"] = new_root
    status = "korundu" if report.invariant_ok else "BOZULDU"
    flash(
        f"{code} kodlu dal postorder ile silindi ({report.deleted} düğüm). "
        f"Silme sırası: {', '.join(map(str, report.order[:30]))}"
        f"{' …' if len(report.order) > 30 else ''}. "
        f"'Önce çocuklar' kuralı {status}. Dalın yerine temsilciye aktarma yanıtı kondu."
    )
    return redirect(url_for("tree_page"))


@app.route("/agac/sifirla", methods=["POST"])
def reset_tree():
    with _lock:
        _state["root"] = TR.load_nested_file(DATA_FILE)
    flash("Örnek banka ağacı yeniden yüklendi.")
    return redirect(url_for("tree_page"))


# --------------------------------------------------------- gezinme laboratuvarı

@app.route("/gezinmeler")
def lab():
    source = request.args.get("source", "banka")
    shape = request.args.get("shape", "sola_carpik")
    error = None
    try:
        n = int(request.args.get("n", "5001"))
    except ValueError:
        n, error = 5001, "Düğüm sayısı bir tam sayı olmalı."

    if source == "banka":
        root = current_root()
    else:
        if n < 1 or n > MAX_GENERATED:
            error = f"Düğüm sayısı 1 ile {MAX_GENERATED:,} arasında olmalı.".replace(",", ".")
            n = min(max(n, 1), MAX_GENERATED)
        if n % 2 == 0:
            n += 1
            error = (error or "") + f" Tam karar ağacı tek sayıda düğüm gerektirir; n = {n} kullanıldı."
        root = TR.GENERATORS[shape](n)

    runs = [ops.run_safe(name, root) for name in T.TRAVERSALS]
    by_name = {r.name: r for r in runs}
    checks = []
    for base in ("preorder", "inorder", "postorder"):
        rec, it = by_name[f"{base}_recursive"], by_name[f"{base}_iterative"]
        if rec.ok and it.ok:
            checks.append((base, rec.result.order == it.result.order, None))
        else:
            checks.append((base, None, "Özyinelemeli sürüm çöktüğü için karşılaştırılamadı"))

    return render_template(
        "lab.html",
        runs=runs,
        labels=T.LABELS,
        checks=checks,
        source=source,
        shape=shape,
        n=n,
        shapes=TR.SHAPE_LABELS,
        size=TR.size(root),
        height=TR.height(root),
        width=TR.max_width(root),
        limit=sys.getrecursionlimit(),
        preview=PREVIEW,
        error=error.strip() if error else None,
    )


# ------------------------------------------------------------- deney sonuçları

@app.route("/deney")
def experiments():
    summary = RESULTS_DIR / "summary.csv"
    rows = []
    if summary.exists():
        import csv
        with summary.open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
    figures = sorted(p.name for p in RESULTS_DIR.glob("*.png")) if RESULTS_DIR.exists() else []
    return render_template("experiments.html", rows=rows, figures=figures, labels=T.LABELS,
                           shapes=TR.SHAPE_LABELS)


@app.route("/deney/sekil/<name>")
def figure(name: str):
    path = (RESULTS_DIR / name).resolve()
    if path.parent != RESULTS_DIR.resolve() or path.suffix != ".png" or not path.exists():
        return Response("Bulunamadı", status=404)
    return Response(path.read_bytes(), mimetype="image/png")


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=5000)
