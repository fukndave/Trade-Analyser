import pandas as pd
import numpy as np


def calculate_metrics(df):
    """Calculate trading performance metrics."""
    if df.empty or 'pnl' not in df.columns:
        return get_empty_metrics()
    
    sells = df[df['side'] == 'SELL'].copy()
    
    if sells.empty:
        return get_empty_metrics()
    
    total_pnl = sells['pnl'].sum()
    winning_trades = sells[sells['pnl'] > 0]
    losing_trades = sells[sells['pnl'] < 0]
    
    num_trades = len(sells)
    num_winners = len(winning_trades)
    num_losers = len(losing_trades)
    
    win_rate = (num_winners / num_trades * 100) if num_trades > 0 else 0
    
    avg_win = winning_trades['pnl'].mean() if not winning_trades.empty else 0
    avg_loss = abs(losing_trades['pnl'].mean()) if not losing_trades.empty else 0
    
    gross_profit = winning_trades['pnl'].sum() if not winning_trades.empty else 0
    gross_loss = abs(losing_trades['pnl'].sum()) if not losing_trades.empty else 0
    profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else float('inf') if gross_profit > 0 else 0
    
    largest_win = winning_trades['pnl'].max() if not winning_trades.empty else 0
    largest_loss = losing_trades['pnl'].min() if not losing_trades.empty else 0
    
    avg_trade = sells['pnl'].mean() if not sells.empty else 0
    
    risk_reward = (avg_win / avg_loss) if avg_loss > 0 else float('inf') if avg_win > 0 else 0
    
    expectancy = (win_rate / 100 * avg_win) - ((100 - win_rate) / 100 * avg_loss)
    
    return {
        'total_pnl': total_pnl,
        'num_trades': num_trades,
        'num_winners': num_winners,
        'num_losers': num_losers,
        'win_rate': win_rate,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': profit_factor,
        'largest_win': largest_win,
        'largest_loss': largest_loss,
        'avg_trade': avg_trade,
        'risk_reward': risk_reward,
        'expectancy': expectancy,
        'gross_profit': gross_profit,
        'gross_loss': gross_loss
    }


def get_empty_metrics():
    """Return empty metrics dictionary."""
    return {
        'total_pnl': 0,
        'num_trades': 0,
        'num_winners': 0,
        'num_losers': 0,
        'win_rate': 0,
        'avg_win': 0,
        'avg_loss': 0,
        'profit_factor': 0,
        'largest_win': 0,
        'largest_loss': 0,
        'avg_trade': 0,
        'risk_reward': 0,
        'expectancy': 0,
        'gross_profit': 0,
        'gross_loss': 0
    }


def calculate_equity_curve(df):
    """Calculate cumulative equity curve."""
    if df.empty or 'pnl' not in df.columns:
        return pd.DataFrame()
    
    df_sorted = df.sort_values('date').copy()
    df_sorted['cumulative_pnl'] = df_sorted['pnl'].cumsum()
    
    return df_sorted[['date', 'cumulative_pnl', 'pnl', 'symbol']]


def calculate_drawdown(df):
    """Calculate maximum drawdown."""
    if df.empty or 'pnl' not in df.columns:
        return 0, pd.DataFrame()
    
    equity = df.sort_values('date')['pnl'].cumsum()
    running_max = equity.cummax()
    drawdown = equity - running_max
    max_drawdown = drawdown.min()
    
    dd_df = pd.DataFrame({
        'date': df.sort_values('date')['date'].values,
        'equity': equity.values,
        'drawdown': drawdown.values
    })
    
    return max_drawdown, dd_df


def get_monthly_performance(df):
    """Calculate monthly P&L summary."""
    if df.empty or 'pnl' not in df.columns:
        return pd.DataFrame()
    
    df = df.copy()
    df['month'] = df['date'].dt.to_period('M')
    
    monthly = df.groupby('month').agg({
        'pnl': ['sum', 'count', lambda x: (x > 0).sum()]
    }).reset_index()
    
    monthly.columns = ['month', 'pnl', 'num_trades', 'num_winners']
    monthly['month'] = monthly['month'].astype(str)
    monthly['win_rate'] = (monthly['num_winners'] / monthly['num_trades'] * 100).round(1)
    
    return monthly


def get_symbol_performance(df):
    """Calculate performance by symbol."""
    if df.empty or 'pnl' not in df.columns:
        return pd.DataFrame()
    
    sells = df[df['side'] == 'SELL'].copy()
    
    if sells.empty:
        return pd.DataFrame()
    
    symbol_stats = sells.groupby('symbol').agg({
        'pnl': ['sum', 'count', 'mean', lambda x: (x > 0).sum()]
    }).reset_index()
    
    symbol_stats.columns = ['symbol', 'total_pnl', 'num_trades', 'avg_pnl', 'num_winners']
    symbol_stats['win_rate'] = (symbol_stats['num_winners'] / symbol_stats['num_trades'] * 100).round(1)
    symbol_stats = symbol_stats.sort_values('total_pnl', ascending=False)
    
    return symbol_stats


def get_daily_performance(df):
    """Calculate daily P&L."""
    if df.empty or 'pnl' not in df.columns:
        return pd.DataFrame()
    
    df = df.copy()
    df['day'] = df['date'].dt.date
    
    daily = df.groupby('day').agg({
        'pnl': 'sum'
    }).reset_index()
    
    daily.columns = ['date', 'pnl']
    return daily


def get_weekday_performance(df):
    """Calculate performance by day of week."""
    if df.empty or 'pnl' not in df.columns:
        return pd.DataFrame()
    
    df = df.copy()
    df['weekday'] = df['date'].dt.day_name()
    
    weekday_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    
    weekday_stats = df.groupby('weekday').agg({
        'pnl': ['sum', 'count', 'mean']
    }).reset_index()
    
    weekday_stats.columns = ['weekday', 'total_pnl', 'num_trades', 'avg_pnl']
    weekday_stats['weekday'] = pd.Categorical(weekday_stats['weekday'], 
                                               categories=weekday_order, 
                                               ordered=True)
    weekday_stats = weekday_stats.sort_values('weekday')
    
    return weekday_stats


def calculate_streak(df):
    """Calculate current winning/losing streak."""
    if df.empty or 'pnl' not in df.columns:
        return 0, 0
    
    sells = df[df['side'] == 'SELL'].sort_values('date')
    
    if sells.empty:
        return 0, 0
    
    current_streak = 0
    max_win_streak = 0
    max_loss_streak = 0
    temp_streak = 0
    
    for pnl in sells['pnl']:
        if pnl > 0:
            if temp_streak > 0:
                temp_streak += 1
            else:
                temp_streak = 1
            max_win_streak = max(max_win_streak, temp_streak)
        elif pnl < 0:
            if temp_streak < 0:
                temp_streak -= 1
            else:
                temp_streak = -1
            max_loss_streak = min(max_loss_streak, temp_streak)
        else:
            temp_streak = 0
    
    current_streak = temp_streak
    
    return max_win_streak, abs(max_loss_streak)
