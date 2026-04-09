# VELO ATL — Python Rebuild

Django + GeoDjango backend · Streamlit + Leaflet frontend

## Quick Start (Docker — recommended)

```bash
cd python-rebuild
docker-compose up --build
```

- **Streamlit app**: http://localhost:8501
- **Django API**: http://localhost:8000/api/
- **Django admin**: http://localhost:8000/admin/

---

## Local Dev (no Docker)

### Backend

```bash
cd backend

# Install GDAL/SpatiaLite (macOS)
brew install gdal spatialite-tools

# Install GDAL/SpatiaLite (Ubuntu/Debian)
sudo apt install gdal-bin libgdal-dev libsqlite3-mod-spatialite

pip install -r requirements.txt

# Set SpatiaLite path (macOS example)
export SPATIALITE_LIBRARY_PATH=$(brew --prefix)/lib/mod_spatialite.dylib
# Ubuntu:
# export SPATIALITE_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu/mod_spatialite.so

python manage.py migrate
python manage.py seed_routes
python manage.py fetch_civic_data --sources seeclickfix --limit 100
python manage.py runserver
```

### Frontend

```bash
cd frontend
pip install -r requirements.txt
streamlit run app.py
```

---

## Architecture

```
┌─────────────────────────────────┐   REST API   ┌────────────────────────┐
│  Streamlit Frontend :8501       │ ──────────►  │  Django Backend :8000  │
│                                 │              │                        │
│  • Leaflet map (HTML component) │              │  • GeoDjango models    │
│  • session_state caching        │              │  • /api/issues/        │
│  • Sidebar: routes + civic      │              │  • /api/routes/        │
│  • Map ONLY rebuilds on data    │              │  • /api/votes/         │
│    change, not widget clicks    │              │  • SpatiaLite DB       │
└─────────────────────────────────┘              └────────────────────────┘
```

## Map Performance Strategy

The Leaflet map is rendered as a static HTML string via `st.components.v1.html()`.
It only rebuilds when the **data** changes (new route selected, layers toggled, issues loaded).
Sidebar scrolling, reading cards, and other UI interactions do **not** trigger a map rebuild.

This is enforced by hashing all map inputs and storing the rendered HTML in `st.session_state`.

## Django Management Commands

```bash
# Fetch civic issues from SeeClickFix + Reddit
python manage.py fetch_civic_data

# Fetch specific source only
python manage.py fetch_civic_data --sources seeclickfix
python manage.py fetch_civic_data --sources reddit --limit 20

# Seed curated bike routes
python manage.py seed_routes
```
