# Data Autopilot React frontend

From the repository root:

```powershell
cd frontend
npm.cmd install
npm.cmd run build
cd ..
python app.py
```

Open `http://127.0.0.1:8000`.

For frontend development, run `npm.cmd run dev` inside `frontend` and `python app.py` in a second terminal. Vite proxies `/api` requests to port 8000.
