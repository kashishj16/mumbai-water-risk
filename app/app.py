"""
app.py — Mumbai Water Supply Risk dashboard.

Run:
    pip install -r requirements.txt
    python app.py
Then open http://127.0.0.1:5000

The SQLite database (mumbai_water.db) is built automatically on first run
from data/processed/*.csv if it isn't present yet — see api/db.py.
"""
from flask import Flask, render_template

from api.routes import api as api_blueprint
from api.db import ensure_db

app = Flask(__name__)
app.register_blueprint(api_blueprint)


@app.get("/")
def index():
    return render_template("index.html")


if __name__ == "__main__":
    ensure_db()
    app.run(debug=True, port=5000)
