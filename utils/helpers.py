import os
import csv
import pandas as pd
from datetime import datetime
from fpdf import FPDF
from utils.config import REPORTS_DIR

def export_to_csv(transactions, filename):
    """Exports a list of sqlite Row items to a CSV file."""
    try:
        if not transactions:
            return False, "No transactions to export."
            
        # Convert Row items to dicts
        data = [dict(row) for row in transactions]
        df = pd.DataFrame(data)
        
        # Format for user presentation
        columns_map = {
            'type': 'Type',
            'category': 'Category',
            'amount': 'Amount',
            'transaction_date': 'Date',
            'description': 'Description',
            'created_at': 'Log Date'
        }
        
        # Filter down to requested keys
        valid_cols = [col for col in columns_map.keys() if col in df.columns]
        df = df[valid_cols].rename(columns=columns_map)
        
        df.to_csv(filename, index=False)
        return True, f"Successfully exported to: {filename}"
    except Exception as e:
        return False, f"CSV Export failed: {str(e)}"

class PDFGenerator(FPDF):
    def header(self):
        # App title
        self.set_font('Helvetica', 'B', 18)
        self.set_text_color(99, 102, 241) # indigo
        self.cell(0, 10, 'SmartSpend AI - Financial Statement', ln=True, align='C')
        self.set_font('Helvetica', 'I', 9)
        self.set_text_color(107, 114, 128) # gray
        self.cell(0, 6, f"Generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}", ln=True, align='C')
        self.ln(10)

    def footer(self):
        # Position at 1.5 cm from bottom
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(156, 163, 175)
        self.cell(0, 10, f'Page {self.page_no()}', align='C')

def generate_pdf_report(username, currency, summary, transactions, filename):
    """
    Generates a highly stylized PDF Financial Report.
    summary: dict from db_manager.get_financial_summary
    transactions: list of Row items
    """
    try:
        pdf = PDFGenerator()
        pdf.add_page()
        
        # Overview Section
        pdf.set_font('Helvetica', 'B', 14)
        pdf.set_text_color(31, 41, 55) # dark slate
        pdf.cell(0, 10, f"Account Statement for: {username}", ln=True)
        pdf.ln(3)
        
        # Summary Card Box
        pdf.set_fill_color(243, 244, 246) # light gray bg
        pdf.rect(10, pdf.get_y(), 190, 25, style='F')
        
        pdf.set_y(pdf.get_y() + 4)
        pdf.set_font('Helvetica', 'B', 10)
        pdf.set_text_color(107, 114, 128)
        
        pdf.cell(63, 5, "TOTAL INCOME", align='C')
        pdf.cell(63, 5, "TOTAL EXPENSE", align='C')
        pdf.cell(63, 5, "NET BALANCE", align='C', ln=True)
        
        pdf.set_font('Helvetica', 'B', 12)
        # Income (Green)
        pdf.set_text_color(16, 185, 129)
        pdf.cell(63, 8, f"{currency}{summary['total_income']:,.2f}", align='C')
        # Expense (Red)
        pdf.set_text_color(239, 68, 68)
        pdf.cell(63, 8, f"{currency}{summary['total_expense']:,.2f}", align='C')
        # Balance (Primary Indigo or Custom)
        if summary['balance'] >= 0:
            pdf.set_text_color(16, 185, 129)
        else:
            pdf.set_text_color(239, 68, 68)
        pdf.cell(63, 8, f"{currency}{summary['balance']:,.2f}", align='C', ln=True)
        
        pdf.ln(12)
        
        # Table Header
        pdf.set_font('Helvetica', 'B', 11)
        pdf.set_text_color(255, 255, 255)
        pdf.set_fill_color(99, 102, 241) # Indigo theme
        
        # Column definitions
        col_widths = [30, 35, 70, 25, 30] # Total 190
        headers = ["Date", "Category", "Description", "Type", f"Amount ({currency})"]
        
        for i, header in enumerate(headers):
            pdf.cell(col_widths[i], 10, header, border=0, align='L' if i < 3 else 'R', fill=True)
        pdf.ln()
        
        # Table Rows
        pdf.set_font('Helvetica', '', 10)
        pdf.set_text_color(55, 65, 81)
        
        fill = False
        for idx, t in enumerate(transactions):
            t_dict = dict(t)
            # Zebra striping
            pdf.set_fill_color(249, 250, 251) if fill else pdf.set_fill_color(255, 255, 255)
            
            # Date
            pdf.cell(col_widths[0], 8, str(t_dict['transaction_date']), border='B', fill=True)
            # Category
            pdf.cell(col_widths[1], 8, str(t_dict['category']), border='B', fill=True)
            # Description (Truncate if too long)
            desc = str(t_dict['description'] or '-')
            if len(desc) > 35:
                desc = desc[:32] + "..."
            pdf.cell(col_widths[2], 8, desc, border='B', fill=True)
            
            # Type
            t_type = str(t_dict['type'])
            if t_type == 'Income':
                pdf.set_text_color(16, 185, 129)
            else:
                pdf.set_text_color(239, 68, 68)
            pdf.cell(col_widths[3], 8, t_type, border='B', align='R', fill=True)
            
            # Amount
            pdf.set_text_color(55, 65, 81)
            pdf.cell(col_widths[4], 8, f"{t_dict['amount']:,.2f}", border='B', align='R', fill=True, ln=True)
            
            fill = not fill # toggle zebra stripe
            
        # Ensure directories exist for the filename
        os.makedirs(os.path.dirname(os.path.abspath(filename)), exist_ok=True)
        pdf.output(filename)
        return True, f"Successfully saved PDF: {filename}"
    except Exception as e:
        import traceback
        traceback.print_exc()
        return False, f"PDF Export failed: {str(e)}"
