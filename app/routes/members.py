from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app.db import get_service
from app.services import LibraryError

bp = Blueprint("members", __name__, url_prefix="/members")


def _form():
    f = request.form
    return f.get("full_name"), f.get("email"), f.get("phone")


@bp.get("/")
def index():
    q = request.args.get("q", "").strip()
    return render_template("members/list.html", members=get_service().list_members(q or None), q=q)


@bp.route("/new", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        try:
            member = get_service().register_member(*_form())
            flash(f"Registered {member.full_name}.", "success")
            return redirect(url_for("members.index"))
        except LibraryError as e:
            flash(str(e), "error")
    return render_template("members/form.html", member=None, form=request.form)


@bp.get("/<int:member_id>")
def detail(member_id):
    service = get_service()
    try:
        member = service.get_member(member_id)
    except LibraryError:
        abort(404)
    return render_template("members/detail.html", member=member, loans=service.member_loans(member_id))


@bp.route("/<int:member_id>/edit", methods=["GET", "POST"])
def edit(member_id):
    service = get_service()
    try:
        member = service.get_member(member_id)
    except LibraryError:
        abort(404)
    if request.method == "POST":
        try:
            service.update_member(member_id, *_form())
            flash("Member updated.", "success")
            return redirect(url_for("members.detail", member_id=member_id))
        except LibraryError as e:
            flash(str(e), "error")
    return render_template("members/form.html", member=member, form=request.form)


@bp.post("/<int:member_id>/delete")
def delete(member_id):
    try:
        get_service().delete_member(member_id)
        flash("Member deleted.", "success")
    except LibraryError as e:
        flash(str(e), "error")
    return redirect(url_for("members.index"))
