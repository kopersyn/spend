import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, jsonify, flash, abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import date, datetime, timedelta
from calendar import monthrange
from collections import defaultdict
from dotenv import load_dotenv
import markdown

from models import db, User, Category, Expense, Budget, Subscription

load_dotenv()

app = Flask(__name__)

APP_VERSION = "1.0.12"

@app.context_processor
def override_url_for():
    return dict(url_for=dated_url_for)

def dated_url_for(endpoint, **values):
    if endpoint == 'static':
        filename = values.get('filename', None)
        if filename:
            file_path = os.path.join(app.root_path, endpoint, filename)
            try:
                values['v'] = int(os.stat(file_path).st_mtime)
            except OSError:
                pass
    return url_for(endpoint, **values)


def get_current_changelog_html(version: str) -> str:
    changelog_path = os.path.join(app.root_path, "changelog.md")
    if not os.path.exists(changelog_path):
        return "<p>Brak pliku dziennika zmian.</p>"

    try:
        with open(changelog_path, "r", encoding="utf-8") as f:
            content = f.read()

        target_header = f"## {version}"
        if target_header not in content:
            return "<p>Nowe poprawki i usprawnienia działania aplikacji.</p>"

        section = content.split(target_header, 1)[1]
        section = section.split("\n## ", 1)[0].strip()
        return markdown.markdown(section)
    except Exception:
        return "<p>Nie udało się wczytać listy zmian.</p>"


@app.context_processor
def inject_app_version():
    return {
        "app_version": APP_VERSION,
        "current_year": date.today().year,
        "app_changelog_html": get_current_changelog_html(APP_VERSION)
    }

def sync_monthly_subscriptions(user_id, year, month):
    active_subs = Subscription.query.filter_by(user_id=user_id, is_active=True).all()
    if not active_subs:
        return

    today = date.today()

    # Przyszłe miesiące pomijamy
    if (year > today.year) or (year == today.year and month > today.month):
        return

    _, last_day = monthrange(year, month)

    for sub in active_subs:
        # Obliczamy różnicę miesięcy od daty rozpoczęcia
        start_year = sub.start_date.year
        start_month = sub.start_date.month

        months_diff = (year - start_year) * 12 + (month - start_month)

        # Jeśli badany miesiąc jest przed startem subskrypcji lub nie wypada w danym cyklu:
        if months_diff < 0 or (months_diff % sub.interval_months != 0):
            continue

        day = min(sub.billing_day, last_day)

        # Jeśli to bieżący miesiąc i dzień rozliczenia jeszcze nie nadszedł
        if year == today.year and month == today.month and today.day < day:
            continue

        sub_date = date(year, month, day)

        existing = Expense.query.filter(
            Expense.user_id == user_id,
            Expense.description == f"Subskrypcja: {sub.name}",
            Expense.date >= date(year, month, 1),
            Expense.date <= date(year, month, last_day)
        ).first()

        if not existing:
            expense = Expense(
                amount=sub.amount,
                description=f"Subskrypcja: {sub.name}",
                date=sub_date,
                category_id=sub.category_id,
                user_id=user_id
            )
            db.session.add(expense)

    db.session.commit()
    """
    Automatycznie tworzy wpisy Expense dla aktywnych subskrypcji.
    Wydatek wpada dopiero w zadanym dniu rozliczeniowym (billing_day).
    """
    active_subs = Subscription.query.filter_by(user_id=user_id, is_active=True).all()
    if not active_subs:
        return

    today = date.today()

    # Jeśli przeglądamy miesiąc z przyszłości, nie dodajemy jeszcze nic
    if (year > today.year) or (year == today.year and month > today.month):
        return

    _, last_day = monthrange(year, month)

    for sub in active_subs:
        # Zabezpieczenie na dni miesiąca (np. 31 w lutym przypisze 28/29)
        day = min(sub.billing_day, last_day)

        # Jeśli to bieżący miesiąc, a dzień rozliczenia jeszcze NIE nadszedł – pomijamy
        if year == today.year and month == today.month and today.day < day:
            continue

        sub_date = date(year, month, day)

        # Sprawdzamy czy wydatek z tej subskrypcji już został wygenerowany w tym miesiącu
        existing = Expense.query.filter(
            Expense.user_id == user_id,
            Expense.description == f"Subskrypcja: {sub.name}",
            Expense.date >= date(year, month, 1),
            Expense.date <= date(year, month, last_day)
        ).first()

        if not existing:
            expense = Expense(
                amount=sub.amount,
                description=f"Subskrypcja: {sub.name}",
                date=sub_date,
                category_id=sub.category_id,
                user_id=user_id
            )
            db.session.add(expense)

    db.session.commit()


