import pdfplumber
import pandas as pd
import re
from datetime import datetime
from io import BytesIO


def normalize_numeric_value(text):
    """
    Normalize a string that may contain currency symbols, commas, 
    parentheses (for negatives), and other formatting.
    Returns float value or None if not parseable.
    """
    if not text or not isinstance(text, str):
        return None
    
    text = text.strip()
    
    if not text:
        return None
    
    is_negative = False
    if text.startswith('(') and text.endswith(')'):
        is_negative = True
        text = text[1:-1]
    elif text.startswith('-'):
        is_negative = True
        text = text[1:]
    elif text.endswith('-'):
        is_negative = True
        text = text[:-1]
    
    text = re.sub(r'[£$€¥₹]', '', text)
    text = text.replace(',', '')
    text = text.strip()
    
    try:
        value = float(text)
        return -value if is_negative else value
    except ValueError:
        return None


def parse_webull_pdf(pdf_file):
    """
    Parse Webull UK trade statement PDF and extract trade data.
    Returns a pandas DataFrame with trade information.
    """
    trades = []
    
    try:
        with pdfplumber.open(pdf_file) as pdf:
            all_text = ""
            all_tables = []
            
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    all_text += text + "\n"
                
                tables = page.extract_tables()
                for table in tables:
                    all_tables.extend(table)
            
            trades = extract_trades_from_content(all_text, all_tables)
    
    except Exception as e:
        raise Exception(f"Error parsing PDF: {str(e)}")
    
    if trades:
        df = pd.DataFrame(trades)
        df = clean_trade_data(df)
        return df
    else:
        return pd.DataFrame()


def extract_trades_from_content(text, tables):
    """
    Extract trade information from PDF text and tables.
    Handles various Webull UK statement formats.
    """
    trades = []
    
    for row in tables:
        if row and len(row) >= 3:
            row_clean = [str(cell).strip() if cell else "" for cell in row]
            
            if is_header_row(row_clean):
                continue
            
            trade = parse_table_row(row_clean)
            if trade:
                trades.append(trade)
    
    if not trades:
        trades = extract_trades_from_text(text)
    
    return trades


def is_header_row(row):
    """Check if row is a header row."""
    header_keywords = ['symbol', 'ticker', 'date', 'time', 'side', 'action', 
                       'quantity', 'qty', 'price', 'amount', 'total', 'order',
                       'shares', 'executed', 'status', 'type', 'fill']
    row_text = ' '.join(row).lower()
    return any(keyword in row_text for keyword in header_keywords)


def parse_table_row(row):
    """Parse a table row into trade data."""
    trade = {}
    numeric_values = []
    
    for i, cell in enumerate(row):
        cell = str(cell).strip()
        
        if re.match(r'^[A-Z]{1,5}$', cell) and 'symbol' not in trade:
            trade['symbol'] = cell
        
        elif re.search(r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}', cell):
            date_match = re.search(r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})', cell)
            if date_match and 'date' not in trade:
                trade['date'] = parse_date(date_match.group(1))
        
        elif cell.upper() in ['BUY', 'SELL', 'B', 'S', 'BOUGHT', 'SOLD', 'LONG', 'SHORT']:
            if cell.upper() in ['BUY', 'B', 'BOUGHT', 'LONG']:
                trade['side'] = 'BUY'
            else:
                trade['side'] = 'SELL'
        
        else:
            value = normalize_numeric_value(cell)
            if value is not None:
                numeric_values.append(value)
    
    if numeric_values:
        for val in numeric_values:
            if 'quantity' not in trade and val > 0:
                trade['quantity'] = val
            elif 'price' not in trade and val > 0:
                trade['price'] = val
            elif 'amount' not in trade:
                trade['amount'] = abs(val)
    
    if 'symbol' in trade and 'date' in trade:
        trade.setdefault('side', 'UNKNOWN')
        trade.setdefault('quantity', 0)
        trade.setdefault('price', 0.0)
        trade.setdefault('amount', 0.0)
        return trade
    
    return None


def extract_trades_from_text(text):
    """Extract trades from unstructured text."""
    trades = []
    lines = text.split('\n')
    
    symbol_pattern = r'\b([A-Z]{1,5})\b'
    date_pattern = r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})'
    price_pattern = r'[£$€]?\s*([\d,]+\.?\d*)'
    
    for line in lines:
        symbols = re.findall(symbol_pattern, line)
        dates = re.findall(date_pattern, line)
        prices = re.findall(price_pattern, line)
        
        if 'BUY' in line.upper() or 'SELL' in line.upper() or 'BOUGHT' in line.upper() or 'SOLD' in line.upper():
            if symbols and dates:
                trade = {
                    'symbol': symbols[0],
                    'date': parse_date(dates[0]),
                    'side': 'BUY' if ('BUY' in line.upper() or 'BOUGHT' in line.upper()) else 'SELL',
                    'quantity': 0,
                    'price': 0.0,
                    'amount': 0.0
                }
                
                if prices:
                    numeric_prices = []
                    for p in prices:
                        val = normalize_numeric_value(p)
                        if val is not None and val > 0:
                            numeric_prices.append(val)
                    
                    if numeric_prices:
                        trade['quantity'] = numeric_prices[0] if len(numeric_prices) > 0 else 0
                        trade['price'] = numeric_prices[1] if len(numeric_prices) > 1 else 0
                        trade['amount'] = numeric_prices[-1] if len(numeric_prices) > 2 else 0
                
                trades.append(trade)
    
    return trades


