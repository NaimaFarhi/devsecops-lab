import os
import re
import sqlite3
import subprocess
import yaml
from flask import Flask, request, abort

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "changeme-in-production")

def db():
    return sqlite3.connect("users.db")

@app.route("/")
def index():
    return "vuln-app up"

@app.route("/user")
def user():
    name = request.args.get("name", "")
    rows = db().execute("SELECT * FROM users WHERE name = ?", (name,)).fetchall()
    return str(rows)

@app.route("/ping")
def ping():
    host = request.args.get("host", "127.0.0.1")
    if not re.fullmatch(r"[A-Za-z0-9.\-]{1,253}", host):
        abort(400)
    return subprocess.check_output(["ping", "-c", "1", host])

@app.route("/load", methods=["POST"])
def load():
    return str(yaml.safe_load(request.data))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
