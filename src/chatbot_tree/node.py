"""Chatbot karar ağacının düğüm yapısı.

Kural: her düğüm ya bir SORU (iki çocuğu vardır) ya da bir YANIT (yapraktır).
- ``no``  (sol çocuk)  : kullanıcı "Hayır" dediğinde gidilen düğüm
- ``yes`` (sağ çocuk)  : kullanıcı "Evet" dediğinde gidilen düğüm

Düğüm kodları (``code``) ağaç tasarlanırken "hayır dalı < soru < evet dalı"
kuralıyla verilir. Bu sayede inorder gezinme, ayrıca sıralama yapmadan
kodlara göre artan sırada bir rapor üretir.
"""

from __future__ import annotations

QUESTION = "soru"
ANSWER = "yanit"


class Node:
    __slots__ = ("code", "text", "no", "yes")

    def __init__(self, code: int, text: str, no: "Node | None" = None, yes: "Node | None" = None) -> None:
        self.code = code
        self.text = text
        self.no = no   # sol çocuk
        self.yes = yes  # sağ çocuk

    @property
    def left(self) -> "Node | None":
        return self.no

    @property
    def right(self) -> "Node | None":
        return self.yes

    @property
    def kind(self) -> str:
        return ANSWER if self.no is None and self.yes is None else QUESTION

    def is_leaf(self) -> bool:
        return self.no is None and self.yes is None

    def __repr__(self) -> str:  # pragma: no cover - hata ayıklama yardımı
        return f"Node({self.code}, {self.kind}, {self.text[:30]!r})"