app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "domyslny-klucz-deweloperski")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///app.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Konfiguracja trwałego ciasteczka pamiętającego logowanie
app.config["REMEMBER_COOKIE_DURATION"] = timedelta(days=365)
app.config["REMEMBER_COOKIE_HTTPONLY"] = True
app.config["REMEMBER_COOKIE_SAMESITE"] = "Lax"

db.init_app(app)


login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not getattr(current_user, "is_admin", False):
            abort(403)
        return f(*args, **kwargs)
    return decorated_function


def get_month_data(month_string):
    try:
        year, month = map(int, month_string.split("-"))

        if month < 1 or month > 12:
            raise ValueError

        start_date = date(year, month, 1)
        end_date = date(
            year,
            month,
            monthrange(year, month)[1]
        )

    except (ValueError, TypeError):
        today = date.today()

        year = today.year
        month = today.month

        start_date = date(year, month, 1)
        end_date = date(
            year,
            month,
            monthrange(year, month)[1]
        )

    # 1. Automatyczne dołożenie comiesięcznych subskrypcji dla wybranego miesiąca
    sync_monthly_subscriptions(current_user.id, year, month)

    # 2. Pobieramy wydatki (subskrypcje są już w bazie, więc od razu tu wpadną)
    expenses = Expense.query.filter(
        Expense.user_id == current_user.id,
        Expense.date >= start_date,
        Expense.date <= end_date
    ).order_by(
        Expense.date.desc(),
        Expense.created_at.desc()
    ).all()

    monthly_total = sum(
        expense.amount
        for expense in expenses
    )

    category_totals = {}

    for expense in expenses:
        category_name = expense.category.name

        if category_name not in category_totals:
            category_totals[category_name] = 0

        category_totals[category_name] += expense.amount

    # Ogólny budżet miesięczny (category_id is None)
    budget = Budget.query.filter_by(
        user_id=current_user.id,
        year=year,
        month=month,
        category_id=None
    ).first()

    budget_amount = budget.amount if budget else 0

    remaining_budget = (
        budget_amount - monthly_total
        if budget_amount > 0
        else 0
    )

    budget_percentage = (
        (monthly_total / budget_amount) * 100
        if budget_amount > 0
        else 0
    )

    # Budżety przypisane do poszczególnych kategorii
    cat_budgets = Budget.query.filter(
        Budget.user_id == current_user.id,
        Budget.year == year,
        Budget.month == month,
        Budget.category_id.isnot(None)
    ).all()
    category_budgets_map = {b.category_id: b.amount for b in cat_budgets}

    user_categories = Category.query.filter_by(
        user_id=current_user.id
    ).order_by(Category.name).all()

    categories_analysis = []
    for cat in user_categories:
        spent = category_totals.get(cat.name, 0.0)
        c_budget = category_budgets_map.get(cat.id, 0.0)
        pct = (spent / c_budget * 100) if c_budget > 0 else 0
        categories_analysis.append({
            "id": cat.id,
            "name": cat.name,
            "spent": spent,
            "budget": c_budget,
            "percentage": round(pct, 1),
            "progress_bar_width": min(pct, 100),
            "is_over": (spent > c_budget and c_budget > 0)
        })

    return {
        "year": year,
        "month": month,
        "expenses": expenses,
        "monthly_total": monthly_total,
        "category_totals": category_totals,
        "budget": budget,
        "budget_amount": budget_amount,
        "remaining_budget": remaining_budget,
        "budget_percentage": budget_percentage,
        "categories_analysis": categories_analysis
    }

@app.route("/sw.js")
def service_worker():
    return app.send_static_file("sw.js")


@app.route("/")
@login_required
def index():
    today = date.today()

    month_string = request.args.get(
        "month",
        today.strftime("%Y-%m")
    )

    month_data = get_month_data(month_string)

    all_expenses = Expense.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Expense.date.desc(),
        Expense.created_at.desc()
    ).all()

    categories = Category.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Category.name
    ).all()

    return render_template(
        "index.html",
        expenses=all_expenses,
        categories=categories,
        monthly_total=month_data["monthly_total"],
        category_totals=month_data["category_totals"],
        categories_analysis=month_data["categories_analysis"],
        recent_expenses=month_data["expenses"][:5],
        budget_amount=month_data["budget_amount"],
        remaining_budget=month_data["remaining_budget"],
        budget_percentage=month_data["budget_percentage"],
        today=today.isoformat(),
        selected_month=month_string
    )


