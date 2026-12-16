from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app.db import get_service
from app.services import LibraryError

bp = Blueprint("books", __name__, url_prefix="/books")


def _form():
    f = request.form
    try:
        copies = int(f.get("copies_total", "1"))
    except ValueError:
        copies = 0
    return f.get("title"), f.get("author"), f.get("isbn"), f.get("category"), copies


@bp.get("/")
def index():
    q = request.args.get("q", "").strip()
    return render_template("books/list.html", books=get_service().list_books(q or None), q=q)


@bp.route("/new", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        try:
            book = get_service().add_book(*_form())
            flash(f'Added "{book.title}".', "success")
            return redirect(url_for("books.index"))
        except LibraryError as e:
            flash(str(e), "error")
    return render_template("books/form.html", book=None, form=request.form)


@bp.route("/<int:book_id>/edit", methods=["GET", "POST"])
def edit(book_id):
    service = get_service()
    try:
        book = service.get_book(book_id)
    except LibraryError:
        abort(404)
    if request.method == "POST":
        try:
            service.update_book(book_id, *_form())
            flash("Book updated.", "success")
            return redirect(url_for("books.index"))
        except LibraryError as e:
            flash(str(e), "error")
    return render_template("books/form.html", book=book, form=request.form)


@bp.post("/<int:book_id>/delete")
def delete(book_id):
    try:
        get_service().delete_book(book_id)
        flash("Book deleted.", "success")
    except LibraryError as e:
        flash(str(e), "error")
    return redirect(url_for("books.index"))
