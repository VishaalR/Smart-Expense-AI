# SMART EXPENSE AI 
> **"AI-Powered Personal Expense Tracking and Prediction System"**

SmartExpenseAI is a complete, production-quality personal finance web application built using Python 3.11, FastAPI, SQLAlchemy, SQLite, Scikit-Learn, and Vanilla HTML5/CSS3/JavaScript with Chart.js.

It features genuine machine learning time-series forecasting of monthly expenses, budget monitoring, rule-based AI financial insights, isolation forest anomaly detection, and CSV transaction ingestion.

---

## 🌟 Key Features

1. **JWT Authentication & User Isolation**: Secure registration & login. Every query strictly enforces user-level data isolation (`user_id = current_user.id`).
2. **Transaction Management**: Record, list, search, filter, edit, and delete Income and Expense transactions across 14+ categories and payment methods (UPI, Card, Cash, Bank Transfer).
3. **CSV Data Import**: Bulk import transaction data from CSV files with row-by-row validation.
4. **Budget System**: Set overall monthly and category-specific budgets with real-time tracking, remaining balance, utilization percentage, and alert badges.
5. **Real Machine Learning Forecasting**:
   - Time-series monthly expense prediction using `RandomForestRegressor`, `LinearRegression`, and `DummyRegressor`.
   - **Chronological train/test splitting** (no data leakage, no shuffling).
   - **Strict Data Sufficiency Requirement**: Requires **at least 3 complete historical months**. Refuses prediction with explicit explanation if data is insufficient.
   - Evaluates real validation metrics: MAE, RMSE, and R² score.
   - Prediction non-negativity enforcement (`max(pred, 0)`).
   - Feature importance breakdown explaining factors behind predictions.
6. **Predicted Month-End vs Budget Comparison**: Compares actual current spending and ML forecast against monthly budget limits to project budget overruns.
7. **Rule-Based Financial Insights**: Automatically generates actionable insights regarding spending growth rate, highest expense categories, daily velocity, and savings rate.
8. **Unusual Spending Anomaly Detection**: Uses `IsolationForest` and robust Z-Scores to flag statistical outliers in expense records without misleading fraud claims.
9. **Interactive Dashboard**: Modern glassmorphic dark-mode UI with dynamic Chart.js visualizations.

---

## 🛠️ Technology Stack

- **Backend**: Python 3.11, FastAPI, Uvicorn, SQLAlchemy 2.0 ORM, SQLite, Pydantic v2, PyJWT, Bcrypt.
- **Data & ML**: Pandas, NumPy, Scikit-Learn, Joblib.
- **Frontend**: HTML5, CSS3 (Vanilla Glassmorphism), Vanilla JavaScript, Chart.js.
- **Testing**: Pytest, Httpx.

---

## 📂 Project Structure

```
SmartExpenseAI/
├── app/
│   ├── core/           # Config & JWT Security
│   ├── database/       # SQLAlchemy Engine & DB Models
│   ├── schemas/        # Pydantic Request/Response Models
│   ├── services/       # Business Logic Services
│   ├── routers/        # FastAPI REST API Endpoints
│   └── ml/             # ML Predictor & Anomaly Detector
├── frontend/           # HTML, CSS & Vanilla JS UI
├── data/               # Real Sample CSV (8 months data)
├── models/             # Saved Joblib Trained ML Models
├── tests/              # Pytest Unit & Integration Tests
├── .env.example
├── render.yaml         # Render deployment blueprint
├── requirements.txt
├── README.md
└── run.py              # Application Entry Point
```

---

## 🚀 Quick Setup & Installation

### 1. Prerequisites
- Python 3.11 installed on Windows.

### 2. Environment & Dependency Installation
Open terminal in project root folder:

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment (Windows)
.\venv\Scripts\activate

# Install required dependencies
pip install -r requirements.txt

# Configure environment variables (optional for local SQLite development)
copy .env.example .env
```

---

## 🏃 Running the Application

Start the application server using:

```bash
python run.py
```
or:
```bash
uvicorn app.main:app --reload
```

Open your browser and navigate to:
👉 **`http://127.0.0.1:8000`**

- **Interactive Swagger API Docs**: `http://127.0.0.1:8000/docs`
- **ReDoc Documentation**: `http://127.0.0.1:8000/redoc`

---

## 🎬 Step-by-Step Demo Flow

1. Open `http://127.0.0.1:8000/register` and register an account:
   - **Name**: Demo User
   - **Email**: demo@example.com
   - **Password**: Demo@12345
2. Log in with your credentials.
3. On the **Dashboard**, click **"📁 Import CSV"** and select `data/sample_transactions.csv`.
4. Click **Upload & Import CSV**. All 8 months of historical income/expense records will populate automatically!
5. View updated metrics, Income vs Expense bar charts, and Category breakdown doughnut chart.
6. Click **"🎯 Set Budget"** and set an Overall Monthly Budget (e.g. ₹25,000 for August 2026).
7. Navigate to **"ML Forecast"** (`/predictions`). The machine learning model will train chronologically on your historical dataset, calculate MAE/RMSE/R², display feature importances, and present next month's forecasted expense along with budget overrun status!
8. Add a new manual transaction or edit an existing record to see real-time database updates reflect across analytics and prediction endpoints.

---

## 🧪 Running Pytest Test Suite

To run all automated tests for Auth, Transactions, User Isolation, CSV Import, Budgets, Analytics, and ML Prediction:

```bash
pytest
```

---

## 🔒 Security & Best Practices

- Passwords are strictly hashed with `bcrypt` before storage.
- All requests authenticate via JWT `Bearer` headers.
- User data isolation is enforced at every DB query boundary.
- Banking credentials and UPI PINs are never requested or stored.