@app.route("/api/month")
@login_required
def month_api():
    today = date.today()

    month_string = request.args.get(
        "month",
        today.strftime("%Y-%m")
    )

    month_data = get_month_data(month_string)

    expenses = []

    for expense in month_data["expenses"]:
        expenses.append({
            "id": expense.id,
            "amount": expense.amount,
            "description": expense.description,
            "date": expense.date.isoformat(),
            "category": expense.category.name
        })

    return jsonify({
        "month": (
            f"{month_data['year']:04d}-"
            f"{month_data['month']:02d}"
        ),
        "monthly_total": month_data["monthly_total"],
        "category_totals": month_data["category_totals"],
        "budget_amount": month_data["budget_amount"],
        "remaining_budget": month_data["remaining_budget"],
        "budget_percentage": month_data["budget_percentage"],
        "expenses": expenses,
        "categories_analysis": month_data["categories_analysis"]
    })


@app.route("/set-budget", methods=["POST"])
@login_required
def set_budget():
    amount = float(request.form["amount"])
    month_string = request.form["month"]

    year, month = map(
        int,
        month_string.split("-")
    )

    budget = Budget.query.filter_by(
        user_id=current_user.id,
        year=year,
        month=month,
        category_id=None
    ).first()

    if amount <= 0:
        if budget:
            db.session.delete(budget)
            db.session.commit()

        return redirect(
            url_for(
                "index",
                month=month_string
            )
        )

    if budget:
        budget.amount = amount
    else:
        budget = Budget(
            amount=amount,
            year=year,
            month=month,
            user_id=current_user.id,
            category_id=None
        )
        db.session.add(budget)

    db.session.commit()

    return redirect(
        url_for(
            "index",
            month=month_string
        )
    )


@app.route("/set-category-budget", methods=["POST"])
@login_required
def set_category_budget():
    category_id = int(request.form["category_id"])
    amount = float(request.form["amount"])
    month_string = request.form["month"]

    year, month = map(int, month_string.split("-"))

    # Upewniamy się, że kategoria należy do zalogowanego użytkownika
    Category.query.filter_by(
        id=category_id,
        user_id=current_user.id
    ).first_or_404()

    budget = Budget.query.filter_by(
        user_id=current_user.id,
        category_id=category_id,
        year=year,
        month=month
    ).first()

    if amount <= 0:
        if budget:
            db.session.delete(budget)
            db.session.commit()
    else:
        if budget:
            budget.amount = amount
        else:
            budget = Budget(
                amount=amount,
                year=year,
                month=month,
                user_id=current_user.id,
                category_id=category_id
            )
            db.session.add(budget)
        db.session.commit()

    return redirect(url_for("index", month=month_string))


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        existing_user = User.query.filter_by(
            username=username
        ).first()

        if existing_user:
            return "Użytkownik o tej nazwie już istnieje."

        password_hash = generate_password_hash(password)

        user = User(
            username=username,
            password_hash=password_hash
        )

        db.session.add(user)
        db.session.flush()

        default_categories = [
            "Jedzenie",
            "Transport",
            "Studia",
            "Rozrywka",
            "Zakupy",
            "Inne"
        ]

        for category_name in default_categories:
            category = Category(
                name=category_name,
                user_id=user.id
            )
            db.session.add(category)

        db.session.commit()

        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):
            login_user(user, remember=True)
            return redirect(url_for("index"))

        flash("Nieprawidłowa nazwa użytkownika lub hasło.", "error")
        return render_template("login.html")

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


@app.route("/add-expense", methods=["POST"])
@login_required
def add_expense():
    amount = request.form["amount"]
    description = request.form["description"]
    category_id = request.form["category"]
    expense_date = request.form["date"]

    category = Category.query.filter_by(
        id=int(category_id),
        user_id=current_user.id
    ).first_or_404()

    expense = Expense(
        amount=float(amount),
        description=description,
        date=datetime.strptime(
            expense_date,
            "%Y-%m-%d"
        ).date(),
        category_id=category.id,
        user_id=current_user.id
    )

    db.session.add(expense)
    db.session.commit()

    return redirect(url_for("index"))


