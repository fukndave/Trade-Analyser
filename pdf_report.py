from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.linecharts import HorizontalLineChart
from reportlab.graphics.charts.piecharts import Pie
from io import BytesIO
from datetime import datetime
import pandas as pd


def format_currency(value):
    """Format value as currency."""
    if value >= 0:
        return f"${value:,.2f}"
    else:
        return f"-${abs(value):,.2f}"


def generate_trade_report(df, metrics, advanced_metrics, date_range=None):
    """
    Generate a comprehensive PDF trade report.
    Returns BytesIO object containing the PDF.
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=50, leftMargin=50, topMargin=50, bottomMargin=50)
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=30,
        alignment=1
    )
    heading_style = ParagraphStyle(
        'Heading',
        parent=styles['Heading2'],
        fontSize=16,
        spaceBefore=20,
        spaceAfter=10
    )
    subheading_style = ParagraphStyle(
        'SubHeading',
        parent=styles['Heading3'],
        fontSize=12,
        spaceBefore=10,
        spaceAfter=5
    )
    normal_style = styles['Normal']
    
    story = []
    
    story.append(Paragraph("Trading Performance Report", title_style))
    
    report_date = datetime.now().strftime("%B %d, %Y")
    story.append(Paragraph(f"Generated: {report_date}", normal_style))
    
    if date_range:
        story.append(Paragraph(f"Period: {date_range[0]} to {date_range[1]}", normal_style))
    
    story.append(Spacer(1, 20))
    
    story.append(Paragraph("Performance Summary", heading_style))
    
    summary_data = [
        ['Metric', 'Value'],
        ['Total P&L', format_currency(metrics.get('total_pnl', 0))],
        ['Total Trades', str(metrics.get('num_trades', 0))],
        ['Winning Trades', str(metrics.get('num_winners', 0))],
        ['Losing Trades', str(metrics.get('num_losers', 0))],
        ['Win Rate', f"{metrics.get('win_rate', 0):.1f}%"],
        ['Profit Factor', f"{metrics.get('profit_factor', 0):.2f}"],
        ['Average Win', format_currency(metrics.get('avg_win', 0))],
        ['Average Loss', format_currency(metrics.get('avg_loss', 0))],
        ['Largest Win', format_currency(metrics.get('largest_win', 0))],
        ['Largest Loss', format_currency(metrics.get('largest_loss', 0))],
    ]
    
    summary_table = Table(summary_data, colWidths=[200, 150])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2C3E50')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#ECF0F1')),
        ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('ALIGN', (1, 1), (-1, -1), 'RIGHT'),
        ('GRID', (0, 0), (-1, -1), 1, colors.white),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 20))
    
    if advanced_metrics:
        story.append(Paragraph("Advanced Metrics", heading_style))
        
        advanced_data = [
            ['Metric', 'Value'],
            ['Sharpe Ratio', f"{advanced_metrics.get('sharpe_ratio', 0):.2f}"],
            ['Sortino Ratio', f"{advanced_metrics.get('sortino_ratio', 0):.2f}"],
            ['Max Drawdown', format_currency(advanced_metrics.get('max_drawdown', 0))],
            ['Risk/Reward Ratio', f"{advanced_metrics.get('avg_risk_reward', 0):.2f}"],
            ['Kelly Criterion', f"{advanced_metrics.get('kelly_criterion', 0):.1f}%"],
            ['Profitable Days', f"{advanced_metrics.get('profitable_days_pct', 0):.1f}%"],
            ['Profitable Weeks', f"{advanced_metrics.get('profitable_weeks_pct', 0):.1f}%"],
            ['Profitable Months', f"{advanced_metrics.get('profitable_months_pct', 0):.1f}%"],
        ]
        
        advanced_table = Table(advanced_data, colWidths=[200, 150])
        advanced_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#27AE60')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#E8F6F3')),
            ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('ALIGN', (1, 1), (-1, -1), 'RIGHT'),
            ('GRID', (0, 0), (-1, -1), 1, colors.white),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        ]))
        story.append(advanced_table)
        story.append(Spacer(1, 20))
    
    if not df.empty:
        story.append(PageBreak())
        story.append(Paragraph("Performance by Symbol", heading_style))
        
        sells = df[df['side'] == 'SELL'].copy() if 'side' in df.columns else df.copy()
        
        if 'pnl' in sells.columns and len(sells) > 0:
            symbol_stats = sells.groupby('symbol').agg({
                'pnl': ['sum', 'count', 'mean']
            }).reset_index()
            symbol_stats.columns = ['Symbol', 'Total P&L', 'Trades', 'Avg P&L']
            symbol_stats = symbol_stats.sort_values('Total P&L', ascending=False).head(15)
            
            symbol_data = [['Symbol', 'Total P&L', 'Trades', 'Avg P&L']]
            for _, row in symbol_stats.iterrows():
                symbol_data.append([
                    row['Symbol'],
                    format_currency(row['Total P&L']),
                    str(int(row['Trades'])),
                    format_currency(row['Avg P&L'])
                ])
            
            symbol_table = Table(symbol_data, colWidths=[80, 120, 80, 120])
            symbol_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498DB')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 11),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#EBF5FB')),
                ('GRID', (0, 0), (-1, -1), 1, colors.white),
                ('TOPPADDING', (0, 1), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
            ]))
            story.append(symbol_table)
    
    if advanced_metrics and advanced_metrics.get('patterns'):
        story.append(Spacer(1, 20))
        story.append(Paragraph("Trading Patterns", heading_style))
        
        pattern_data = [['Pattern', 'Trades', 'Win Rate', 'Avg P&L']]
        for pattern in advanced_metrics['patterns'][:10]:
            pattern_data.append([
                pattern['pattern'],
                str(pattern['trades']),
                f"{pattern['win_rate']:.1f}%",
                format_currency(pattern['avg_pnl'])
            ])
        
        if len(pattern_data) > 1:
            pattern_table = Table(pattern_data, colWidths=[150, 70, 80, 100])
            pattern_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#9B59B6')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 11),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F5EEF8')),
                ('GRID', (0, 0), (-1, -1), 1, colors.white),
                ('TOPPADDING', (0, 1), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
            ]))
            story.append(pattern_table)
    
    if not df.empty:
        story.append(PageBreak())
        story.append(Paragraph("Recent Trades", heading_style))
        
        recent_trades = df.sort_values('date', ascending=False).head(20)
        
        trade_data = [['Date', 'Symbol', 'Side', 'Qty', 'Price', 'P&L']]
        for _, row in recent_trades.iterrows():
            date_str = row['date'].strftime('%Y-%m-%d') if hasattr(row['date'], 'strftime') else str(row['date'])[:10]
            trade_data.append([
                date_str,
                row['symbol'],
                row['side'],
                f"{row['quantity']:.2f}",
                format_currency(row['price']),
                format_currency(row.get('pnl', 0))
            ])
        
        trade_table = Table(trade_data, colWidths=[80, 60, 50, 50, 80, 80])
        trade_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495E')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F8F9F9')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('TOPPADDING', (0, 1), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 5),
        ]))
        story.append(trade_table)
    
    story.append(Spacer(1, 30))
    story.append(Paragraph("Report generated by TradeTracker", 
                          ParagraphStyle('Footer', parent=normal_style, alignment=1, textColor=colors.grey)))
    
    doc.build(story)
    buffer.seek(0)
    return buffer
