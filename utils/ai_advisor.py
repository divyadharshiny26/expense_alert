import pandas as pd
from datetime import datetime, timedelta
import numpy as np
from utils.config import session

class AIAdvisor:
    def __init__(self, db_manager):
        self.db = db_manager

    def get_insights(self, user_id):
        """
        Generates rule-based intelligent financial insights and forecasts
        based on the user's transaction history.
        """
        # Get all user transactions
        raw_transactions = self.db.get_transactions(user_id)
        
        if not raw_transactions or len(raw_transactions) < 5:
            return [
                "📊 Not enough data yet. Keep logging your daily transactions to unlock personalized AI financial insights!",
                "💡 Pro-tip: Start by setting up your first monthly budget goal."
            ]

        # Convert to pandas DataFrame
        df = pd.DataFrame([dict(t) for t in raw_transactions])
        df['transaction_date'] = pd.to_datetime(df['transaction_date'])
        df['month'] = df['transaction_date'].dt.strftime('%Y-%m')

        insights = []
        
        # Get overall and current statistics
        today = datetime.today()
        curr_month_str = today.strftime('%Y-%m')
        last_month_date = today.replace(day=1) - timedelta(days=1)
        last_month_str = last_month_date.strftime('%Y-%m')

        # Expenses DataFrames
        expenses_df = df[df['type'] == 'Expense']
        
        if expenses_df.empty:
            return ["✨ You haven't recorded any expenses yet! Great job saving."]

        # 1. Current vs Last Month Spend Analysis
        curr_month_exp = expenses_df[expenses_df['month'] == curr_month_str]
        last_month_exp = expenses_df[expenses_df['month'] == last_month_str]
        
        curr_total = curr_month_exp['amount'].sum() if not curr_month_exp.empty else 0.0
        last_total = last_month_exp['amount'].sum() if not last_month_exp.empty else 0.0

        if last_total > 0:
            pct_diff = ((curr_total - last_total) / last_total) * 100
            if pct_diff > 15:
                insights.append(
                    f"⚠️ Spending Alert: You've spent {pct_diff:.1f}% MORE this month "
                    f"compared to last month. Consider auditing your recent non-essential purchases."
                )
            elif pct_diff < -15:
                insights.append(
                    f"🎉 Great Job! Your spending this month is {abs(pct_diff):.1f}% LESS "
                    f"than last month. You're on an excellent savings trajectory!"
                )
            else:
                insights.append(
                    f"📈 Stability: Your spending is quite stable, tracking within "
                    f"{abs(pct_diff):.1f}% of last month's level."
                )

        # 2. Category Deep Dive
        if not curr_month_exp.empty and not last_month_exp.empty:
            curr_cat = curr_month_exp.groupby('category')['amount'].sum()
            last_cat = last_month_exp.groupby('category')['amount'].sum()
            
            comparison = pd.DataFrame({'Current': curr_cat, 'Last': last_cat}).fillna(0)
            comparison['diff_pct'] = ((comparison['Current'] - comparison['Last']) / comparison['Last'].replace(0, np.nan)) * 100
            
            # Find category with highest percentage increase
            spiked = comparison[comparison['diff_pct'] > 25].sort_values(by='diff_pct', ascending=False)
            if not spiked.empty:
                top_spiked = spiked.index[0]
                inc_val = spiked.loc[top_spiked, 'diff_pct']
                insights.append(
                    f"🔍 Insight: Your {top_spiked} expenses spiked by {inc_val:.1f}% this month. "
                    f"Is this a one-time purchase, or can you optimize this category?"
                )
                
        # 3. Top Spending Category of this Month
        if not curr_month_exp.empty:
            curr_cat_shares = curr_month_exp.groupby('category')['amount'].sum()
            top_cat = curr_cat_shares.idxmax()
            top_cat_val = curr_cat_shares.max()
            total_curr = curr_cat_shares.sum()
            share_pct = (top_cat_val / total_curr) * 100 if total_curr > 0 else 0
            
            if share_pct > 40 and top_cat not in ['Bills', 'Rent']:
                insights.append(
                    f"💡 Alert: '{top_cat}' consumes {share_pct:.1f}% of your total monthly budget! "
                    f"Typically, non-fixed categories should stay under 20%."
                )

        # 4. Simple Predicted Spending for Next Month
        monthly_expenses = expenses_df.groupby('month')['amount'].sum().sort_index()
        if len(monthly_expenses) >= 2:
            avg_monthly = monthly_expenses.mean()
            latest = monthly_expenses.iloc[-1]
            
            # Weighted prediction (70% last month, 30% average)
            predicted = (latest * 0.7) + (avg_monthly * 0.3)
            
            insights.append(
                f"🔮 AI Projection: Based on patterns, your predicted spending next month "
                f"is approximately {session.current_user['currency'] if session.current_user else ''}{predicted:,.2f}."
            )

        # 5. Budget Safety Margin
        budget = self.db.get_budget(user_id, curr_month_str)
        if budget and budget > 0:
            remaining = budget - curr_total
            if curr_total > budget:
                over_pct = ((curr_total - budget) / budget) * 100
                insights.append(
                    f"🛑 Budget Blown: You've exceeded this month's limit by {over_pct:.1f}%! "
                    f"Freeze all non-essential spending immediately."
                )
            elif curr_total > (budget * 0.85):
                insights.append(
                    f"⚠️ Caution: You've exhausted {(curr_total/budget)*100:.1f}% of your limit. "
                    f"Only {remaining:,.2f} remaining before you cross the line."
                )
            else:
                insights.append(
                    f"🟢 Safe Zone: You've utilized {(curr_total/budget)*100:.1f}% of your budget. "
                    f"You have a healthy margin of {remaining:,.2f} left."
                )

        # Fallback general advice if we don't have enough cross-month data yet
        if len(insights) < 3:
            insights.append("📚 Protip: Aim to follow the 50/30/20 rule (50% Needs, 30% Wants, 20% Savings).")
            
        return insights
