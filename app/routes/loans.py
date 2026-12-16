from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.db import get_service
from app.services import LibraryError

bp = Blueprint("loans", __name__, url_prefix="/loans")


@bp.get("/")
def index():
    show = request.args.get("show", "active")
    return render_template("loans/list.html", loans=get_service().list_loans(active_only=(show == "active")), show=show)


@bp.route("/new", methods=["GET", "POST"])
def create():
    service = get_service()
    if request.method == "POST":
        try:
            loan = service.borrow_book(int(request.form["book_id"]), int(request.form["member_id"]))
            flash(f"Book borrowed. Due on {loan.due_on:%b %d, %Y}.", "success")
            return redirect(url_for("loans.index"))
        except (LibraryError, KeyError, ValueError) as e:
            flash(str(e) if isinstance(e, LibraryError) else "Choose a book and a member.", "error")
    books = [b for b in service.list_books() if b.copies_available > 0]
    return render_template(
        "loans/new.html",
        books=books,
        members=service.list_members(),
        selected_book=request.values.get("book_id", type=int),
        selected_member=request.values.get("member_id", type=int),
        loan_days=service.loan_days,
    )


@bp.post("/<int:loan_id>/return")
def return_book(loan_id):
    try:
        loan = get_service().return_book(loan_id)
        flash(f'"{loan.book_title}" returned by {loan.member_name}.', "success")
    except LibraryError as e:
        flash(str(e), "error")
    nxt = request.form.get("next", "")
    # Only follow local paths, never another site.
    return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("loans.index"))
