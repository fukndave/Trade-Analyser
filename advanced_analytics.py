import pandas as pd
import numpy as np
from datetime import datetime, timedelta


def calculate_sharpe_ratio(df, risk_free_rate=0.02):
    """
    Calculate the Sharpe ratio for the trading returns.
    Uses daily returns annualized.
    """
    if df.empty or 'pnl' not in df.columns:
        return 0.0
    
    df = df.copy()
    df['date'] = pd.to_datetime(df['date'])
    
    daily_pnl = df.groupby(df['date'].dt.date)['pnl'].sum()
    
    if len(daily_pnl) < 2:
        return 0.0
    
    avg_daily_return = daily_pnl.mean()
    std_daily_return = daily_pnl.std()
    
    if std_daily_return == 0:
        return 0.0
    
    daily_risk_free = risk_free_rate / 252
    sharpe = (avg_daily_return - daily_risk_free) / std_daily_return
    annualized_sharpe = sharpe * np.sqrt(252)
    
    return round(annualized_sharpe, 2)


def calculate_sortino_ratio(df, risk_free_rate=0.02):
    """
    Calculate the Sortino ratio (only considers downside volatility).
    """
    if df.empty or 'pnl' not in df.columns:
        return 0.0
    
    df = df.copy()
    df['date'] = pd.to_datetime(df['date'])
    
    daily_pnl = df.groupby(df['date'].dt.date)['pnl'].sum()
    
    if len(daily_pnl) < 2:
        return 0.0
    
    avg_daily_return = daily_pnl.mean()
    downside_returns = daily_pnl[daily_pnl < 0]
    
    if len(downside_returns) == 0:
        return float('inf') if avg_daily_return > 0 else 0.0
    
    downside_std = downside_returns.std()
    
    if downside_std == 0:
        return 0.0
    
    daily_risk_free = risk_free_rate / 252
    sortino = (avg_daily_return - daily_risk_free) / downside_std
    annualized_sortino = sortino * np.sqrt(252)
    
    return round(annualized_sortino, 2)


def calculate_max_drawdown_detailed(df):
    """
    Calculate maximum drawdown with detailed information.
    Returns max drawdown value, peak date, trough date, and recovery date.
    """
    if df.empty or 'pnl' not in df.columns:
        return {
            'max_drawdown': 0.0,
            'max_drawdown_pct': 0.0,
            'peak_date': None,
            'trough_date': None,
            'recovery_date': None,
            'recovery_days': None
        }
    
    df = df.copy()
    df = df.sort_values('date')
    df['cumulative_pnl'] = df['pnl'].cumsum()
    df['running_max'] = df['cumulative_pnl'].cummax()
    df['drawdown'] = df['cumulative_pnl'] - df['running_max']
    
    if df['drawdown'].min() >= 0:
        return {
            'max_drawdown': 0.0,
            'max_drawdown_pct': 0.0,
            'peak_date': None,
            'trough_date': None,
            'recovery_date': None,
            'recovery_days': None
        }
    
    max_dd = df['drawdown'].min()
    trough_idx = df['drawdown'].idxmin()
    trough_date = df.loc[trough_idx, 'date']
    
    peak_df = df[df['date'] <= trough_date]
    peak_idx = peak_df['cumulative_pnl'].idxmax()
    peak_date = df.loc[peak_idx, 'date']
    peak_value = df.loc[peak_idx, 'cumulative_pnl']
    
    recovery_df = df[(df['date'] > trough_date) & (df['cumulative_pnl'] >= peak_value)]
    recovery_date = recovery_df['date'].min() if not recovery_df.empty else None
    
    recovery_days = None
    if recovery_date is not None and pd.notna(recovery_date):
        recovery_days = (recovery_date - trough_date).days
    
    max_dd_pct = (max_dd / peak_value * 100) if peak_value > 0 else 0
    
    return {
        'max_drawdown': round(max_dd, 2),
        'max_drawdown_pct': round(max_dd_pct, 2),
        'peak_date': peak_date,
        'trough_date': trough_date,
        'recovery_date': recovery_date,
        'recovery_days': recovery_days
    }


