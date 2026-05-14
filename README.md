# SmartSpend AI - Personal Expense Tracker

SmartSpend AI is a complete, modern **AI-Powered Expense Tracker Application** designed using Python with a highly professional graphical user interface (GUI). Built using **CustomTkinter** for a state-of-the-art, mobile-inspired aesthetic, it offers fully local secure database management, predictive statistical AI insights, dynamic data visualization, and customizable financial limits.

This project is fully scalable, production-grade, and serves as an excellent technical showcase for resume portfolios, placements, and internships.

---

## 🌟 Features

### 1. Secure User Authentication
* **Robust Signup/Signin System:** Fully separate user accounts and secure data sandbox.
* **High-Grade Hashing:** PBKDF2-HMAC-SHA256 with cryptographically unique random salt per password to protect data.

### 2. Automated AI Financial Insights & Budgeting
* **Predictive Forecasting:** Uses Pandas analytics to trend-line historical spending and predict next month's budget.
* **Behavioral Insights:** Evaluates month-over-month volatility, flags spikes in discretionary categories, and provides tailored 50/30/20 budget advice.
* **Live Alert System:** Dynamic threshold progress-bars visual cues (Green, Warning-Amber, Overspent-Red).

### 3. Advanced Financial Log & Actions (CRUD)
* Full income/expense lifecycle support spanning diverse pre-set categories (Food, Travel, Health, Salary, etc.).
* Built-in visual **Date-picker (tkcalendar)** and comprehensive filters (Type, Category, Word Search).
* Seamless data integrity supported by a locally self-managed SQLite engine.

### 4. Modern UI/UX
* **Theme Swapper:** Smoothly switch between immersive Dark Mode (Slate/Indigo palette) and classic Light Mode.
* **Dynamic Navigation:** Modern sidebar selector layout with interactive status tracking dashboard cards.
* Fully responsive desktop geometry.

### 5. Visualization & Reports
* **Charts Panel:** Pie donut breakdown, monthly grouped dynamic comparative bars, and daily cumulative spending plots.
* **Data Exports:** Clean CSV table generator and stylized PDF financial statement generation utilizing custom `fpdf` layouts.

---

## 🛠️ Tech Stack

* **GUI Engine:** CustomTkinter, Tkinter
* **Storage Core:** SQLite 3
* **Analytics:** Pandas, NumPy
* **Visualizations:** Matplotlib
* **Reporting:** FPDF2 (Python PDF generator)
* **Utilities:** Hashlib, tkcalendar

---

## 📂 Project Structure

```bash
smartspend/
│
├── main.py              # Application entry point & View State controller
├── requirements.txt     # Required third-party PIP dependencies
├── README.md            # Setup and implementation guide
│
├── auth/
│   └── auth_manager.py  # Hash verification and Auth controller logic
│
├── database/
│   ├── finance.db       # Local SQLite DB (Auto-created on startup)
│   └── db_manager.py    # Structured SQL schema and query manager
│
├── gui/
│   ├── auth_view.py     # Signup & Log in pages
│   ├── app_frame.py     # Master wrapper (Sidebar navigation & themes)
│   ├── dashboard_view.py# Main Hub: summary metrics & AI insight scroll
│   ├── transactions_view.py # Financial ledger, Modals, CSV/PDF actions
│   ├── analytics_view.py # Houses Matplotlib embedded widgets
│   └── budget_view.py   # Core settings & budget limiting control
│
├── charts/
│   └── chart_generator.py# Analytical chart formatting core
│
├── utils/
│   ├── config.py        # Global app session, paths, and palette settings
│   ├── helpers.py       # CSV and PDF file output generator functions
│   └── ai_advisor.py    # Statistics-based AI advisor engine logic
│
└── reports/             # Auto-generated PDF and CSV export artifacts
```

---

## 🚀 Installation & Execution

### Prerequisites
* Ensure **Python 3.8 or higher** is installed on your system.

### Setup Instructions

1. **Clone/Download the project folder:**
   Navigate to the folder using a terminal.