def parse_date(date_str):
    """Parse date string to datetime object."""
    date_formats = [
        '%m/%d/%Y', '%d/%m/%Y', '%Y-%m-%d',
        '%m-%d-%Y', '%d-%m-%Y', '%m/%d/%y', '%d/%m/%y',
        '%Y/%m/%d', '%d.%m.%Y', '%d.%m.%y'
    ]
    
    for fmt in date_formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    
    return datetime.now()


def clean_trade_data(df):
    """Clean and validate trade data."""
    if df.empty:
        return df
    
    required_columns = ['symbol', 'date', 'side', 'quantity', 'price', 'amount']
    for col in required_columns:
        if col not in df.columns:
            if col == 'date':
                df[col] = datetime.now()
            elif col in ['quantity', 'price', 'amount']:
                df[col] = 0
            else:
                df[col] = ''
    
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    df['quantity'] = pd.to_numeric(df['quantity'], errors='coerce').fillna(0.0)
    df['price'] = pd.to_numeric(df['price'], errors='coerce').fillna(0.0)
    df['amount'] = pd.to_numeric(df['amount'], errors='coerce').fillna(0.0)
    
    df = df.sort_values('date').reset_index(drop=True)
    
    return df


def calculate_trades_pnl(df):
    """
    Calculate P&L for trades by matching buys and sells using true FIFO.
    Supports both long and short positions with proper lot tracking.
    Returns DataFrame with P&L information.
    """
    if df.empty:
        return df
    
    df = df.copy()
    df['pnl'] = 0.0
    df['trade_id'] = range(len(df))
    
    positions = {}
    
    for idx, row in df.iterrows():
        symbol = row['symbol']
        side = row['side']
        quantity = float(row['quantity'])
        price = float(row['price'])
        
        if quantity <= 0:
            continue
        
        if symbol not in positions:
            positions[symbol] = {'long_lots': [], 'short_lots': []}
        
        pos = positions[symbol]
        total_pnl = 0.0
        
        if side == 'BUY':
            remaining = quantity
            while remaining > 0 and pos['short_lots']:
                lot = pos['short_lots'][0]
                lot_qty = lot['quantity']
                lot_price = lot['price']
                
                matched = min(remaining, lot_qty)
                pnl = (lot_price - price) * matched
                total_pnl += pnl
                
                remaining -= matched
                lot['quantity'] -= matched
                
                if lot['quantity'] <= 0:
                    pos['short_lots'].pop(0)
            
            if remaining > 0:
                pos['long_lots'].append({'quantity': remaining, 'price': price})
        
        elif side == 'SELL':
            remaining = quantity
            while remaining > 0 and pos['long_lots']:
                lot = pos['long_lots'][0]
                lot_qty = lot['quantity']
                lot_price = lot['price']
                
                matched = min(remaining, lot_qty)
                pnl = (price - lot_price) * matched
                total_pnl += pnl
                
                remaining -= matched
                lot['quantity'] -= matched
                
                if lot['quantity'] <= 0:
                    pos['long_lots'].pop(0)
            
            if remaining > 0:
                pos['short_lots'].append({'quantity': remaining, 'price': price})
        
        df.at[idx, 'pnl'] = total_pnl
    
    return df


def parse_manual_csv(csv_content):
    """Parse manually entered CSV content."""
    try:
        df = pd.read_csv(BytesIO(csv_content.encode()))
        df = clean_trade_data(df)
        return df
    except Exception as e:
        raise Exception(f"Error parsing CSV: {str(e)}")


def create_sample_trades():
    """Create sample trade data for demonstration."""
    sample_data = {
        'symbol': ['AAPL', 'AAPL', 'TSLA', 'TSLA', 'MSFT', 'MSFT', 'NVDA', 'NVDA', 'GOOGL', 'GOOGL'],
        'date': pd.to_datetime([
            '2024-01-15', '2024-01-20', '2024-01-18', '2024-01-25',
            '2024-02-01', '2024-02-10', '2024-02-05', '2024-02-15',
            '2024-02-20', '2024-03-01'
        ]),
        'side': ['BUY', 'SELL', 'BUY', 'SELL', 'BUY', 'SELL', 'BUY', 'SELL', 'BUY', 'SELL'],
        'quantity': [100, 100, 50, 50, 75, 75, 30, 30, 20, 20],
        'price': [185.50, 192.30, 220.00, 235.50, 405.00, 415.00, 680.00, 720.00, 142.00, 138.00],
        'amount': [18550, 19230, 11000, 11775, 30375, 31125, 20400, 21600, 2840, 2760]
    }
    
    df = pd.DataFrame(sample_data)
    df = calculate_trades_pnl(df)
    return df
