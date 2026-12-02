import os
import sqlite3

def connect_to_database():
    engine = os.environ.get("DB_ENGINE", "sqlite").lower()
    if engine == "sqlite":
        database_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        database_path = os.environ.get(
            "DB_PATH",
            os.path.join(database_dir, "lema2000.sqlite3"),
        )
        parent_dir = os.path.dirname(database_path)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)
        conn = sqlite3.connect(database_path)
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    email TEXT NOT NULL UNIQUE,
                    password TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    price REAL NOT NULL,
                    stock INTEGER NOT NULL DEFAULT 100
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    order_date TEXT DEFAULT CURRENT_TIMESTAMP,
                    total REAL NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS order_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    product_id INTEGER NOT NULL,
                    quantity INTEGER NOT NULL,
                    price REAL NOT NULL,
                    FOREIGN KEY (order_id) REFERENCES orders(id),
                    FOREIGN KEY (product_id) REFERENCES products(id)
                )
                """
            )
            conn.commit()
        except sqlite3.Error:
            conn.close()
            raise
        return conn

    if engine != "mariadb":
        raise RuntimeError("DB_ENGINE must be 'sqlite' or 'mariadb'.")

    try:
        import mariadb
    except ImportError as exc:
        raise RuntimeError(
            "MariaDB support is not installed. Install the 'mariadb' package."
        ) from exc

    password = os.environ.get("DB_PASSWORD")
    if not password:
        raise RuntimeError("Set DB_PASSWORD when DB_ENGINE is 'mariadb'.")

    return mariadb.connect(
        user=os.environ.get("DB_USER", "root"),
        password=password,
        host=os.environ.get("DB_HOST", "localhost"),
        port=int(os.environ.get("DB_PORT", "3306")),
        database=os.environ.get("DB_NAME", "lema2000"),
    )
    