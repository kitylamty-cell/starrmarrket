import os
import random
import sqlite3
import string
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "market.db")


def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            game TEXT NOT NULL,
            category TEXT NOT NULL,
            price INTEGER NOT NULL,
            seller TEXT NOT NULL,
            rating REAL NOT NULL,
            badge TEXT,
            delivery_type TEXT NOT NULL DEFAULT 'Автовыдача 24/7',
            instruction TEXT NOT NULL DEFAULT 'Введите полученный демо-код в соответствующем разделе лаунчера или клиента.',
            description TEXT NOT NULL DEFAULT 'Демо-лот для проверки интерфейса маркетплейса starrmarrket.'
        )
    """)

    columns = [row["name"] for row in c.execute("PRAGMA table_info(items)").fetchall()]
    if "description" not in columns:
        c.execute("""
            ALTER TABLE items
            ADD COLUMN description TEXT NOT NULL DEFAULT 'Демо-лот для проверки интерфейса маркетплейса starrmarrket.'
        """)
    if "delivery_type" not in columns:
        c.execute("""
            ALTER TABLE items
            ADD COLUMN delivery_type TEXT NOT NULL DEFAULT 'Автовыдача 24/7'
        """)
    if "instruction" not in columns:
        c.execute("""
            ALTER TABLE items
            ADD COLUMN instruction TEXT NOT NULL DEFAULT 'Введите полученный демо-код в соответствующем разделе лаунчера или клиента.'
        """)

    c.execute("SELECT COUNT(*) FROM items")
    if c.fetchone()[0] == 0:
        demo_items = [
            (
                "1000 V-Bucks + Боевой пропуск (Подарок)",
                "Fortnite",
                "Валюта",
                590,
                "ProSeller_RU",
                4.9,
                "Мгновенно",
                "Подарок / Автовыдача",
                "Добавьте тестовый аккаунт в друзья в Fortnite и примените демо-ваучер из заказа.",
                "Тестовая подарочная выдача в-баксов и боевого пропуска. После симуляции оплаты появится демонстрационный код."
            ),
            (
                "Нож Керамбит | Автотроника (После полевых)",
                "CS2",
                "Скины",
                14500,
                "SkinMaster",
                5.0,
                "Топ продаж",
                "Обмен / Демо-выдача",
                "Проверьте трейд-ссылку в профиле и скопируйте тестовый код подтверждения.",
                "Демонстрационная карточка редкого предмета CS2. Реальный обмен трейдом не проводится."
            ),
            (
                "Аккаунт 60 AR | 5 Легендарок + Почта",
                "Genshin Impact",
                "Аккаунты",
                2300,
                "TeyvatShop",
                4.8,
                "Гарантия",
                "Данные аккаунта",
                "Используйте выданный демо-код в качестве шаблона данных для входа и смены почты.",
                "Тестовый лот аккаунта высокого ранга с привязкой к почте и полным доступом в демо-сценарии."
            ),
            (
                "Подписка Telegram Premium на 3 месяца",
                "Telegram",
                "Подписки",
                850,
                "DigitalFox",
                4.9,
                "Без входа",
                "Активация без входа",
                "Укажите @username в заявке и примените тестовый код активации.",
                "Демо-оформление подписки без передачи пароля от аккаунта. Выдаётся тестовый ваучер."
            ),
            (
                "Пополнение Steam (Любой регион, 0% комиссия)",
                "Steam",
                "Пополнение",
                500,
                "FastPay",
                5.0,
                "Автовыдача",
                "Пополнение по логину",
                "Убедитесь, что указан логин Steam (не никнейм), и сохраните демо-квитанцию.",
                "Тестовое пополнение баланса аккаунта Steam с мгновенной генерацией демо-квитанции."
            ),
            (
                "Ключ активации Cyberpunk 2077: Phantom Liberty",
                "Steam",
                "Ключи",
                1890,
                "GameKeyStore",
                4.7,
                "Лицензия",
                "Ключ активации",
                "Откройте клиент Steam → «Добавить игру» → «Активировать через Steam...» и вставьте ключ.",
                "Демонстрационный ключ дополнения. Подойдёт для проверки автовыдачи и раздела «Мои покупки»."
            ),
        ]
        c.executemany("""
            INSERT INTO items (title, game, category, price, seller, rating, badge, delivery_type, instruction, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, demo_items)
    conn.commit()
    conn.close()


@app.route("/")
def index():
    conn = get_db_connection()
    items = conn.execute("SELECT * FROM items ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("index.html", items=items)


@app.route("/api/buy/<int:item_id>", methods=["POST"])
def buy_item(item_id):
    conn = get_db_connection()
    item = conn.execute(
        "SELECT id, title, price, instruction FROM items WHERE id = ?",
        (item_id,)
    ).fetchone()
    conn.close()
    if not item:
        return jsonify({"status": "error", "message": "Товар не найден"}), 404

    fake_key = "-".join(
        "".join(random.choices(string.ascii_uppercase + string.digits, k=4))
        for _ in range(4)
    )
    order_id = f"SM-{random.randint(100000, 999999)}"
    key_code = f"STARR-DEMO-{fake_key}"
    delivery_text = f"{key_code} | Заказ №{order_id} | Товар: {item['title']}"
    return jsonify({
        "status": "success",
        "message": "Демо-оплата прошла успешно!",
        "order_id": order_id,
        "key_code": key_code,
        "delivery_data": delivery_text,
        "instruction": item["instruction"]
    })


@app.route("/api/add", methods=["POST"])
def add_item():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip() or "Тестовый звёздный лот"
    game = str(data.get("game", "")).strip() or "CS2"
    category = str(data.get("category", "")).strip() or "Разное"
    seller = str(data.get("seller", "")).strip() or "StarUser"
    delivery_type = str(data.get("delivery_type", "")).strip() or "Автовыдача 24/7"
    instruction = str(data.get("instruction", "")).strip() or (
        "Скопируйте выданный демо-код и проверьте его в разделе «Мои покупки»."
    )
    description = str(data.get("description", "")).strip() or (
        "Пользовательский демо-лот в starrmarrket. Создан для проверки витрины, чата и покупки."
    )

    try:
        price = int(data.get("price", 100))
    except (TypeError, ValueError):
        price = 100

    if price <= 0:
        price = 100

    conn = get_db_connection()
    c = conn.cursor()
    c.execute("""
        INSERT INTO items (title, game, category, price, seller, rating, badge, delivery_type, instruction, description)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        title[:120],
        game[:40],
        category[:40],
        min(price, 10_000_000),
        seller[:30],
        5.0,
        "Новинка",
        delivery_type[:40],
        instruction[:300],
        description[:500]
    ))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})


@app.route("/api/items/<int:item_id>", methods=["DELETE"])
def delete_item(item_id):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("DELETE FROM items WHERE id = ?", (item_id,))
    deleted = c.rowcount
    conn.commit()
    conn.close()
    if deleted == 0:
        return jsonify({"status": "error", "message": "Лот уже удалён или не найден"}), 404
    return jsonify({"status": "success"})


init_db()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
