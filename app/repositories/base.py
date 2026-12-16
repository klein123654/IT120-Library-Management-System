"""Repository interfaces (the "contract").

The Repository pattern puts every data-access operation behind an interface.
The service layer and the routes depend only on these abstract classes, never
on SQL or on PostgreSQL. Two implementations exist:

  * postgres.py - the real one, used in the Docker container
  * memory.py   - an in-memory one, used by the unit tests

Swapping one for the other needs no change to the business logic.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from app.models import Book, Loan, Member


class BookRepository(ABC):
    @abstractmethod
    def list(self, search: Optional[str] = None) -> list[Book]: ...

    @abstractmethod
    def get(self, book_id: int) -> Optional[Book]: ...

    @abstractmethod
    def get_by_isbn(self, isbn: str) -> Optional[Book]: ...

    @abstractmethod
    def add(self, book: Book) -> Book: ...

    @abstractmethod
    def update(self, book: Book) -> None: ...

    @abstractmethod
    def delete(self, book_id: int) -> None: ...

    @abstractmethod
    def adjust_available(self, book_id: int, delta: int) -> bool:
        """Add delta to copies_available. Returns False if it would go out of range."""

    @abstractmethod
    def count(self) -> int: ...


class MemberRepository(ABC):
    @abstractmethod
    def list(self, search: Optional[str] = None) -> list[Member]: ...

    @abstractmethod
    def get(self, member_id: int) -> Optional[Member]: ...

    @abstractmethod
    def get_by_email(self, email: str) -> Optional[Member]: ...

    @abstractmethod
    def add(self, member: Member) -> Member: ...

    @abstractmethod
    def update(self, member: Member) -> None: ...

    @abstractmethod
    def delete(self, member_id: int) -> None: ...

    @abstractmethod
    def count(self) -> int: ...


class LoanRepository(ABC):
    @abstractmethod
    def list(self, active_only: bool = False) -> list[Loan]: ...

    @abstractmethod
    def get(self, loan_id: int) -> Optional[Loan]: ...

    @abstractmethod
    def add(self, loan: Loan) -> Loan: ...

    @abstractmethod
    def mark_returned(self, loan_id: int, returned_on) -> None: ...

    @abstractmethod
    def active_for_member(self, member_id: int) -> list[Loan]: ...

    @abstractmethod
    def for_member(self, member_id: int) -> list[Loan]: ...

    @abstractmethod
    def active_count_for_book(self, book_id: int) -> int: ...

    @abstractmethod
    def count_any_for_book(self, book_id: int) -> int: ...

    @abstractmethod
    def count_any_for_member(self, member_id: int) -> int: ...
