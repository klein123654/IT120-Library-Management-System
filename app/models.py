"""Plain data objects passed between layers.

Repositories return these instead of raw database rows, so routes and services
never depend on how the data is stored.
"""
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional


@dataclass
class Book:
    title: str
    author: str
    isbn: str
    category: str = "General"
    copies_total: int = 1
    copies_available: int = 1
    id: Optional[int] = None
    created_at: Optional[datetime] = None

    @property
    def copies_on_loan(self) -> int:
        return self.copies_total - self.copies_available


@dataclass
class Member:
    full_name: str
    email: str
    phone: str = ""
    id: Optional[int] = None
    joined_at: Optional[datetime] = None


@dataclass
class Loan:
    book_id: int
    member_id: int
    borrowed_on: date
    due_on: date
    returned_on: Optional[date] = None
    id: Optional[int] = None
    # Filled in by repositories for display (joined from books/members).
    book_title: str = field(default="", compare=False)
    member_name: str = field(default="", compare=False)

    @property
    def is_active(self) -> bool:
        return self.returned_on is None

    def is_overdue(self, today: date) -> bool:
        return self.is_active and today > self.due_on
