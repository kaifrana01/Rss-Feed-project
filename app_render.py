import os
import threading
import schedule
import time
from flask import Flask, render_template, request, redirect, url_for, session

from database import init_db
from analytics import get_all_analytics
from data_fetcher import fetch_all, KEYWORDS, PLATFORMS

app = Flask(__name__, template_folder="templates")
app.secret_key = os.environ.get("SECRET_KEY", "polipost-secret-key-2025")


@app.route("/")
def dashboard():
    if "theme" in request.args:
        session["theme"] = request.args.get("theme", "dark")

    theme    = session.get("theme", "dark")
    period   = request.args.get("period", "daily")
    platform = request.args.get("platform", "")
    keyword  = request.args.get("keyword", "")
    q        = request.args.get("q", "")

    data = get_all_analytics(theme=theme, period=period,
                             platform=platform, keyword=keyword, q=q)

    return render_template(
        "dashboard.html",
        keywords=KEYWORDS,
        platforms=list(PLATFORMS.keys()),
        period=period,
        theme=theme,
        sel_platform=platform,
        sel_keyword=keyword,
        q=q,
        **data,
    )


@app.route("/fetch", methods=["POST"])
def trigger_fetch():
    def _run():
        fetch_all()
    threading.Thread(target=_run, daemon=True).start()
    return redirect(url_for("dashboard"))


def _scheduled_fetch():
    print("[SCHEDULER] Starting scheduled fetch …")
    fetch_all()
    print("[SCHEDULER] Done.")


def start_scheduler():
    schedule.every(6).hours.do(_scheduled_fetch)

    def _loop():
        while True:
            schedule.run_pending()
            time.sleep(60)

    threading.Thread(target=_loop, daemon=True).start()


if __name__ == "__main__":
    init_db()
    threading.Thread(target=fetch_all, daemon=True).start()
    start_scheduler()

    port = int(os.environ.get("PORT", 5000))
    print("\n" + "=" * 60)
    print("  PoliPost Intelligence Dashboard")
    print(f"  Open: http://0.0.0.0:{port}")
    print("=" * 60 + "\n")

    app.run(host="0.0.0.0", port=port, debug=False)
