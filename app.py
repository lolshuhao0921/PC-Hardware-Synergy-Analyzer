from flask import Flask, render_template, request
from pathlib import Path
import sqlite3

from compatibility import analyze_build
from modern_fps_lookup import modern_fps_bp
from fps_service import get_fps_options, find_fps
from display_recommendation import recommend_monitor
from bottleneck_analysis import analyze_bottleneck
from upgrade_recommendation import recommend_upgrades
from build_summary import summarize_build
from ml_support import get_ml_status
from ml_prediction import predict_experimental

app = Flask(__name__)
app.register_blueprint(modern_fps_bp)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database" / "hardware.db"

# Only these four approved database tables can be queried
TABLES = {
    "cpu": "cpu_id",
    "gpu": "gpu_id",
    "motherboard": "motherboard_id",
    "psu": "psu_id",
    "ram": "ram_id",
    "storage": "storage_id"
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


        # Load gaming benchmark options
        fps_options = get_fps_options()

        # Store selected hardware IDs
        selected_hardware = {
            category: request.form.get(f"{category}_id", "")
            for category in TABLES
        }

        # Store selected game, resolution and preset
        fps_form = {
            "game": request.form.get("game", ""),
            "resolution": request.form.get("resolution", ""),
            "preset_id": request.form.get("preset_id", "")
        }

        # Initialize analysis results
        selected = {}
        analysis = None
        fps_matches = []
        fps_message = None
        monitor_recommendation = None
        bottleneck_result = None
        upgrade_recommendations = None
        build_summary = None
        ml_status = None
        ml_prediction = None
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
            
                # Check hardware compatibility
                analysis = analyze_build(selected, conn)
                build_summary = summarize_build(analysis)

                # Find matching FPS benchmark
                fps_matches = find_fps(
                    selected["cpu"]["model"],
                    selected["gpu"]["model"],
                    fps_form["game"],
                    fps_form["resolution"],
                    fps_form["preset_id"]
                )

                # NEW: Check machine learning availability
                ml_status = get_ml_status(
                    selected["cpu"]["model"],
                    selected["gpu"]["model"],
                    fps_matches
                )

                # Experimental Random Forest demonstration
                ml_prediction = predict_experimental(
                    selected["cpu"]["model"],
                    selected["gpu"]["model"],
                    fps_form["game"],
                    fps_form["resolution"],
                    fps_form["preset_id"]
                )

                
                # Monitor recommendation
                monitor_recommendation = recommend_monitor(
                    fps_matches,
                    fps_form["resolution"]
                )

                # NEW: CPU/GPU benchmark comparison
                bottleneck_result = analyze_bottleneck(
                    fps_matches
                )


                # NEW: Hardware upgrade recommendations
                upgrade_recommendations = recommend_upgrades(
                    selected,
                    bottleneck_result,
                    conn
                )

                # Display a message if no benchmark matches
                if not fps_matches:
                    fps_message = (
                        "No exact benchmark is available "
                        "for this CPU, GPU, game, resolution "
                        "and graphics preset. "
                        "FPS prediction is not yet supported "
                        "for this configuration."
                    )


        
        return render_template(
            "index.html",
            catalogs=catalogs,
            selected=selected if not error else {},
            analysis=analysis,
            error=error,
            fps_options=fps_options,
            fps_form=fps_form,
            fps_matches=fps_matches,
            fps_message=fps_message,
            selected_hardware=selected_hardware,
            monitor_recommendation=monitor_recommendation,
            bottleneck_result=bottleneck_result,
            upgrade_recommendations=upgrade_recommendations,
            build_summary=build_summary,
            ml_status=ml_status,
            ml_prediction=ml_prediction
        )

    finally:
        conn.close()

if __name__ == "__main__":
    app.run(debug=True)