def calculate_risk_reward_stats(df):
    """
    Calculate detailed risk/reward statistics.
    """
    if df.empty or 'pnl' not in df.columns:
        return {
            'avg_risk_reward': 0.0,
            'median_win': 0.0,
            'median_loss': 0.0,
            'kelly_criterion': 0.0
        }
    
    sells = df[df['side'] == 'SELL']
    winners = sells[sells['pnl'] > 0]['pnl']
    losers = sells[sells['pnl'] < 0]['pnl']
    
    avg_win = winners.mean() if len(winners) > 0 else 0
    avg_loss = abs(losers.mean()) if len(losers) > 0 else 0
    median_win = winners.median() if len(winners) > 0 else 0
    median_loss = abs(losers.median()) if len(losers) > 0 else 0
    
    risk_reward = avg_win / avg_loss if avg_loss > 0 else float('inf') if avg_win > 0 else 0
    
    total_trades = len(sells)
    win_rate = len(winners) / total_trades if total_trades > 0 else 0
    
    if avg_loss > 0 and win_rate < 1:
        w = win_rate
        r = avg_win / avg_loss
        kelly = w - ((1 - w) / r) if r > 0 else 0
        kelly = max(0, min(kelly, 1))
    else:
        kelly = 0
    
    return {
        'avg_risk_reward': round(risk_reward, 2) if risk_reward != float('inf') else 999.99,
        'median_win': round(median_win, 2),
        'median_loss': round(median_loss, 2),
        'kelly_criterion': round(kelly * 100, 2)
    }


def calculate_consistency_metrics(df):
    """
    Calculate trading consistency metrics.
    """
    if df.empty or 'pnl' not in df.columns:
        return {
            'profitable_days_pct': 0.0,
            'profitable_weeks_pct': 0.0,
            'profitable_months_pct': 0.0,
            'avg_trades_per_day': 0.0
        }
    
    df = df.copy()
    df['date'] = pd.to_datetime(df['date'])
    
    daily_pnl = df.groupby(df['date'].dt.date)['pnl'].sum()
    profitable_days = (daily_pnl > 0).sum()
    total_days = len(daily_pnl)
    profitable_days_pct = (profitable_days / total_days * 100) if total_days > 0 else 0
    
    weekly_pnl = df.groupby(df['date'].dt.to_period('W'))['pnl'].sum()
    profitable_weeks = (weekly_pnl > 0).sum()
    total_weeks = len(weekly_pnl)
    profitable_weeks_pct = (profitable_weeks / total_weeks * 100) if total_weeks > 0 else 0
    
    monthly_pnl = df.groupby(df['date'].dt.to_period('M'))['pnl'].sum()
    profitable_months = (monthly_pnl > 0).sum()
    total_months = len(monthly_pnl)
    profitable_months_pct = (profitable_months / total_months * 100) if total_months > 0 else 0
    
    avg_trades_per_day = len(df) / total_days if total_days > 0 else 0
    
    return {
        'profitable_days_pct': round(profitable_days_pct, 1),
        'profitable_weeks_pct': round(profitable_weeks_pct, 1),
        'profitable_months_pct': round(profitable_months_pct, 1),
        'avg_trades_per_day': round(avg_trades_per_day, 1)
    }


