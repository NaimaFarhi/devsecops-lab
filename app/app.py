import sqlite3
import subprocess
import yaml
from flask import Flask, request

app = Flask(__name__)
app.config["SECRET_KEY"] = "dev-secret-123"          # planted: hardcoded secret

def db():
    return sqlite3.connect("users.db")

@app.route("/")
def index():
    return "vuln-app up"

@app.route("/user")
def user():
    name = request.args.get("name", "")
    # planted: SQL injection (string formatting)
    rows = db().execute(f"SELECT * FROM users WHERE name = '{name}'").fetchall()
    return str(rows)

@app.route("/ping")
def ping():
    host = request.args.get("host", "127.0.0.1")
    # planted: command injection
    return subprocess.check_output(f"ping -c 1 {host}", shell=True)

@app.route("/load", methods=["POST"])
def load():
    # planted: unsafe YAML deserialization
    return str(yaml.load(request.data, Loader=yaml.Loader))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)    # planted: debug mode