2. **Create a virtual environment (Recommended):**
   ```powershell
   # On Windows:
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. **Install necessary dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Run the application:**
   ```powershell
   python main.py
   ```
   *Note: On first-time startup, a sample transaction dataset is automatically populated in the SQL container for new sign-ups so that you can immediately view filled charts and dynamic metrics.*

---

## 💡 Resume-Ready Highlights (Resume Points)

* **Full-Stack Desktop Engineering:** Created a production-grade local financial log app using **Python** and **CustomTkinter** leveraging OOP, implementing responsive custom card grids, smooth sidebar view navigation, and dynamic view refresh cycles.
* **Local DB Administration:** Configured a secure, normalized relational schema in **SQLite3** managing User, Transaction, and Budget tables with foreign key referential integrity and SQL constraints.
* **Secure Hashing Protocol:** Built an authentication vault deploying custom cryptographic PBKDF2-HMAC hashing paired with per-user random salts safeguarding system records locally.
* **AI Statistical Engine:** Programmed an analytics pipeline powered by **Pandas** generating live algorithmic financial suggestions, anomaly detection (spending spikes), and predictive next-month forecasting.
* **Data Vis & Document Rendering:** Integrated embedded dynamic **Matplotlib** analytical charts within GUI canvas containers, and engineered automated **FPDF2** styled PDF report exporting handlers.

---

## ☁️ AWS Deployment & Monitoring

### Architecture
The application is containerized and deployed on **AWS ECS Fargate** with full observability via **CloudWatch** and alerting via **SNS**.

```
ECS Fargate (Container) → CloudWatch (Metrics/Logs) → Alarms → SNS (Email)
```

### Prerequisites
- **AWS CLI** configured with credentials (`aws configure`)
- **Docker** installed and running
- An **AWS account** with permissions for ECS, ECR, CloudWatch, SNS, IAM

### Quick Deploy
```bash
# 1. Copy and configure environment
cp .env.example .env
# Edit .env with your AWS credentials, email, etc.

# 2. Deploy everything (build + push + CloudFormation)
chmod +x scripts/deploy.sh
./scripts/deploy.sh --full
```

### CloudWatch Alarms (6 Total)
| Alarm | Metric | Threshold | Action |
|---|---|---|---|
| HighCPU | CPUUtilization | > 80% for 5min | SNS Email |
| HighMemory | MemoryUtilization | > 80% for 5min | SNS Email |
| UnhealthyHosts | UnHealthyHostCount | > 0 | SNS Email |
| HTTP5xxErrors | HTTPCode_5XX | > 10 in 5min | SNS Email |
| HighErrorRate | AppErrorCount (Custom) | > 5 in 5min | SNS Email |
| BudgetOverspend | BudgetUtilization (Custom) | > 100% | SNS Email |

### API Endpoints
| Method | Path | Description |
|---|---|---|
| GET | `/health` | Health check (ALB + ECS) |
| GET | `/api/status` | App status with metrics |
| POST | `/api/auth/login` | User login |
| POST | `/api/auth/register` | New user registration |
| GET | `/api/transactions` | List transactions |
| POST | `/api/transactions` | Create transaction |
| GET | `/api/summary` | Financial summary |
| POST | `/api/test-alert` | Trigger test SNS alert |

### Monitoring Dashboard
Open `dashboard/index.html` in a browser for a real-time monitoring UI showing alarm states, metrics, and notification logs.

### Teardown
```bash
aws cloudformation delete-stack --stack-name SmartSpendMonitoring --region us-east-1
```

---

## 📂 Full Project Structure
```
smartspend/
├── main.py                  # Desktop GUI entry point
├── app.py                   # Flask REST API (containerized)
├── Dockerfile               # Multi-stage production container
├── docker-compose.yml       # Local development compose
├── requirements.txt         # Python dependencies
├── .env.example             # AWS configuration template
├── aws/
│   └── cloudformation-stack.yaml  # Full IaC stack
├── scripts/
│   ├── deploy.sh            # Automated deployment
│   └── setup-alerts.sh      # Manual alarm setup
├── monitoring/
│   ├── cloudwatch_metrics.py # Custom CloudWatch metrics
│   └── sns_notifier.py      # SNS notification publisher
├── dashboard/
│   └── index.html           # Monitoring web dashboard
├── auth/
│   └── auth_manager.py
├── database/
│   ├── db_manager.py
│   └── finance.db
├── gui/ ...
├── charts/ ...
├── utils/ ...
└── reports/
```

---

## 🚀 Future Improvements

* **Gemini/OpenAI API Integration:** Natural language querying for expense logs.
* **Recurring Transactions:** Cron-style automation for monthly bills.
* **Slack/Webhook Alerts:** Additional notification channels beyond email.