def detect_trade_patterns(df):
    """
    Detect common trading patterns and setups.
    """
    if df.empty or 'pnl' not in df.columns:
        return []
    
    patterns = []
    df = df.copy()
    df['date'] = pd.to_datetime(df['date'])
    df['hour'] = df['date'].dt.hour
    df['weekday'] = df['date'].dt.dayofweek
    
    morning_trades = df[(df['hour'] >= 9) & (df['hour'] < 12) & (df['side'] == 'SELL')]
    afternoon_trades = df[(df['hour'] >= 12) & (df['hour'] < 16) & (df['side'] == 'SELL')]
    
    if len(morning_trades) > 0:
        morning_win_rate = (morning_trades['pnl'] > 0).mean() * 100
        morning_avg_pnl = morning_trades['pnl'].mean()
        patterns.append({
            'pattern': 'Morning Session',
            'trades': len(morning_trades),
            'win_rate': round(morning_win_rate, 1),
            'avg_pnl': round(morning_avg_pnl, 2)
        })
    
    if len(afternoon_trades) > 0:
        afternoon_win_rate = (afternoon_trades['pnl'] > 0).mean() * 100
        afternoon_avg_pnl = afternoon_trades['pnl'].mean()
        patterns.append({
            'pattern': 'Afternoon Session',
            'trades': len(afternoon_trades),
            'win_rate': round(afternoon_win_rate, 1),
            'avg_pnl': round(afternoon_avg_pnl, 2)
        })
    
    for symbol in df['symbol'].unique():
        symbol_trades = df[(df['symbol'] == symbol) & (df['side'] == 'SELL')]
        if len(symbol_trades) >= 3:
            win_rate = (symbol_trades['pnl'] > 0).mean() * 100
            avg_pnl = symbol_trades['pnl'].mean()
            patterns.append({
                'pattern': f'{symbol} Trades',
                'trades': len(symbol_trades),
                'win_rate': round(win_rate, 1),
                'avg_pnl': round(avg_pnl, 2)
            })
    
    sells = df[df['side'] == 'SELL'].copy()
    if len(sells) >= 5:
        sells = sells.sort_values('date')
        sells['prev_pnl'] = sells['pnl'].shift(1)
        
        after_win = sells[sells['prev_pnl'] > 0]
        after_loss = sells[sells['prev_pnl'] < 0]
        
        if len(after_win) >= 2:
            patterns.append({
                'pattern': 'After Winning Trade',
                'trades': len(after_win),
                'win_rate': round((after_win['pnl'] > 0).mean() * 100, 1),
                'avg_pnl': round(after_win['pnl'].mean(), 2)
            })
        
        if len(after_loss) >= 2:
            patterns.append({
                'pattern': 'After Losing Trade',
                'trades': len(after_loss),
                'win_rate': round((after_loss['pnl'] > 0).mean() * 100, 1),
                'avg_pnl': round(after_loss['pnl'].mean(), 2)
            })
    
    return patterns


def get_holding_period_analysis(df):
    """
    Analyze trades by holding period (requires matched buy-sell pairs).
    """
    if df.empty or len(df) < 2:
        return pd.DataFrame()
    
    return pd.DataFrame()


def get_all_advanced_metrics(df):
    """
    Calculate all advanced metrics and return as a dictionary.
    """
    sharpe = calculate_sharpe_ratio(df)
    sortino = calculate_sortino_ratio(df)
    dd_info = calculate_max_drawdown_detailed(df)
    risk_reward = calculate_risk_reward_stats(df)
    consistency = calculate_consistency_metrics(df)
    patterns = detect_trade_patterns(df)
    
    return {
        'sharpe_ratio': sharpe,
        'sortino_ratio': sortino,
        'max_drawdown': dd_info['max_drawdown'],
        'max_drawdown_pct': dd_info['max_drawdown_pct'],
        'peak_date': dd_info['peak_date'],
        'trough_date': dd_info['trough_date'],
        'recovery_days': dd_info['recovery_days'],
        'avg_risk_reward': risk_reward['avg_risk_reward'],
        'median_win': risk_reward['median_win'],
        'median_loss': risk_reward['median_loss'],
        'kelly_criterion': risk_reward['kelly_criterion'],
        'profitable_days_pct': consistency['profitable_days_pct'],
        'profitable_weeks_pct': consistency['profitable_weeks_pct'],
        'profitable_months_pct': consistency['profitable_months_pct'],
        'avg_trades_per_day': consistency['avg_trades_per_day'],
        'patterns': patterns
    }
