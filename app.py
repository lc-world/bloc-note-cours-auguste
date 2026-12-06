import os
import sqlite3
import hashlib
import hmac
import base64
from pathlib import Path
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "mesonote.db"

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "cle-de-developpement-a-remplacer")

# Les mots de passe sont stockés sous forme de dérivés PBKDF2, jamais en clair.
ACCOUNTS = {
    "L.COQUET": {
        "role": "professeur",
        "salt": "nZqBBNpkrN5UpVwqjboKAg==",
        "password_hash": "emIkkgDf2c-huZRztAw3hJGzM9J9WvUu7Bx0VBrZ51I=",
    },
    "A.COQUET": {
        "role": "eleve",
        "salt": "0N7XdOLTQdis23xNyIwTUw==",
        "password_hash": "h1usjhjissdJ1iyeR83VN0Xw8Haj78jcfp1qi-AYSO4=",
    },
}


def verifier_mot_de_passe(mot_de_passe, compte):
    salt = base64.urlsafe_b64decode(compte["salt"])
    derive = hashlib.pbkdf2_hmac(
        "sha256", mot_de_passe.encode("utf-8"), salt, 600_000
    )
    resultat = base64.urlsafe_b64encode(derive).decode("ascii")
    return hmac.compare_digest(resultat, compte["password_hash"])


def get_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db


def initialiser_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS devoirs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titre TEXT NOT NULL,
                matiere TEXT NOT NULL,
                description TEXT DEFAULT '',
                date_limite TEXT DEFAULT '',
                lien TEXT DEFAULT '',
                fichier TEXT DEFAULT '',
                cree_le TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS devoirs_faits (
                devoir_id INTEGER PRIMARY KEY,
                fait INTEGER NOT NULL DEFAULT 0
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS cours (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titre TEXT NOT NULL,
                matiere TEXT NOT NULL,
                contenu TEXT NOT NULL,
                cree_le TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS notes_eleve (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titre TEXT NOT NULL,
                contenu TEXT DEFAULT '',
                modifie_le TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS liens_utiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titre TEXT NOT NULL,
                url TEXT NOT NULL,
                cree_le TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def connexion_requise(role=None):
    def decorateur(fonction):
        @wraps(fonction)
        def wrapper(*args, **kwargs):
            if "identifiant" not in session:
                return redirect(url_for("connexion"))
            if role and session.get("role") != role:
                return redirect(url_for("accueil"))
            return fonction(*args, **kwargs)
        return wrapper
    return decorateur


@app.route("/", methods=["GET", "POST"])
def connexion():
    if request.method == "POST":
        identifiant = request.form.get("identifiant", "").strip().upper()
        mot_de_passe = request.form.get("mot_de_passe", "")
        compte = ACCOUNTS.get(identifiant)
        if compte and verifier_mot_de_passe(mot_de_passe, compte):
            session.clear()
            session["identifiant"] = identifiant
            session["role"] = compte["role"]
            return redirect(url_for("accueil"))
        flash("Identifiant ou mot de passe incorrect.")
    if "identifiant" in session:
        return redirect(url_for("accueil"))
    return render_template("connexion.html")


@app.route("/accueil")
@connexion_requise()
def accueil():
    if session["role"] == "professeur":
        return redirect(url_for("professeur"))
    return redirect(url_for("eleve"))


@app.route("/professeur")
@connexion_requise("professeur")
def professeur():
    with get_db() as db:
        devoirs = db.execute("SELECT * FROM devoirs ORDER BY cree_le DESC").fetchall()
        cours = db.execute("SELECT * FROM cours ORDER BY cree_le DESC").fetchall()
        liens = db.execute("SELECT * FROM liens_utiles ORDER BY cree_le DESC").fetchall()
    return render_template("professeur.html", devoirs=devoirs, cours=cours, liens=liens)


@app.route("/eleve")
@connexion_requise("eleve")
def eleve():
    with get_db() as db:
        devoirs = db.execute("""
            SELECT d.*, COALESCE(f.fait, 0) AS fait
            FROM devoirs d
            LEFT JOIN devoirs_faits f ON f.devoir_id = d.id
            ORDER BY d.date_limite, d.cree_le DESC
        """).fetchall()
        cours = db.execute("SELECT * FROM cours ORDER BY cree_le DESC").fetchall()
        liens = db.execute("SELECT * FROM liens_utiles ORDER BY cree_le DESC").fetchall()
        notes = db.execute("SELECT * FROM notes_eleve ORDER BY modifie_le DESC").fetchall()
    return render_template(
        "eleve.html", devoirs=devoirs, cours=cours, liens=liens, notes=notes
    )


@app.route("/deconnexion")
def deconnexion():
    session.clear()
    return redirect(url_for("connexion"))


initialiser_db()

if __name__ == "__main__":
    app.run(debug=True)