@app.route("/delete-expense/<int:expense_id>", methods=["POST"])
@login_required
def delete_expense(expense_id):
    expense = Expense.query.filter_by(
        id=expense_id,
        user_id=current_user.id
    ).first_or_404()

    db.session.delete(expense)
    db.session.commit()

    return redirect(url_for("index"))


@app.route("/edit-expense/<int:expense_id>", methods=["GET", "POST"])
@login_required
def edit_expense(expense_id):
    expense = Expense.query.filter_by(
        id=expense_id,
        user_id=current_user.id
    ).first_or_404()

    if request.method == "POST":
        expense.amount = float(request.form["amount"])
        expense.description = request.form["description"]
        expense.date = datetime.strptime(
            request.form["date"],
            "%Y-%m-%d"
        ).date()

        category = Category.query.filter_by(
            id=int(request.form["category"]),
            user_id=current_user.id
        ).first_or_404()

        expense.category_id = category.id
        db.session.commit()

        return redirect(url_for("index"))

    categories = Category.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Category.name
    ).all()

    return render_template(
        "edit_expense.html",
        expense=expense,
        categories=categories
    )


@app.route("/stats")
@login_required
def stats():
    today = date.today()

    try:
        months_count = int(request.args.get("range", 6))
    except (ValueError, TypeError):
        months_count = 6

    if months_count not in (3, 6, 12):
        months_count = 6

    all_expenses = Expense.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Expense.date.asc(),
        Expense.created_at.asc()
    ).all()

    monthly_totals = defaultdict(float)
    category_totals = defaultdict(float)

    for expense in all_expenses:
        month_key = expense.date.strftime("%Y-%m")
        monthly_totals[month_key] += expense.amount

    selected_months = []

    year = today.year
    month = today.month

    for _ in range(months_count):
        month_key = f"{year:04d}-{month:02d}"

        selected_months.append({
            "key": month_key,
            "label": f"{month:02d}/{year}",
            "total": monthly_totals.get(month_key, 0)
        })

        month -= 1

        if month == 0:
            month = 12
            year -= 1

    selected_months.reverse()

    start_month = selected_months[0]["key"]
    end_month = selected_months[-1]["key"]

    period_expenses = [
        expense
        for expense in all_expenses
        if start_month <= expense.date.strftime("%Y-%m") <= end_month
    ]

    for expense in period_expenses:
        category_totals[expense.category.name] += expense.amount

    total_spent = sum(
        expense.amount
        for expense in period_expenses
    )

    monthly_average = (
        total_spent / months_count
        if months_count > 0
        else 0
    )

    biggest_expense = max(
        period_expenses,
        key=lambda expense: expense.amount,
        default=None
    )

    biggest_category = max(
        category_totals.items(),
        key=lambda item: item[1],
        default=None
    )

    current_month_total = monthly_totals.get(
        today.strftime("%Y-%m"),
        0
    )

    previous_month = today.month - 1
    previous_year = today.year

    if previous_month == 0:
        previous_month = 12
        previous_year -= 1

    previous_month_key = f"{previous_year:04d}-{previous_month:02d}"

    previous_month_total = monthly_totals.get(
        previous_month_key,
        0
    )

    if previous_month_total > 0:
        monthly_change = (
            (current_month_total - previous_month_total)
            / previous_month_total
        ) * 100
    elif current_month_total > 0:
        monthly_change = 100
    else:
        monthly_change = 0

    return render_template(
        "stats.html",
        months=selected_months,
        category_totals=dict(category_totals),
        total_spent=total_spent,
        monthly_average=monthly_average,
        biggest_expense=biggest_expense,
        biggest_category=biggest_category,
        months_count=months_count,
        current_month_total=current_month_total,
        previous_month_total=previous_month_total,
        monthly_change=monthly_change
    )


@app.route("/account")
@login_required
def account():
    expenses = Expense.query.filter_by(
        user_id=current_user.id
    ).all()

    total_spent = sum(
        expense.amount
        for expense in expenses
    )

    category_count = Category.query.filter_by(
        user_id=current_user.id
    ).count()

    return render_template(
        "account.html",
        expense_count=len(expenses),
        total_spent=total_spent,
        category_count=category_count
    )


