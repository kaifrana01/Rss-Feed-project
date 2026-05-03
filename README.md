# PoliPost Tracker Dashboard

## Local Run
```bash
pip install -r requirements_render.txt
python app.py
```
Open http://localhost:5000

## Render Deploy (Free Tier)

1. Push to GitHub repo
2. render.com → New Web Service → Connect GitHub repo
3. Settings:
   - Runtime: Python 3.12.7 (from runtime.txt)
   - Build: `pip install -r requirements_render.txt`
   - Start: `gunicorn app:app` (from Procfile)
4. Environment Vars:
   - `SECRET_KEY`: Generate (e.g. python -c "import secrets; print(secrets.token_urlsafe(32))")
   - `NEWSAPI_KEY`: Optional (newsapi.org)
5. Deploy → Live URL ready

**Note**: SQLite DB ephemeral - data resets on restart. Scheduler runs every 6h.

## Features
- RSS fetch from 6 platforms + NewsAPI
- Plotly charts, Pandas analytics
- Dark/light theme
- Responsive UI
