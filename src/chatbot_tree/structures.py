"""Gezinmelerde kullanılan yardımcı veri yapıları (sıfırdan yazılmıştır).

- Stack  : dizi (Python list) tabanlı yığın. push/pop/peek O(1) (amortize).
- Queue  : tek yönlü bağlı liste tabanlı kuyruk. enqueue/dequeue O(1).

İki yapı da deney için ulaşılan en büyük boyutu (``max_size``) kaydeder;
bu değer gezinmelerin yardımcı bellek kullanımının doğrudan ölçüsüdür.
"""

from __future__ import annotations


class EmptyStructureError(IndexError):
    """Boş yığından/kuyruktan eleman alınmaya çalışıldığında fırlatılır."""


class Stack:
    __slots__ = ("_items", "max_size")

    def __init__(self) -> None:
        self._items: list = []
        self.max_size = 0

    def push(self, item) -> None:
        self._items.append(item)
        if len(self._items) > self.max_size:
            self.max_size = len(self._items)

    def pop(self):
        if not self._items:
            raise EmptyStructureError("Boş yığından pop yapılamaz")
        return self._items.pop()

    def peek(self):
        if not self._items:
            raise EmptyStructureError("Boş yığında peek yapılamaz")
        return self._items[-1]

    def is_empty(self) -> bool:
        return not self._items

    def __len__(self) -> int:
        return len(self._items)


class _QNode:
    __slots__ = ("value", "next")

    def __init__(self, value) -> None:
        self.value = value
        self.next: _QNode | None = None


class Queue:
    __slots__ = ("_head", "_tail", "_size", "max_size")

    def __init__(self) -> None:
        self._head: _QNode | None = None
        self._tail: _QNode | None = None
        self._size = 0
        self.max_size = 0

    def enqueue(self, item) -> None:
        node = _QNode(item)
        if self._tail is None:
            self._head = self._tail = node
        else:
            self._tail.next = node
            self._tail = node
        self._size += 1
        if self._size > self.max_size:
            self.max_size = self._size

    def dequeue(self):
        if self._head is None:
            raise EmptyStructureError("Boş kuyruktan dequeue yapılamaz")
        node = self._head
        self._head = node.next
        if self._head is None:
            self._tail = None
        self._size -= 1
        return node.value

    def peek(self):
        if self._head is None:
            raise EmptyStructureError("Boş kuyrukta peek yapılamaz")
        return self._head.value

    def is_empty(self) -> bool:
        return self._size == 0

    def __len__(self) -> int:
        return self._size
