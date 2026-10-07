from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import date, datetime

db = SQLAlchemy()


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    is_admin = db.Column(db.Boolean, default=False)

    username = db.Column(
        db.String(100),
        nullable=False,
        unique=True
    )

    password_hash = db.Column(
        db.String(200),
        nullable=False
    )

    expenses = db.relationship(
        "Expense",
        backref="user",
        lazy=True
    )

    categories = db.relationship(
        "Category",
        backref="user",
        lazy=True
    )

    budgets = db.relationship(
        "Budget",
        backref="user",
        lazy=True
    )

    subscriptions = db.relationship(
        'Subscription', 
        backref='user', 
        lazy=True, 
        cascade='all, delete-orphan'
    )


class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(100),
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )


class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    amount = db.Column(
        db.Float,
        nullable=False
    )

    description = db.Column(
        db.String(200)
    )

    date = db.Column(
        db.Date,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    category_id = db.Column(
        db.Integer,
        db.ForeignKey("category.id"),
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    category = db.relationship(
        "Category",
        backref="expenses"
    )


class Budget(db.Model):
    id = db.Column(
        db.Integer,
        primary_key=True
    )

    amount = db.Column(
        db.Float,
        nullable=False
    )

    year = db.Column(
        db.Integer,
        nullable=False
    )

    month = db.Column(
        db.Integer,
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    # NOWE: powiązanie budżetu z konkretną kategorią (None oznacza ogólny budżet miesiąca)
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("category.id"),
        nullable=True
    )

    category = db.relationship(
        "Category",
        backref="budgets"
    )


class Subscription(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    billing_day = db.Column(db.Integer, default=1)  # dzień miesiąca (1-31)
    interval_months = db.Column(db.Integer, default=1)  # 1 = miesięcznie, 12 = rocznie, 24 = 2 lata, N = custom
    start_date = db.Column(db.Date, nullable=False, default=date.today)
    is_active = db.Column(db.Boolean, default=True)

    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)

    category = db.relationship('Category', lazy=True)
