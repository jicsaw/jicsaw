from datetime import date

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

CATEGORIES = [
    "Salary",
    "Business Income",
    "Other Income",
    "Food",
    "Rent",
    "Transport",
    "Utilities",
    "Shopping",
    "Entertainment",
    "Health",
    "Other Expense",
]


class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, default=date.today)
    amount = db.Column(db.Float, nullable=False)
    type = db.Column(db.String(6), nullable=False)  # "credit" or "debit"
    category = db.Column(db.String(50), nullable=False)
    notes = db.Column(db.String(255), default="")
