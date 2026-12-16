"""PostgreSQL implementations of the repository interfaces.

This is the only module in the app that contains SQL.
"""
from __future__ import annotations

from typing import Optional

from app.models import Book, Loan, Member
from app.repositories.base import BookRepository, LoanRepository, MemberRepository

BOOK_COLUMNS = "id, title, author, isbn, category, copies_total, copies_available, created_at"
MEMBER_COLUMNS = "id, full_name, email, phone, joined_at"
LOAN_SELECT = """
    SELECT l.id, l.book_id, l.member_id, l.borrowed_on, l.due_on, l.returned_on,
           b.title AS book_title, m.full_name AS member_name
    FROM loans l
    JOIN books b ON b.id = l.book_id
    JOIN members m ON m.id = l.member_id
"""


class PostgresBookRepository(BookRepository):
    def __init__(self, conn):
        self.conn = conn

    def list(self, search: Optional[str] = None) -> list[Book]:
        sql = f"SELECT {BOOK_COLUMNS} FROM books"
        params: tuple = ()
        if search:
            sql += " WHERE title ILIKE %s OR author ILIKE %s OR isbn ILIKE %s OR category ILIKE %s"
            like = f"%{search}%"
            params = (like, like, like, like)
        sql += " ORDER BY title"
        return [Book(**row) for row in self.conn.execute(sql, params).fetchall()]

    def get(self, book_id: int) -> Optional[Book]:
        row = self.conn.execute(f"SELECT {BOOK_COLUMNS} FROM books WHERE id = %s", (book_id,)).fetchone()
        return Book(**row) if row else None

    def get_by_isbn(self, isbn: str) -> Optional[Book]:
        row = self.conn.execute(f"SELECT {BOOK_COLUMNS} FROM books WHERE isbn = %s", (isbn,)).fetchone()
        return Book(**row) if row else None

    def add(self, book: Book) -> Book:
        row = self.conn.execute(
            """INSERT INTO books (title, author, isbn, category, copies_total, copies_available)
               VALUES (%s, %s, %s, %s, %s, %s) RETURNING id, created_at""",
            (book.title, book.author, book.isbn, book.category, book.copies_total, book.copies_available),
        ).fetchone()
        book.id, book.created_at = row["id"], row["created_at"]
        return book

    def update(self, book: Book) -> None:
        self.conn.execute(
            """UPDATE books SET title=%s, author=%s, isbn=%s, category=%s,
                      copies_total=%s, copies_available=%s WHERE id=%s""",
            (book.title, book.author, book.isbn, book.category,
             book.copies_total, book.copies_available, book.id),
        )

    def delete(self, book_id: int) -> None:
        self.conn.execute("DELETE FROM books WHERE id = %s", (book_id,))

    def adjust_available(self, book_id: int, delta: int) -> bool:
        # One atomic statement, so two people borrowing the last copy at the
        # same moment cannot both succeed.
        cur = self.conn.execute(
            """UPDATE books SET copies_available = copies_available + %s
               WHERE id = %s AND copies_available + %s BETWEEN 0 AND copies_total""",
            (delta, book_id, delta),
        )
        return cur.rowcount == 1

    def count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) AS n FROM books").fetchone()["n"]


class PostgresMemberRepository(MemberRepository):
    def __init__(self, conn):
        self.conn = conn

    def list(self, search: Optional[str] = None) -> list[Member]:
        sql = f"SELECT {MEMBER_COLUMNS} FROM members"
        params: tuple = ()
        if search:
            sql += " WHERE full_name ILIKE %s OR email ILIKE %s"
            like = f"%{search}%"
            params = (like, like)
        sql += " ORDER BY full_name"
        return [Member(**row) for row in self.conn.execute(sql, params).fetchall()]

    def get(self, member_id: int) -> Optional[Member]:
        row = self.conn.execute(f"SELECT {MEMBER_COLUMNS} FROM members WHERE id = %s", (member_id,)).fetchone()
        return Member(**row) if row else None

    def get_by_email(self, email: str) -> Optional[Member]:
        row = self.conn.execute(f"SELECT {MEMBER_COLUMNS} FROM members WHERE LOWER(email) = LOWER(%s)", (email,)).fetchone()
        return Member(**row) if row else None

    def add(self, member: Member) -> Member:
        row = self.conn.execute(
            "INSERT INTO members (full_name, email, phone) VALUES (%s, %s, %s) RETURNING id, joined_at",
            (member.full_name, member.email, member.phone),
        ).fetchone()
        member.id, member.joined_at = row["id"], row["joined_at"]
        return member

    def update(self, member: Member) -> None:
        self.conn.execute(
            "UPDATE members SET full_name=%s, email=%s, phone=%s WHERE id=%s",
            (member.full_name, member.email, member.phone, member.id),
        )

    def delete(self, member_id: int) -> None:
        self.conn.execute("DELETE FROM members WHERE id = %s", (member_id,))

    def count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) AS n FROM members").fetchone()["n"]


class PostgresLoanRepository(LoanRepository):
    def __init__(self, conn):
        self.conn = conn

    def _many(self, where: str = "", params: tuple = ()) -> list[Loan]:
        sql = LOAN_SELECT + where + " ORDER BY l.returned_on IS NOT NULL, l.due_on, l.id"
        return [Loan(**row) for row in self.conn.execute(sql, params).fetchall()]

    def list(self, active_only: bool = False) -> list[Loan]:
        return self._many(" WHERE l.returned_on IS NULL" if active_only else "")

    def get(self, loan_id: int) -> Optional[Loan]:
        row = self.conn.execute(LOAN_SELECT + " WHERE l.id = %s", (loan_id,)).fetchone()
        return Loan(**row) if row else None

    def add(self, loan: Loan) -> Loan:
        row = self.conn.execute(
            "INSERT INTO loans (book_id, member_id, borrowed_on, due_on) VALUES (%s, %s, %s, %s) RETURNING id",
            (loan.book_id, loan.member_id, loan.borrowed_on, loan.due_on),
        ).fetchone()
        loan.id = row["id"]
        return loan

    def mark_returned(self, loan_id: int, returned_on) -> None:
        self.conn.execute("UPDATE loans SET returned_on = %s WHERE id = %s", (returned_on, loan_id))

    def active_for_member(self, member_id: int) -> list[Loan]:
        return self._many(" WHERE l.member_id = %s AND l.returned_on IS NULL", (member_id,))

    def for_member(self, member_id: int) -> list[Loan]:
        return self._many(" WHERE l.member_id = %s", (member_id,))

    def active_count_for_book(self, book_id: int) -> int:
        return self.conn.execute(
            "SELECT COUNT(*) AS n FROM loans WHERE book_id = %s AND returned_on IS NULL", (book_id,)
        ).fetchone()["n"]

    def count_any_for_book(self, book_id: int) -> int:
        return self.conn.execute("SELECT COUNT(*) AS n FROM loans WHERE book_id = %s", (book_id,)).fetchone()["n"]

    def count_any_for_member(self, member_id: int) -> int:
        return self.conn.execute("SELECT COUNT(*) AS n FROM loans WHERE member_id = %s", (member_id,)).fetchone()["n"]
