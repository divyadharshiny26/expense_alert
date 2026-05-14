import os
import sqlite3
import datetime
from datetime import date, timedelta
import random

class DatabaseManager:
    def __init__(self, db_path="database/finance.db"):
        # Ensure directory exists
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db_path = db_path
        self.init_db()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            # Create users table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    salt TEXT NOT NULL,
                    currency TEXT DEFAULT '₹',
                    email TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            # Create transactions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    type TEXT NOT NULL CHECK(type IN ('Income', 'Expense')),
                    category TEXT NOT NULL,
                    amount REAL NOT NULL,
                    transaction_date DATE NOT NULL,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            ''')
            # Create budgets table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS budgets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    month_year TEXT NOT NULL, -- format 'YYYY-MM'
                    limit_amount REAL NOT NULL,
                    UNIQUE(user_id, month_year),
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            ''')
            conn.commit()

    # --- User Methods ---
    def add_user(self, username, password_hash, salt, email=None, currency='₹'):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO users (username, password_hash, salt, email, currency)
                    VALUES (?, ?, ?, ?, ?)
                ''', (username, password_hash, salt, email, currency))
                conn.commit()
                return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None # Username already exists

    def get_user_by_username(self, username):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
            return cursor.fetchone()

    def get_user_by_id(self, user_id):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            return cursor.fetchone()

    def update_user_currency(self, user_id, currency):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET currency = ? WHERE id = ?", (currency, user_id))
            conn.commit()

    # --- Transaction Methods ---
    def add_transaction(self, user_id, t_type, category, amount, t_date, description):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO transactions (user_id, type, category, amount, transaction_date, description)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (user_id, t_type, category, amount, t_date, description))
            conn.commit()
            return cursor.lastrowid

    def update_transaction(self, transaction_id, t_type, category, amount, t_date, description):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE transactions 
                SET type = ?, category = ?, amount = ?, transaction_date = ?, description = ?
                WHERE id = ?
            ''', (t_type, category, amount, t_date, description, transaction_id))
            conn.commit()

    def delete_transaction(self, transaction_id):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
            conn.commit()

    def get_transactions(self, user_id, start_date=None, end_date=None, category=None, t_type=None, search=None):
        query = "SELECT * FROM transactions WHERE user_id = ?"
        params = [user_id]

        if start_date:
            query += " AND transaction_date >= ?"
            params.append(start_date)
        if end_date:
            query += " AND transaction_date <= ?"
            params.append(end_date)
        if category and category != "All":
            query += " AND category = ?"
            params.append(category)
        if t_type and t_type != "All":
            query += " AND type = ?"
            params.append(t_type)
        if search:
            query += " AND (description LIKE ? OR category LIKE ?)"
            search_param = f"%{search}%"
            params.append(search_param)
            params.append(search_param)

        query += " ORDER BY transaction_date DESC, created_at DESC"

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return cursor.fetchall()

    def get_financial_summary(self, user_id, month_year=None):
        """Returns total income, expense and balance for user. Optional filter by YYYY-MM."""
        query_base = "SELECT SUM(amount) FROM transactions WHERE user_id = ? AND type = ?"
        params_income = [user_id, 'Income']
        params_expense = [user_id, 'Expense']

        if month_year:
            query_base += " AND strftime('%Y-%m', transaction_date) = ?"
            params_income.append(month_year)
            params_expense.append(month_year)

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query_base, params_income)
            total_income = cursor.fetchone()[0] or 0.0

            cursor.execute(query_base, params_expense)
            total_expense = cursor.fetchone()[0] or 0.0

        return {
            'total_income': total_income,
            'total_expense': total_expense,
            'balance': total_income - total_expense
        }

    # --- Budget Methods ---
    def set_budget(self, user_id, month_year, limit_amount):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO budgets (user_id, month_year, limit_amount)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id, month_year) DO UPDATE SET limit_amount = excluded.limit_amount
            ''', (user_id, month_year, limit_amount))
            conn.commit()

    def get_budget(self, user_id, month_year):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT limit_amount FROM budgets WHERE user_id = ? AND month_year = ?", (user_id, month_year))
            row = cursor.fetchone()
            return row[0] if row else None

    # --- Demo Data Population ---
    def insert_sample_data(self, user_id):
        """Populate the database with sample data for demonstration."""
        categories_expense = ['Food', 'Travel', 'Shopping', 'Bills', 'Entertainment', 'Health', 'Others']
        categories_income = ['Salary', 'Others']
        
        today = date.today()
        
        # Insert current and past two months data
        with self.get_connection() as conn:
            cursor = conn.cursor()
            # Check if transactions exist already
            cursor.execute("SELECT COUNT(*) FROM transactions WHERE user_id = ?", (user_id,))
            if cursor.fetchone()[0] > 0:
                return # Already has data
            
            # Populate Budgets for current and last month
            current_month_str = today.strftime('%Y-%m')
            last_month_date = today - timedelta(days=30)
            last_month_str = last_month_date.strftime('%Y-%m')
            
            cursor.execute("INSERT OR IGNORE INTO budgets (user_id, month_year, limit_amount) VALUES (?, ?, ?)", (user_id, current_month_str, 25000.0))
            cursor.execute("INSERT OR IGNORE INTO budgets (user_id, month_year, limit_amount) VALUES (?, ?, ?)", (user_id, last_month_str, 20000.0))
            
            # Generate transactions
            transactions = []
            
            # Add salaries for 3 months
            for i in range(3):
                salary_date = (today.replace(day=1) - timedelta(days=i*30)).replace(day=1)
                transactions.append(('Income', 'Salary', 50000.0, salary_date.strftime('%Y-%m-%d'), "Monthly Salary"))
                if random.choice([True, False]):
                    transactions.append(('Income', 'Others', random.randint(1000, 5000), salary_date.strftime('%Y-%m-%d'), "Freelance work"))

            # Add random expenses over past 60 days
            for i in range(60):
                current_date = today - timedelta(days=i)
                
                # 70% chance of having 1 or more expenses on a day
                if random.random() < 0.7:
                    num_exp = random.randint(1, 3)
                    for _ in range(num_exp):
                        cat = random.choice(categories_expense)
                        
                        if cat == 'Food':
                            amt = random.randint(150, 800)
                            desc = random.choice(["Groceries", "Lunch outside", "Dinner with friends", "Coffee and snacks"])
                        elif cat == 'Travel':
                            amt = random.randint(200, 1500)
                            desc = random.choice(["Fuel refill", "Uber ride", "Metro ticket", "Train fare"])
                        elif cat == 'Shopping':
                            amt = random.randint(500, 5000)
                            desc = random.choice(["Bought t-shirt", "Electronics accessory", "Home decor", "Amazon purchase"])
                        elif cat == 'Bills':
                            if current_date.day < 5: # major bills early in the month
                                amt = random.randint(2000, 8000)
                                desc = random.choice(["Rent", "Electricity bill", "Internet subscription"])
                            else:
                                amt = random.randint(100, 1000)
                                desc = random.choice(["Mobile recharge", "Netflix renewal"])
                        elif cat == 'Entertainment':
                            amt = random.randint(300, 2000)
                            desc = random.choice(["Movie tickets", "Gaming sub", "Concert", "Bowling night"])
                        elif cat == 'Health':
                            amt = random.randint(500, 3000)
                            desc = random.choice(["Pharmacy bill", "Doctor checkup", "Gym membership"])
                        else:
                            amt = random.randint(50, 500)
                            desc = "Miscellaneous"

                        transactions.append(('Expense', cat, float(amt), current_date.strftime('%Y-%m-%d'), desc))

            # Bulk insert
            cursor.executemany('''
                INSERT INTO transactions (user_id, type, category, amount, transaction_date, description)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', [(user_id, t[0], t[1], t[2], t[3], t[4]) for t in transactions])
            
            conn.commit()
