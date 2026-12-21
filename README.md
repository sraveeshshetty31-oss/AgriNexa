# Agri Nexa — Complete Mini Project Starter

Project: AI-Driven Hyper-Local Business Advisory for Rural Micro-enterprises.

## What this project implements
1. User registration and login (passwords are hashed).
2. Business profile: business type and village/town.
3. Business data collection: products, stock, cost and selling prices.
4. Daily sales record collection.
5. Local market observations: competitor price, demand and customer preferences (manually entered).
6. Pandas preprocessing: remove duplicates, handle invalid/missing numeric values and parse dates.
7. Scikit-learn Random Forest sales forecasting when there are at least 14 daily observations; a moving-average fallback is used with less history.
8. Inventory reorder-level analysis.
9. Rule-based business suggestions for stock, pricing and demand trends.
10. Dashboard, reports and CSV export.

## Technology
- Python
- Streamlit UI with HTML/CSS styling
- Flask REST API backend
- Scikit-learn
- Pandas and NumPy
- SQLite local database

## Step-by-step setup in VS Code (Windows)

### Step 1 — Extract and open
Extract `AgriNexa_Complete_MiniProject.zip`.
Open VS Code → File → Open Folder → select `AgriNexa_Complete_MiniProject`.

### Step 2 — Open terminal
VS Code → Terminal → New Terminal. Ensure the terminal is in the project root (the folder containing `requirements.txt`).

### Step 3 — Create a virtual environment
```powershell
py -m venv .venv
```

### Step 4 — Activate it
PowerShell:
```powershell
.venv\Scripts\Activate.ps1
```
If activation is blocked, use Command Prompt terminal:
```bat
.venv\Scripts\activate.bat
```

### Step 5 — Install dependencies
```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 6 — Start the backend (Terminal 1)
```bash
python -m backend.app
```
It runs at `http://127.0.0.1:5000`.
Check `http://127.0.0.1:5000/api/health`.

### Step 7 — Start the frontend (Terminal 2)
Open a second terminal using the plus icon in VS Code. Activate the environment in that terminal:
```powershell
.venv\Scripts\Activate.ps1
```
Then run:
```bash
python -m streamlit run frontend/app.py
```
Open the local URL printed in the terminal, normally `http://localhost:8501`.

Keep both terminals running while using the application.

## Test the workflow
1. Register an account and log in.
2. Add a few products with stock, cost and selling price.
3. Record daily sales for those products. For a meaningful ML forecast, enter at least 14 days of records across dates.
4. Add local market observations based on information you have actually collected.
5. Open AI / ML advisory and click Analyse my business.
6. Open Forecast & reports and generate the sales forecast.

## Important limitations and honest project claims
- This is a local academic prototype, not a deployed production system.
- Local market data is entered by the user. No live market-price, weather or competitor API is connected.
- The model forecasts quantities from the user's historical sales. It does not prove future demand and may be unreliable with sparse or irregular records.
- Recommendations combine simple business rules and recorded data; they are not a generative AI chatbot.
- SQLite is local to the computer. Authentication is suitable for a classroom prototype only; production use needs stronger security, session controls, HTTPS, backups and database hosting.
- For the mini-project demonstration, clearly label all sample or manually entered information.
