import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import numpy as np
from utils.config import COLORS

# Set global styles for modern dark mode analytics
plt.style.use('dark_background')
plt.rcParams.update({
    'figure.facecolor': COLORS['card_dark'], # Match Slate-800/900 card color
    'axes.facecolor': COLORS['card_dark'],
    'savefig.facecolor': COLORS['card_dark'],
    'text.color': '#F8FAFC',
    'axes.labelcolor': '#94A3B8',
    'xtick.color': '#94A3B8',
    'ytick.color': '#94A3B8',
    'grid.color': '#334155',
    'font.family': 'sans-serif'
})

def make_autopct(values):
    def my_autopct(pct):
        total = sum(values)
        val = int(round(pct*total/100.0))
        return '{p:.1f}%\n({v:d})'.format(p=pct, v=val)
    return my_autopct

class ChartGenerator:
    @staticmethod
    def set_theme_colors(is_dark):
        """Update matplotlib params based on current app theme."""
        bg_color = COLORS['card_dark'] if is_dark else '#FFFFFF'
        text_color = '#F8FAFC' if is_dark else '#1F2937'
        grid_color = '#334155' if is_dark else '#E5E7EB'
        
        plt.rcParams.update({
            'figure.facecolor': bg_color,
            'axes.facecolor': bg_color,
            'savefig.facecolor': bg_color,
            'text.color': text_color,
            'axes.labelcolor': text_color,
            'xtick.color': text_color,
            'ytick.color': text_color,
            'grid.color': grid_color
        })

    @staticmethod
    def generate_category_pie(transactions, is_dark=True):
        """Returns a Figure containing the expense pie chart by category."""
        ChartGenerator.set_theme_colors(is_dark)
        fig = Figure(figsize=(5, 4), dpi=100)
        ax = fig.add_subplot(111)
        
        if not transactions:
            ax.text(0.5, 0.5, 'No data to show', horizontalalignment='center', verticalalignment='center')
            return fig
            
        df = pd.DataFrame([dict(r) for r in transactions])
        expenses = df[df['type'] == 'Expense']
        
        if expenses.empty:
            ax.text(0.5, 0.5, 'No expenses recorded yet', horizontalalignment='center', verticalalignment='center')
            return fig
            
        cat_summary = expenses.groupby('category')['amount'].sum()
        
        # Choose color slice cycle from CONFIG palette
        color_palette = COLORS['chart'][:len(cat_summary)]
        if len(color_palette) < len(cat_summary):
            # Extend cycle if more categories
            color_palette = plt.cm.Spectral(np.linspace(0, 1, len(cat_summary)))

        wedges, texts, autotexts = ax.pie(
            cat_summary, 
            labels=cat_summary.index, 
            autopct='%1.1f%%',
            startangle=140, 
            colors=color_palette,
            wedgeprops=dict(width=0.4, edgecolor=COLORS['card_dark'] if is_dark else '#FFF', linewidth=2), # Donut chart style
            textprops={'fontsize': 9}
        )
        
        # Clean up auto text styling
        for text in autotexts:
            text.set_color('white')
            text.set_weight('bold')
            
        ax.set_title("Category-wise Expenses", fontsize=12, fontweight='bold', pad=10)
        fig.tight_layout()
        return fig

    @staticmethod
    def generate_monthly_comparison(transactions, is_dark=True):
        """Generates a bar chart of last 6 months Income vs Expense."""
        ChartGenerator.set_theme_colors(is_dark)
        fig = Figure(figsize=(6, 4), dpi=100)
        ax = fig.add_subplot(111)
        
        if not transactions:
            ax.text(0.5, 0.5, 'No history available', horizontalalignment='center', verticalalignment='center')
            return fig
            
        df = pd.DataFrame([dict(r) for r in transactions])
        df['transaction_date'] = pd.to_datetime(df['transaction_date'])
        df['Month'] = df['transaction_date'].dt.strftime('%Y-%m')
        
        # Aggregate by Month and Type
        grouped = df.groupby(['Month', 'type'])['amount'].sum().unstack(fill_value=0)
        
        # Get last 6 months chronologically
        grouped = grouped.sort_index().tail(6)
        
        if grouped.empty:
            ax.text(0.5, 0.5, 'Log transactions to view insights', horizontalalignment='center', verticalalignment='center')
            return fig

        # Standardize columns
        if 'Income' not in grouped.columns:
            grouped['Income'] = 0.0
        if 'Expense' not in grouped.columns:
            grouped['Expense'] = 0.0

        months = grouped.index
        x = np.arange(len(months))
        width = 0.35  # width of the bars

        # Plot side-by-side bars
        rects1 = ax.bar(x - width/2, grouped['Income'], width, label='Income', color=COLORS['secondary'])
        rects2 = ax.bar(x + width/2, grouped['Expense'], width, label='Expense', color=COLORS['danger'])

        ax.set_title('Income vs Expenses (Monthly)', fontsize=12, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(months, rotation=25)
        ax.legend(frameon=False)
        
        # Visual sugar
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.yaxis.grid(True, linestyle='--', alpha=0.3)
        
        fig.tight_layout()
        return fig

    @staticmethod
    def generate_spending_trend(transactions, is_dark=True):
        """Generates a daily cumulative line chart for current month."""
        ChartGenerator.set_theme_colors(is_dark)
        fig = Figure(figsize=(6, 3.5), dpi=100)
        ax = fig.add_subplot(111)
        
        if not transactions:
            ax.text(0.5, 0.5, 'Insufficient daily history', horizontalalignment='center', verticalalignment='center')
            return fig
            
        df = pd.DataFrame([dict(r) for r in transactions])
        df['transaction_date'] = pd.to_datetime(df['transaction_date'])
        
        # Filter for current month
        curr_month = pd.Timestamp.now().strftime('%Y-%m')
        expenses = df[(df['type'] == 'Expense') & (df['transaction_date'].dt.strftime('%Y-%m') == curr_month)]
        
        if expenses.empty:
            ax.text(0.5, 0.5, 'No current month expenses yet', horizontalalignment='center', verticalalignment='center')
            return fig
            
        # Group by Date and calculate cumulative sum
        daily = expenses.groupby('transaction_date')['amount'].sum().sort_index()
        cumulative = daily.cumsum()
        
        ax.plot(cumulative.index, cumulative.values, color=COLORS['primary'], marker='o', linewidth=2)
        ax.fill_between(cumulative.index, cumulative.values, color=COLORS['primary'], alpha=0.1)
        
        ax.set_title('Cumulative Spending This Month', fontsize=12, fontweight='bold')
        ax.set_xlabel('Day of Month', fontsize=9)
        ax.set_ylabel('Cumulative Spent', fontsize=9)
        
        # Clean dates labels
        import matplotlib.dates as mdates
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%d-%b'))
        fig.autofmt_xdate()
        
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.yaxis.grid(True, linestyle='--', alpha=0.3)
        
        fig.tight_layout()
        return fig
