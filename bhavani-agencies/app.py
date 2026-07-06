import csv
import io
import os
from collections import OrderedDict
from datetime import datetime
from urllib.parse import quote_plus

from dotenv import load_dotenv
from flask import Flask, Response, redirect, render_template, request, url_for

from models import CATEGORIES, Transaction, db

load_dotenv()

app = Flask(__name__)
if os.environ.get("ORACLE_USER"):
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"oracle+oracledb://{os.environ['ORACLE_USER']}:{quote_plus(os.environ['ORACLE_PASSWORD'])}"
        f"@{os.environ['ORACLE_HOST']}:{os.environ['ORACLE_PORT']}/?service_name={os.environ['ORACLE_SERVICE']}"
    )
else:
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///expenses.db"
db.init_app(app)

with app.app_context():
    db.create_all()


def parse_date(value):
    return datetime.strptime(value, "%Y-%m-%d").date()


def filtered_query(args):
    query = Transaction.query
    if args.get("date_from"):
        query = query.filter(Transaction.date >= parse_date(args["date_from"]))
    if args.get("date_to"):
        query = query.filter(Transaction.date <= parse_date(args["date_to"]))
    if args.get("category"):
        query = query.filter(Transaction.category == args["category"])
    if args.get("type"):
        query = query.filter(Transaction.type == args["type"])
    return query.order_by(Transaction.date, Transaction.id)


@app.route("/")
def index():
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")
    category = request.args.get("category", "")
    type_ = request.args.get("type", "")

    filtered = filtered_query(request.args).all()

    # Running balance is computed across ALL transactions in date order,
    # then we only display the rows that match the current filter.
    all_txns = Transaction.query.order_by(Transaction.date, Transaction.id).all()
    balance_by_id = {}
    running = 0.0
    for t in all_txns:
        running += t.amount if t.type == "credit" else -t.amount
        balance_by_id[t.id] = running

    rows = [(t, balance_by_id[t.id]) for t in filtered]
    rows.reverse()  # newest first for display

    total_credit = sum(t.amount for t in filtered if t.type == "credit")
    total_debit = sum(t.amount for t in filtered if t.type == "debit")
    current_balance = running

    # Category breakdown (debit only) for pie chart
    category_totals = OrderedDict()
    for t in filtered:
        if t.type == "debit":
            category_totals[t.category] = category_totals.get(t.category, 0) + t.amount

    # Monthly credit vs debit for bar chart
    monthly = OrderedDict()
    for t in all_txns:
        key = t.date.strftime("%Y-%m")
        if key not in monthly:
            monthly[key] = {"credit": 0.0, "debit": 0.0}
        monthly[key][t.type] += t.amount

    return render_template(
        "index.html",
        rows=rows,
        categories=CATEGORIES,
        total_credit=total_credit,
        total_debit=total_debit,
        current_balance=current_balance,
        filters={
            "date_from": date_from,
            "date_to": date_to,
            "category": category,
            "type": type_,
        },
        category_labels=list(category_totals.keys()),
        category_values=list(category_totals.values()),
        month_labels=list(monthly.keys()),
        month_credit=[v["credit"] for v in monthly.values()],
        month_debit=[v["debit"] for v in monthly.values()],
    )


@app.route("/export")
def export():
    all_txns = Transaction.query.order_by(Transaction.date, Transaction.id).all()
    balance_by_id = {}
    running = 0.0
    for t in all_txns:
        running += t.amount if t.type == "credit" else -t.amount
        balance_by_id[t.id] = running

    filtered = filtered_query(request.args).all()

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["Date", "Type", "Category", "Notes", "Amount", "Balance"])
    for t in filtered:
        writer.writerow([
            t.date.strftime("%Y-%m-%d"),
            t.type,
            t.category,
            t.notes,
            f"{t.amount:.2f}",
            f"{balance_by_id[t.id]:.2f}",
        ])

    return Response(
        buffer.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=transactions.csv"},
    )


@app.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        txn = Transaction(
            date=parse_date(request.form["date"]),
            amount=float(request.form["amount"]),
            type=request.form["type"],
            category=request.form["category"],
            notes=request.form.get("notes", ""),
        )
        db.session.add(txn)
        db.session.commit()
        return redirect(url_for("index"))
    return render_template("add.html", categories=CATEGORIES, today=datetime.today().strftime("%Y-%m-%d"))


@app.route("/edit/<int:txn_id>", methods=["GET", "POST"])
def edit(txn_id):
    txn = Transaction.query.get_or_404(txn_id)
    if request.method == "POST":
        txn.date = parse_date(request.form["date"])
        txn.amount = float(request.form["amount"])
        txn.type = request.form["type"]
        txn.category = request.form["category"]
        txn.notes = request.form.get("notes", "")
        db.session.commit()
        return redirect(url_for("index"))
    return render_template("edit.html", txn=txn, categories=CATEGORIES)


@app.route("/delete/<int:txn_id>", methods=["POST"])
def delete(txn_id):
    txn = Transaction.query.get_or_404(txn_id)
    db.session.delete(txn)
    db.session.commit()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
