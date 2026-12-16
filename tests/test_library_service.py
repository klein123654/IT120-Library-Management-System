"""Unit tests for the business rules.

The service runs on the in-memory repositories, so no database or Docker is
needed: this is the Repository pattern making the code testable.
Run with:  python -m pytest
"""
from datetime import date

import pytest

from app.repositories import InMemoryBookRepository, InMemoryLoanRepository, InMemoryMemberRepository
from app.services import LibraryError, LibraryService

TODAY = date(2026, 12, 16)


@pytest.fixture
def clock():
    return {"today": TODAY}


@pytest.fixture
def service(clock):
    books = InMemoryBookRepository()
    members = InMemoryMemberRepository()
    loans = InMemoryLoanRepository(books, members)
    return LibraryService(books, members, loans, loan_days=14, max_loans_per_member=2,
                          today=lambda: clock["today"])


@pytest.fixture
def book(service):
    return service.add_book("Clean Code", "Robert C. Martin", "9780132350884", "Programming", 1)


@pytest.fixture
def member(service):
    return service.register_member("Maria Santos", "maria@example.com", "")


def test_borrow_sets_due_date_and_takes_a_copy(service, book, member):
    loan = service.borrow_book(book.id, member.id)
    assert loan.due_on == date(2026, 12, 30)
    assert service.get_book(book.id).copies_available == 0


def test_cannot_borrow_when_no_copies_left(service, book, member):
    other = service.register_member("Juan dela Cruz", "juan@example.com", "")
    service.borrow_book(book.id, member.id)
    with pytest.raises(LibraryError, match="No copies"):
        service.borrow_book(book.id, other.id)


def test_member_loan_limit(service, member):
    ids = [service.add_book(f"Book {i}", "A", f"isbn-{i}", "", 1).id for i in range(3)]
    service.borrow_book(ids[0], member.id)
    service.borrow_book(ids[1], member.id)
    with pytest.raises(LibraryError, match="limit is 2"):
        service.borrow_book(ids[2], member.id)


def test_return_gives_the_copy_back(service, book, member):
    loan = service.borrow_book(book.id, member.id)
    returned = service.return_book(loan.id)
    assert returned.returned_on == TODAY
    assert service.get_book(book.id).copies_available == 1
    with pytest.raises(LibraryError, match="already returned"):
        service.return_book(loan.id)


def test_overdue_loans_show_on_dashboard(service, book, member, clock):
    service.borrow_book(book.id, member.id)
    assert service.dashboard().overdue_loans == []
    clock["today"] = date(2027, 1, 5)  # 6 days after the due date
    assert len(service.dashboard().overdue_loans) == 1


def test_duplicate_isbn_and_email_are_rejected(service, book, member):
    with pytest.raises(LibraryError, match="already exists"):
        service.add_book("Copy", "X", book.isbn, "", 1)
    with pytest.raises(LibraryError, match="already registered"):
        service.register_member("Someone", "MARIA@example.com", "")


def test_cannot_reduce_copies_below_those_on_loan(service, member):
    b = service.add_book("Docker Deep Dive", "Nigel Poulton", "9781916585256", "DevOps", 2)
    service.borrow_book(b.id, member.id)
    with pytest.raises(LibraryError, match="currently on loan"):
        service.update_book(b.id, b.title, b.author, b.isbn, b.category, 0)
    service.update_book(b.id, b.title, b.author, b.isbn, b.category, 3)
    assert service.get_book(b.id).copies_available == 2


def test_cannot_delete_records_with_loan_history(service, book, member):
    loan = service.borrow_book(book.id, member.id)
    service.return_book(loan.id)
    with pytest.raises(LibraryError):
        service.delete_book(book.id)
    with pytest.raises(LibraryError):
        service.delete_member(member.id)
