The app uses SQLite by default and creates its account table automatically, so
you can run it without installing a database server:

```powershell
$env:SECRET_KEY="a-long-random-secret"
$env:HOST="127.0.0.1"
$env:PORT="5000"
$env:FLASK_DEBUG="1"
python .\menuwebsite\database\flask\webiste.py
```

Open `http://127.0.0.1:5000/` to view the site. `HOST` defaults to
`127.0.0.1`, `PORT` to `5000`, and debug mode is enabled only when
`FLASK_DEBUG` is `1`. Use `HOST=0.0.0.0` only when you need the development
server reachable from other devices on your network.

To use MariaDB instead, select it and set its connection variables before
starting the app:

```powershell
$env:DB_ENGINE="mariadb"
$env:DB_PASSWORD="your-database-password"
$env:DB_USER="root"
$env:DB_HOST="localhost"
$env:DB_PORT="3306"
$env:DB_NAME="lema2000"
python .\menuwebsite\database\flask\webiste.py
```

Create the MariaDB database and `users` table with
`menuwebsite\database\flask\db.sql`. SQLite's database file defaults to
`menuwebsite\database\lema2000.sqlite3`; override it with `DB_PATH`.

Users register with a username, email, and password. Passwords are stored as
hashes; login uses the username. Set `SECRET_KEY` to a long random value to keep
sessions valid across app restarts.

The website includes a responsive supermarket homepage, product menu, shopping
cart, account dashboard, login and registration, about and contact pages, and a
404 page. Cart items are stored in the signed-in browser session.
"# flaskmenuside" 
