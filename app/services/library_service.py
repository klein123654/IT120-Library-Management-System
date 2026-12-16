"""Business rules of the library.

LibraryService receives its repositories from outside (dependency injection).
It only knows the abstract interfaces in repositories/base.py, so it works the
same with PostgreSQL in Docker and with the in-memory repositories in tests.
"""
from contextlib import nullcontext
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable, Optional

from app.models import Book, Loan, Member
from app.repositories.base import BookRepository, LoanRepository, MemberRepository


class LibraryError(ValueError):
    """A rule was broken; the message is safe to show to the user."""


@dataclass
class DashboardStats:
    total_books: int
    total_copies: int
    copies_on_loan: int
    total_members: int
    active_loans: int
    overdue_loans: list[Loan]


class LibraryService:
    def __init__(
        self,
        books: BookRepository,
        members: MemberRepository,
        loans: LoanRepository,
        transaction: Callable = nullcontext,
        loan_days: int = 14,
        max_loans_per_member: int = 3,
        today: Callable[[], date] = date.today,
    ):
        self.books = books
        self.members = members
        self.loans = loans
        self.transaction = transaction
        self.loan_days = loan_days
        self.max_loans = max_loans_per_member
        self.today = today

    # ---------- books ----------
    def list_books(self, search: Optional[str] = None) -> list[Book]:
        return self.books.list(search)

    def get_book(self, book_id: int) -> Book:
        book = self.books.get(book_id)
        if book is None:
            raise LibraryError("Book not found.")
        return book

    def add_book(self, title: str, author: str, isbn: str, category: str, copies: int) -> Book:
        title, author, isbn, category = _clean(title), _clean(author), _clean(isbn), _clean(category) or "General"
        _require(title and author and isbn, "Title, author and ISBN are required.")
        _require(copies >= 1, "A book needs at least 1 copy.")
        _require(self.books.get_by_isbn(isbn) is None, f"A book with ISBN {isbn} already exists.")
        with self.transaction():
            return self.books.add(Book(title, author, isbn, category, copies, copies))

    def update_book(self, book_id: int, title: str, author: str, isbn: str, category: str, copies: int) -> None:
        book = self.get_book(book_id)
        title, author, isbn, category = _clean(title), _clean(author), _clean(isbn), _clean(category) or "General"
        _require(title and author and isbn, "Title, author and ISBN are required.")
        other = self.books.get_by_isbn(isbn)
        _require(other is None or other.id == book_id, f"A book with ISBN {isbn} already exists.")
        on_loan = self.loans.active_count_for_book(book_id)
        _require(copies >= max(1, on_loan), f"Copies cannot be lower than the {on_loan} currently on loan (minimum 1).")
        book.title, book.author, book.isbn, book.category = title, author, isbn, category
        book.copies_total = copies
        book.copies_available = copies - on_loan
        with self.transaction():
            self.books.update(book)

    def delete_book(self, book_id: int) -> None:
        self.get_book(book_id)
        _require(self.loans.count_any_for_book(book_id) == 0,
                 "This book has loan records and cannot be deleted.")
        with self.transaction():
            self.books.delete(book_id)

    # ---------- members ----------
    def list_members(self, search: Optional[str] = None) -> list[Member]:
        return self.members.list(search)

    def get_member(self, member_id: int) -> Member:
        member = self.members.get(member_id)
        if member is None:
            raise LibraryError("Member not found.")
        return member

    def register_member(self, full_name: str, email: str, phone: str) -> Member:
        full_name, email, phone = _clean(full_name), _clean(email).lower(), _clean(phone)
        _require(full_name and email, "Name and email are required.")
        _require("@" in email, "Enter a valid email address.")
        _require(self.members.get_by_email(email) is None, f"{email} is already registered.")
        with self.transaction():
            return self.members.add(Member(full_name, email, phone))

    def update_member(self, member_id: int, full_name: str, email: str, phone: str) -> None:
        member = self.get_member(member_id)
        full_name, email, phone = _clean(full_name), _clean(email).lower(), _clean(phone)
        _require(full_name and email, "Name and email are required.")
        _require("@" in email, "Enter a valid email address.")
        other = self.members.get_by_email(email)
        _require(other is None or other.id == member_id, f"{email} is already registered.")
        member.full_name, member.email, member.phone = full_name, email, phone
        with self.transaction():
            self.members.update(member)

    def delete_member(self, member_id: int) -> None:
        self.get_member(member_id)
        _require(self.loans.count_any_for_member(member_id) == 0,
                 "This member has loan records and cannot be deleted.")
        with self.transaction():
            self.members.delete(member_id)

    def member_loans(self, member_id: int) -> list[Loan]:
        return self.loans.for_member(member_id)

    # ---------- loans ----------
    def list_loans(self, active_only: bool = False) -> list[Loan]:
        return self.loans.list(active_only)

    def borrow_book(self, book_id: int, member_id: int) -> Loan:
        book = self.get_book(book_id)
        self.get_member(member_id)
        _require(book.copies_available > 0, f'No copies of "{book.title}" are available.')
        active = self.loans.active_for_member(member_id)
        _require(len(active) < self.max_loans,
                 f"This member already has {len(active)} books (limit is {self.max_loans}).")
        _require(all(l.book_id != book_id for l in active), "This member already has this book.")
        today = self.today()
        with self.transaction():
            # Both changes succeed together or not at all.
            _require(self.books.adjust_available(book_id, -1), f'No copies of "{book.title}" are available.')
            return self.loans.add(Loan(book_id, member_id, today, today + timedelta(days=self.loan_days)))

    def return_book(self, loan_id: int) -> Loan:
        loan = self.loans.get(loan_id)
        _require(loan is not None, "Loan not found.")
        _require(loan.is_active, "This book was already returned.")
        with self.transaction():
            self.loans.mark_returned(loan_id, self.today())
            self.books.adjust_available(loan.book_id, +1)
        return self.loans.get(loan_id)

    # ---------- dashboard ----------
    def dashboard(self) -> DashboardStats:
        books = self.books.list()
        active = self.loans.list(active_only=True)
        today = self.today()
        return DashboardStats(
            total_books=len(books),
            total_copies=sum(b.copies_total for b in books),
            copies_on_loan=sum(b.copies_on_loan for b in books),
            total_members=self.members.count(),
            active_loans=len(active),
            overdue_loans=[l for l in active if l.is_overdue(today)],
        )


def _clean(value) -> str:
    return (value or "").strip()


def _require(condition, message: str) -> None:
    if not condition:
        raise LibraryError(message)
