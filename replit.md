# TradeTracker - Stock Trading Journal

## Overview
A TraderVue-like stock trading journal application built with Streamlit, designed specifically for Webull UK users who can only export PDF statements (not CSV).

## Features
- **PDF Import**: Upload Webull UK PDF trade statements for automatic parsing
- **Manual Trade Entry**: Add trades manually with symbol, date, side, quantity, price, notes, and setup type
- **Performance Analytics**: Total P&L, win rate, profit factor, average win/loss
- **Advanced Metrics**: Sharpe ratio, Sortino ratio, Kelly criterion, max drawdown
- **Interactive Charts**: Equity curve, monthly P&L, symbol performance, P&L distribution
- **Trade History**: Filterable trade log with CSV export
- **Trade Journal**: Notes and tags for each trade
- **Pattern Recognition**: Detects trading patterns (morning/afternoon, after win/loss)
- **PDF Reports**: Generate comprehensive PDF reports with all metrics
- **Persistent Storage**: PostgreSQL database saves trades across sessions

## Project Structure
```
├── app.py               # Main Streamlit application
├── pdf_parser.py        # PDF parsing and FIFO P&L calculation
├── analytics.py         # Basic performance calculations
├── advanced_analytics.py # Sharpe, Sortino, patterns, consistency metrics
├── charts.py            # Plotly chart generation
├── database.py          # PostgreSQL models and CRUD operations
├── pdf_report.py        # ReportLab PDF generation
├── .streamlit/
│   └── config.toml      # Streamlit configuration
└── pyproject.toml       # Python dependencies
```

## Key Files
- `app.py`: Main entry point with 6 tabs (Charts, History, Statistics, Symbols, Patterns, Journal)
- `pdf_parser.py`: Parses Webull UK PDFs, handles currency symbols, FIFO lot matching for P&L
- `analytics.py`: Basic metrics (win rate, profit factor, equity curve)
- `advanced_analytics.py`: Sharpe/Sortino ratios, Kelly criterion, pattern detection
- `database.py`: SQLAlchemy models for Trade and Tag tables
- `pdf_report.py`: Generates PDF reports with tables and statistics

## Database Schema
- **trades**: id, symbol, date, side, quantity, price, amount, pnl, notes, setup, created_at
- **tags**: id, name, color
- **trade_tags**: junction table for many-to-many relationship

## Running the Application
```bash
streamlit run app.py --server.port 5000
```

## Dependencies
- streamlit, pdfplumber, pandas, plotly, numpy
- sqlalchemy, psycopg2-binary (PostgreSQL)
- reportlab (PDF generation)