@app.route("/account/username", methods=["POST"])
@login_required
def change_username():
    username = request.form["username"].strip()

    if not username:
        flash("Nazwa użytkownika nie może być pusta.")
        return redirect(url_for("account"))

    if len(username) > 100:
        flash("Nazwa użytkownika jest za długa.")
        return redirect(url_for("account"))

    existing_user = User.query.filter(
        User.username == username,
        User.id != current_user.id
    ).first()

    if existing_user:
        flash("Użytkownik o tej nazwie już istnieje.")
        return redirect(url_for("account"))

    current_user.username = username
    db.session.commit()

    flash("Nazwa użytkownika została zmieniona.")
    return redirect(url_for("account"))


@app.route("/account/password", methods=["POST"])
@login_required
def change_password():
    current_password = request.form["current_password"]
    new_password = request.form["new_password"]
    confirm_password = request.form["confirm_password"]

    if not check_password_hash(
        current_user.password_hash,
        current_password
    ):
        flash("Aktualne hasło jest nieprawidłowe.")
        return redirect(url_for("account"))

    if len(new_password) < 6:
        flash("Nowe hasło musi mieć co najmniej 6 znaków.")
        return redirect(url_for("account"))

    if new_password != confirm_password:
        flash("Nowe hasła nie są takie same.")
        return redirect(url_for("account"))

    current_user.password_hash = generate_password_hash(new_password)
    db.session.commit()

    flash("Hasło zostało zmienione.")
    return redirect(url_for("account"))


@app.route("/account/delete", methods=["POST"])
@login_required
def delete_account():
    password = request.form["password"]

    if not check_password_hash(
        current_user.password_hash,
        password
    ):
        flash("Nieprawidłowe hasło. Konto nie zostało usunięte.")
        return redirect(url_for("account"))

    user_id = current_user.id

    Expense.query.filter_by(user_id=user_id).delete(synchronize_session=False)
    Budget.query.filter_by(user_id=user_id).delete(synchronize_session=False)
    Category.query.filter_by(user_id=user_id).delete(synchronize_session=False)

    user = db.session.get(User, user_id)
    db.session.delete(user)
    db.session.commit()

    logout_user()

    return redirect(url_for("register"))


@app.route("/categories")
@login_required
def categories():
    categories = Category.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Category.name
    ).all()

    return render_template(
        "categories.html",
        categories=categories
    )


@app.route("/add-category", methods=["POST"])
@login_required
def add_category():
    name = request.form["name"].strip()

    if not name:
        return redirect(url_for("categories"))

    existing_category = Category.query.filter_by(
        name=name,
        user_id=current_user.id
    ).first()

    if not existing_category:
        category = Category(
            name=name,
            user_id=current_user.id
        )
        db.session.add(category)
        db.session.commit()

    return redirect(url_for("categories"))


@app.route("/delete-category/<int:category_id>", methods=["POST"])
@login_required
def delete_category(category_id):
    category = Category.query.filter_by(
        id=category_id,
        user_id=current_user.id
    ).first_or_404()

    if category.expenses:
        return "Nie można usunąć kategorii, która ma przypisane wydatki."

    db.session.delete(category)
    db.session.commit()

    return redirect(url_for("categories"))


@app.route("/edit-category/<int:category_id>", methods=["POST"])
@login_required
def edit_category(category_id):
    category = Category.query.filter_by(
        id=category_id,
        user_id=current_user.id
    ).first_or_404()

    new_name = request.form.get("name", "").strip()

    if not new_name:
        flash("Nazwa kategorii nie może być pusta.")
        return redirect(url_for("categories"))

    if len(new_name) > 100:
        flash("Nazwa kategorii jest za długa.")
        return redirect(url_for("categories"))

    existing_category = Category.query.filter(
        Category.name == new_name,
        Category.user_id == current_user.id,
        Category.id != category.id
    ).first()

    if existing_category:
        flash("Kategoria o takiej nazwie już istnieje.")
        return redirect(url_for("categories"))

    category.name = new_name
    db.session.commit()

    return redirect(url_for("categories"))

@app.route("/subscriptions")
@login_required
def subscriptions():
    user_subs = Subscription.query.filter_by(user_id=current_user.id).order_by(Subscription.billing_day.asc()).all()
    categories = Category.query.filter_by(user_id=current_user.id).order_by(Category.name).all()
    total_monthly = sum(s.amount for s in user_subs if s.is_active)
    return render_template("subscriptions.html", subscriptions=user_subs, categories=categories, total_monthly=total_monthly)

