"""In-memory implementations of the repository interfaces.

Used by the unit tests: the same LibraryService runs against these without a
database. This is the main practical benefit of the Repository pattern here.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import Optional

from app.models import Book, Loan, Member
from app.repositories.base import BookRepository, LoanRepository, MemberRepository


class InMemoryBookRepository(BookRepository):
    def __init__(self):
        self.rows: dict[int, Book] = {}
        self.next_id = 1

    def list(self, search: Optional[str] = None) -> list[Book]:
        books = sorted(self.rows.values(), key=lambda b: b.title)
        if search:
            s = search.lower()
            books = [b for b in books if s in f"{b.title} {b.author} {b.isbn} {b.category}".lower()]
        return [replace(b) for b in books]

    def get(self, book_id: int) -> Optional[Book]:
        b = self.rows.get(book_id)
        return replace(b) if b else None

    def get_by_isbn(self, isbn: str) -> Optional[Book]:
        return next((replace(b) for b in self.rows.values() if b.isbn == isbn), None)

    def add(self, book: Book) -> Book:
        book.id, book.created_at = self.next_id, datetime.now()
        self.next_id += 1
        self.rows[book.id] = replace(book)
        return book

    def update(self, book: Book) -> None:
        self.rows[book.id] = replace(book)

    def delete(self, book_id: int) -> None:
        self.rows.pop(book_id, None)

    def adjust_available(self, book_id: int, delta: int) -> bool:
        b = self.rows.get(book_id)
        if b is None or not 0 <= b.copies_available + delta <= b.copies_total:
            return False
        b.copies_available += delta
        return True

    def count(self) -> int:
        return len(self.rows)


class InMemoryMemberRepository(MemberRepository):
    def __init__(self):
        self.rows: dict[int, Member] = {}
        self.next_id = 1

    def list(self, search: Optional[str] = None) -> list[Member]:
        members = sorted(self.rows.values(), key=lambda m: m.full_name)
        if search:
            s = search.lower()
            members = [m for m in members if s in f"{m.full_name} {m.email}".lower()]
        return [replace(m) for m in members]

    def get(self, member_id: int) -> Optional[Member]:
        m = self.rows.get(member_id)
        return replace(m) if m else None

    def get_by_email(self, email: str) -> Optional[Member]:
        return next((replace(m) for m in self.rows.values() if m.email.lower() == email.lower()), None)

    def add(self, member: Member) -> Member:
        member.id, member.joined_at = self.next_id, datetime.now()
        self.next_id += 1
        self.rows[member.id] = replace(member)
        return member

    def update(self, member: Member) -> None:
        self.rows[member.id] = replace(member)

    def delete(self, member_id: int) -> None:
        self.rows.pop(member_id, None)

    def count(self) -> int:
        return len(self.rows)


class InMemoryLoanRepository(LoanRepository):
    def __init__(self, books: InMemoryBookRepository, members: InMemoryMemberRepository):
        self.rows: dict[int, Loan] = {}
        self.next_id = 1
        self.books, self.members = books, members

    def _view(self, loan: Loan) -> Loan:
        out = replace(loan)
        book, member = self.books.rows.get(loan.book_id), self.members.rows.get(loan.member_id)
        out.book_title = book.title if book else ""
        out.member_name = member.full_name if member else ""
        return out

    def _sorted(self, loans) -> list[Loan]:
        return [self._view(l) for l in sorted(loans, key=lambda l: (l.returned_on is not None, l.due_on, l.id))]

    def list(self, active_only: bool = False) -> list[Loan]:
        return self._sorted(l for l in self.rows.values() if l.is_active or not active_only)

    def get(self, loan_id: int) -> Optional[Loan]:
        l = self.rows.get(loan_id)
        return self._view(l) if l else None

    def add(self, loan: Loan) -> Loan:
        loan.id = self.next_id
        self.next_id += 1
        self.rows[loan.id] = replace(loan)
        return loan

    def mark_returned(self, loan_id: int, returned_on) -> None:
        self.rows[loan_id].returned_on = returned_on

    def active_for_member(self, member_id: int) -> list[Loan]:
        return self._sorted(l for l in self.rows.values() if l.member_id == member_id and l.is_active)

    def for_member(self, member_id: int) -> list[Loan]:
        return self._sorted(l for l in self.rows.values() if l.member_id == member_id)

    def active_count_for_book(self, book_id: int) -> int:
        return sum(1 for l in self.rows.values() if l.book_id == book_id and l.is_active)

    def count_any_for_book(self, book_id: int) -> int:
        return sum(1 for l in self.rows.values() if l.book_id == book_id)

    def count_any_for_member(self, member_id: int) -> int:
        return sum(1 for l in self.rows.values() if l.member_id == member_id)
