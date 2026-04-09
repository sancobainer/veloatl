# VELO ATL — Streamlit Frontend
# Run this in a SECOND terminal after start_backend.ps1 is running

Write-Host "`n[1/2] Installing frontend dependencies..." -ForegroundColor Cyan
python -m pip install -r requirements.txt

Write-Host "`n[2/2] Starting Streamlit at http://localhost:8501`n" -ForegroundColor Green
python -m streamlit run app.py --server.port 8501 --server.headless true