@app.route("/add-subscription", methods=["POST"])
@login_required
def add_subscription():
    name = request.form["name"].strip()
    amount = float(request.form["amount"])
    billing_day = int(request.form.get("billing_day", 1))
    category_id = int(request.form["category"])
    
    interval_type = request.form.get("interval_type", "1")
    if interval_type == "custom":
        interval_months = int(request.form.get("custom_interval_months", 1))
    else:
        interval_months = int(interval_type)

    start_date_str = request.form.get("start_date")
    if start_date_str:
        start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
    else:
        start_date = date.today()

    if name and amount > 0:
        sub = Subscription(
            name=name,
            amount=amount,
            billing_day=max(1, min(31, billing_day)),
            interval_months=max(1, interval_months),
            start_date=start_date,
            category_id=category_id,
            user_id=current_user.id
        )
        db.session.add(sub)
        db.session.commit()
    return redirect(url_for("subscriptions"))

@app.route("/delete-subscription/<int:sub_id>", methods=["POST"])
@login_required
def delete_subscription(sub_id):
    sub = Subscription.query.filter_by(id=sub_id, user_id=current_user.id).first_or_404()
    db.session.delete(sub)
    db.session.commit()
    return redirect(url_for("subscriptions"))

@app.route("/toggle-subscription/<int:sub_id>", methods=["POST"])
@login_required
def toggle_subscription(sub_id):
    sub = Subscription.query.filter_by(id=sub_id, user_id=current_user.id).first_or_404()
    sub.is_active = not sub.is_active
    db.session.commit()
    return redirect(url_for("subscriptions"))

# =========================================================
# Panel Administratora
# =========================================================

@app.route("/admin")
@login_required
@admin_required
def admin_panel():
    users = User.query.order_by(User.id.asc()).all()
    return render_template("admin.html", users=users)


@app.route("/admin/delete-user/<int:user_id>", methods=["POST"])
@login_required
@admin_required
def admin_delete_user(user_id):
    if user_id == current_user.id:
        flash("Nie możesz usunąć własnego konta administratora.")
        return redirect(url_for("admin_panel"))

    user_to_delete = db.session.get(User, user_id)
    if not user_to_delete:
        flash("Użytkownik nie istnieje.")
        return redirect(url_for("admin_panel"))

    # Usuwanie powiązanych danych użytkownika
    Expense.query.filter_by(user_id=user_id).delete(synchronize_session=False)
    Budget.query.filter_by(user_id=user_id).delete(synchronize_session=False)
    Category.query.filter_by(user_id=user_id).delete(synchronize_session=False)

    username = user_to_delete.username
    db.session.delete(user_to_delete)
    db.session.commit()

    flash(f"Użytkownik {username} oraz wszystkie jego dane zostały usunięte.")
    return redirect(url_for("admin_panel"))


@app.route("/admin/change-password/<int:user_id>", methods=["POST"])
@login_required
@admin_required
def admin_change_password(user_id):
    user_to_edit = db.session.get(User, user_id)
    if not user_to_edit:
        flash("Użytkownik nie istnieje.")
        return redirect(url_for("admin_panel"))

    new_password = request.form.get("new_password", "").strip()
    if len(new_password) < 6:
        flash("Nowe hasło musi mieć co najmniej 6 znaków.")
        return redirect(url_for("admin_panel"))

    user_to_edit.password_hash = generate_password_hash(new_password)
    db.session.commit()

    flash(f"Hasło dla użytkownika {user_to_edit.username} zostało pomyślnie zmienione.")
    return redirect(url_for("admin_panel"))


with app.app_context():
    db.create_all()

    try:
        from sqlalchemy import text
        db.session.execute(text("ALTER TABLE budget ADD COLUMN category_id INTEGER REFERENCES category(id)"))
        db.session.commit()
    except Exception:
        db.session.rollback()

    try:
        from sqlalchemy import text
        db.session.execute(text("ALTER TABLE user ADD COLUMN is_admin BOOLEAN DEFAULT 0"))
        db.session.commit()
    except Exception:
        db.session.rollback()

    try:
        from sqlalchemy import text
        db.session.execute(text("ALTER TABLE subscription ADD COLUMN interval_months INTEGER DEFAULT 1"))
        db.session.commit()
    except Exception:
        db.session.rollback()

    try:
        from sqlalchemy import text
        db.session.execute(text("ALTER TABLE subscription ADD COLUMN start_date DATE DEFAULT CURRENT_DATE"))
        db.session.commit()
    except Exception:
        db.session.rollback()


if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=True)