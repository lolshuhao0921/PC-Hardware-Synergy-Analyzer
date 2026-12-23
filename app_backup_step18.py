from modern_fps_lookup import modern_fps_bp
from flask import Flask, render_template, request
import sqlite3
from pathlib import Path
from compatibility import analyze_build

app = Flask(__name__)
app.register_blueprint(modern_fps_bp)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database" / "hardware.db"

# Only these four approved database tables can be queried
TABLES = {
    "cpu": "cpu_id",
    "gpu": "gpu_id",
    "motherboard": "motherboard_id",
    "psu": "psu_id"
}


def get_database():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/", methods=["GET", "POST"])
def index():

    if not DB_PATH.is_file():
        return "Database not found. Run setup_hardware.py first.", 500

    conn = get_database()

    try:
        # Load selectable hardware from the database
        catalogs = {}

        for category, id_column in TABLES.items():
            rows = conn.execute(
                f"""
                SELECT {id_column} AS id, brand, model
                FROM {category}
                ORDER BY brand, model
                """
            ).fetchall()

            catalogs[category] = [
                {
                    "id": row["id"],
                    "label": f"{row['brand']} {row['model']}"
                }
                for row in rows
            ]

        selected = {}
        error = None

        if request.method == "POST":

            for category, id_column in TABLES.items():
                value = request.form.get(
                    f"{category}_id", ""
                )

                if not value.isdigit():
                    error = f"Please select a valid {category}."
                    break

                row = conn.execute(
                    f"SELECT * FROM {category} "
                    f"WHERE {id_column} = ?",
                    (int(value),)
                ).fetchone()

                if row is None:
                    error = f"Selected {category} was not found."
                    break

                selected[category] = dict(row)

        analysis = None

        if selected and not error:
            analysis = analyze_build(selected, conn)

        return render_template(
            "index.html",
            catalogs=catalogs,
            selected=selected if not error else {},
            analysis=analysis,
            error=error
        )

    finally:
        conn.close()


if __name__ == "__main__":
    app.run(debug=True)
