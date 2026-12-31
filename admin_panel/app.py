import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, abort, redirect, render_template_string, request, session, url_for
from sqlalchemy import func, select

from database.db import AsyncSessionLocal, Driver, Car, Payment


ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

app = Flask(__name__)
app.secret_key = os.getenv("WEB_SECRET_KEY", "change-this-secret-before-use")


HTML = """
<!doctype html>
<html lang="uz">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ODIL PREMIUM</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#101827;color:#edf2f7;font-family:Arial,sans-serif}
header{padding:25px 5%;background:#17243a;border-bottom:1px solid #34445e}
h1{margin:0;color:#d8b56d}
main{padding:30px 5%}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:18px}
.card,.login{background:#1c2b43;border:1px solid #34445e;border-radius:14px;padding:22px}
.card h3{color:#d8b56d}
.number{font-size:25px;font-weight:bold}
table{width:100%;border-collapse:collapse;margin-top:20px;background:#1c2b43}
th,td{text-align:left;padding:12px;border-bottom:1px solid #34445e}
.login{max-width:380px;margin:50px auto}
input,button{width:100%;padding:12px;margin-top:12px;border-radius:8px}
button{background:#d8b56d;border:0;font-weight:bold;cursor:pointer}
a{color:#d8b56d}
</style>
</head>
<body>
<header>
<h1>ODIL PREMIUM</h1>
<p>Taxi Park Management System</p>
</header>

{% if not logged_in %}
<div class="login">
<h2>Administrator kirishi</h2>
{% if error %}<p>{{ error }}</p>{% endif %}
<form method="post">
<input type="password" name="password" placeholder="Administrator paroli" required>
<button type="submit">Kirish</button>
</form>
</div>
{% else %}
<main>
<h2>Boshqaruv paneli</h2>
<div class="grid">
<div class="card"><h3>Haydovchilar</h3><div class="number">{{ drivers }}</div></div>
<div class="card"><h3>Faol haydovchilar</h3><div class="number">{{ active }}</div></div>
<div class="card"><h3>Avtomobillar</h3><div class="number">{{ cars }}</div></div>
<div class="card"><h3>Jami qarzdorlik balansi</h3><div class="number">{{ balance }} so‘m</div></div>
<div class="card"><h3>Qayd qilingan operatsiyalar</h3><div class="number">{{ payments }} so‘m</div></div>
</div>

<h2>Oxirgi haydovchilar</h2>
<table>
<tr><th>ID</th><th>Ism</th><th>Telefon</th><th>Holat</th></tr>
{% for d in latest %}
<tr>
<td>{{ d.id }}</td>
<td>{{ d.full_name }}</td>
<td>{{ d.phone }}</td>
<td>{{ "Faol" if d.is_active else "Kutilmoqda" }}</td>
</tr>
{% endfor %}
</table>
<p><a href="{{ url_for('logout') }}">Tizimdan chiqish</a></p>
</main>
{% endif %}
</body>
</html>
"""


def dashboard_data():
    async def get_data():
        async with AsyncSessionLocal() as db:
            drivers = await db.scalar(
                select(func.count(Driver.id))
            ) or 0

            active = await db.scalar(
                select(func.count(Driver.id)).where(
                    Driver.is_active.is_(True)
                )
            ) or 0

            cars = await db.scalar(
                select(func.count(Car.id))
            ) or 0

            balance = await db.scalar(
                select(func.coalesce(func.sum(Driver.balance), 0))
            ) or 0

            payments = await db.scalar(
                select(func.coalesce(func.sum(Payment.amount), 0))
            ) or 0

            result = await db.execute(
                select(Driver).order_by(
                    Driver.id.desc()
                ).limit(10)
            )

            latest = result.scalars().all()

            return drivers, active, cars, balance, payments, latest

    return asyncio.run(get_data())


@app.route("/", methods=["GET", "POST"])
def home():
    password = os.getenv("WEB_ADMIN_PASSWORD", "")

    if not password:
        abort(503, "WEB_ADMIN_PASSWORD .env faylida sozlanmagan.")

    if request.method == "POST":
        if request.form.get("password") != password:
            return render_template_string(
                HTML, logged_in=False, error="Parol noto‘g‘ri."
            )

        session["admin_logged_in"] = True
        return redirect(url_for("home"))

    if not session.get("admin_logged_in"):
        return render_template_string(
            HTML, logged_in=False, error=None
        )

    drivers, active, cars, balance, payments, latest = dashboard_data()

    return render_template_string(
        HTML,
        logged_in=True,
        drivers=drivers,
        active=active,
        cars=cars,
        balance=f"{float(balance):,.2f}",
        payments=f"{float(payments):,.2f}",
        latest=latest
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
