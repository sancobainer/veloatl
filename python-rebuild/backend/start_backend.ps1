# VELO ATL — Django Backend
# Run this in one terminal: .\start_backend.ps1

Write-Host "`n[1/4] Installing backend dependencies..." -ForegroundColor Cyan
pip install -r requirements.txt

Write-Host "`n[2/4] Running migrations..." -ForegroundColor Cyan
python manage.py makemigrations api
python manage.py migrate

Write-Host "`n[3/4] Seeding curated routes..." -ForegroundColor Cyan
python manage.py seed_routes

Write-Host "`n[4/4] Fetching civic data from SeeClickFix..." -ForegroundColor Cyan
python manage.py fetch_civic_data --sources seeclickfix --limit 20

Write-Host "`n✓ Starting Django API at http://localhost:8000`n" -ForegroundColor Green
python manage.py runserver
