"""
股票策略分析系统 - Web版本
使用 Flask + ECharts 实现可视化界面
"""

import os
from flask import Flask, render_template, request, jsonify
from strategy import TradingStrategy, Account
from backtest import Backtester
from stock_db import StockDatabase, HotStocksManager
import pandas as pd
from datetime import datetime, timedelta

# 强制使用演示模式（网络问题）
print("="*60)
print("   股票策略分析系统 - 演示模式")
print("="*60)
print("提示: 网络连接模式暂不可用，使用演示模式")
print("="*60)

# 直接导入演示模式的数据获取器
from data_fetcher_demo import StockDataFetcher

app = Flask(
    __name__,
    template_folder="../frontend/templates",
    static_folder="../frontend/static",
    static_url_path="/static",
)
app.jinja_env.globals.update(zip=zip)

# 创建演示模式的数据获取器
fetcher = StockDataFetcher(demo_mode=True)
database = StockDatabase()


@app.route('/')
def index():
    """首页"""
    return render_template('index.html')


@app.route('/realtime')
def realtime():
    """实时行情页面"""
    return render_template('realtime.html')


@app.route('/backtest')
def backtest_page():
    """回测页面"""
    return render_template('backtest.html')


@app.route('/analysis')
def analysis():
    """分析页面"""
    return render_template('analysis.html')


# ==================== API 接口 ====================

@app.route('/api/search_stock')
def search_stock():
    """搜索股票"""
    keyword = request.args.get('keyword', '').upper()
    try:
        df = fetcher.get_stock_list()
        if df.empty:
            return jsonify({'error': '获取股票列表失败'})

        # 搜索代码或名称
        result = df[df['代码'].str.contains(keyword) | df['名称'].str.contains(keyword)].head(20)

        stocks = []
        for _, row in result.iterrows():
            stocks.append({
                'symbol': row['代码'],
                'name': row['名称'],
                'price': float(row['最新价']),
                'change_pct': float(row['涨跌幅'])
            })

        return jsonify({'stocks': stocks})
    except Exception as e:
        return jsonify({'error': str(e)})


@app.route('/api/stock_price')
def stock_price():
    """获取股票实时价格"""
    symbol = request.args.get('symbol')
    if not symbol:
        return jsonify({'error': '请输入股票代码'})

    data = fetcher.get_current_price(symbol)
    if data:
        return jsonify(data)
    return jsonify({'error': '未找到该股票'})


@app.route('/api/stock_history')
def stock_history():
    """获取股票历史数据"""
    symbol = request.args.get('symbol')
    days = request.args.get('days', 90, type=int)

    if not symbol:
        return jsonify({'error': '请输入股票代码'})

    # 计算日期范围
    end_date = datetime.now().strftime("%Y%m%d")
    start_date = (datetime.now() - timedelta(days=days)).strftime("%Y%m%d")

    data = fetcher.get_stock_history(symbol, start_date=start_date, end_date=end_date)

    if data.empty:
        return jsonify({'error': '获取数据失败'})

    # 转换为前端需要的格式
    history = {
        'dates': [d.strftime("%Y-%m-%d") for d in data.index],
        'prices': [float(v) for v in data['close']],
        'volumes': [float(v) for v in data['volume']],
        'highs': [float(v) for v in data['high']],
        'lows': [float(v) for v in data['low']],
        'opens': [float(v) for v in data['open']],
        'change_pcts': [float(v) for v in data['change_pct']]
    }

    return jsonify(history)


@app.route('/api/run_backtest')
def run_backtest():
    """运行回测"""
    symbol = request.args.get('symbol')
    months = request.args.get('months', 36, type=int)

    if not symbol:
        return jsonify({'error': '请输入股票代码'})

    # 计算日期范围
    end_date = datetime.now().strftime("%Y%m%d")
    start_date = (datetime.now() - timedelta(days=365*3)).strftime("%Y%m%d")

    backtester = Backtester(initial_capital=10000, fetcher=fetcher)
    result = backtester.run_simple_backtest(symbol, start_date, end_date)

    if not result or result.get('total_trades', 0) == 0:
        return jsonify({'error': '回测期间未产生交易'})

    # 返回回测结果
    return jsonify({
        'symbol': symbol,
        'total_trades': result['total_trades'],
        'win_trades': result['win_trades'],
        'lose_trades': result['lose_trades'],
        'win_rate': round(result['win_rate'] * 100, 2),
        'total_profit': round(result['total_profit'], 2),
        'avg_profit': round(result['avg_profit'], 2),
        'max_profit': round(result['max_profit'], 2),
        'max_loss': round(result['max_loss'], 2),
        'profit_rate': round(result['profit_rate'] * 100, 2),
        'max_drawdown': round(result['max_drawdown'] * 100, 2),
        'avg_hold_days': round(result['avg_hold_days'], 1),
        'trades': [
            {
                'buy_date': t.buy_date,
                'sell_date': t.sell_date,
                'buy_price': round(t.buy_price, 2),
                'sell_price': round(t.sell_price, 2),
                'profit': round(t.profit, 2),
                'profit_pct': round(t.profit_pct * 100, 2),
                'hold_days': t.hold_days,
                'exit_reason': t.exit_reason
            }
            for t in result['trades']
        ]
    })


@app.route('/api/monthly_simulation')
def monthly_simulation():
    """月度收益模拟"""
    symbol = request.args.get('symbol')
    months = request.args.get('months', 36, type=int)

    if not symbol:
        return jsonify({'error': '请输入股票代码'})

    backtester = Backtester(fetcher=fetcher)
    result = backtester.simulate_monthly_returns(symbol, months)

    if not result:
        return jsonify({'error': '模拟失败'})

    return jsonify({
        'symbol': symbol,
        'simulated_months': result['simulated_months'],
        'total_return': round(result['total_return'] * 100, 2),
        'avg_monthly_return': round(result['avg_monthly_return'] * 100, 2),
        'months_to_double': result['months_to_double'],
        'years_to_double': round(result['years_to_double'], 1)
    })


@app.route('/api/strategy_summary')
def strategy_summary():
    """策略摘要"""
    return jsonify({
        'total_capital': 10000,
        'available_cash': 7000,
        'reserve_cash': 3000,
        'position_limit': 4000,
        'max_positions': 3,
        'take_profit': '4%-6%',
        'stop_loss': '3%-5%',
        'daily_loss_limit': 300,
        'price_range': '5-15元'
    })


@app.route('/api/filter_stocks')
def filter_stocks():
    """筛选股票"""
    min_price = request.args.get('min_price', 5, type=float)
    max_price = request.args.get('max_price', 15, type=float)

    stocks = fetcher.get_stock_by_price_range(min_price, max_price)

    return jsonify({
        'count': len(stocks),
        'stocks': stocks[:50]  # 只返回前50只
    })


# ==================== 热门股票 API ====================

@app.route('/api/hot_stocks')
def hot_stocks():
    """获取热门股票列表"""
    sector = request.args.get('sector')
    limit = request.args.get('limit', 20, type=int)

    stocks = HotStocksManager.get_hot_stocks(sector, limit)

    # 获取实时价格（添加错误处理）
    result = []
    for stock in stocks:
        try:
            price_info = fetcher.get_current_price(stock['symbol'])
            if price_info and price_info.get('price'):
                result.append({
                    'symbol': stock['symbol'],
                    'name': stock['name'],
                    'sector': stock['sector'],
                    'price': price_info.get('price'),
                    'change_pct': price_info.get('change_pct', 0),
                    'high': price_info.get('high'),
                    'low': price_info.get('low'),
                    'volume': price_info.get('volume')
                })
        except Exception as e:
            print(f"获取 {stock['symbol']} 价格失败: {e}")
            # 如果获取失败，只返回基本信息
            result.append({
                'symbol': stock['symbol'],
                'name': stock['name'],
                'sector': stock['sector'],
                'price': 0,
                'change_pct': 0
            })

    return jsonify({'stocks': result})


@app.route('/api/hot_sectors')
def hot_sectors():
    """获取热门板块"""
    sectors = HotStocksManager.get_by_sector()
    return jsonify({'sectors': sectors})


@app.route('/api/market_overview')
def market_overview():
    """市场概览 - 涨跌幅榜"""
    try:
        df = fetcher.get_stock_list()
        if df.empty:
            return jsonify({
                'error': '获取数据失败',
                'top_gainers': [],
                'top_losers': [],
                'top_volume': []
            })

        # 确保数值列是正确的类型
        df['最新价'] = pd.to_numeric(df['最新价'], errors='coerce')
        df['涨跌幅'] = pd.to_numeric(df['涨跌幅'], errors='coerce')
        df['成交量'] = pd.to_numeric(df['成交量'], errors='coerce')

        # 过滤无效数据
        df = df.dropna(subset=['最新价', '涨跌幅'])

        # 涨幅榜前10
        top_gainers = df.nlargest(10, '涨跌幅')[['代码', '名称', '最新价', '涨跌幅', '成交量']]
        top_gainers = top_gainers.to_dict('records')

        # 跌幅榜前10
        top_losers = df.nsmallest(10, '涨跌幅')[['代码', '名称', '最新价', '涨跌幅', '成交量']]
        top_losers = top_losers.to_dict('records')

        # 成交量榜前10
        top_volume = df.nlargest(10, '成交量')[['代码', '名称', '最新价', '涨跌幅', '成交量']]
        top_volume = top_volume.to_dict('records')

        return jsonify({
            'top_gainers': top_gainers,
            'top_losers': top_losers,
            'top_volume': top_volume
        })
    except Exception as e:
        print(f"市场概览获取失败: {e}")
        return jsonify({
            'error': str(e),
            'top_gainers': [],
            'top_losers': [],
            'top_volume': []
        })


# ==================== 数据库 API ====================

@app.route('/api/db/save')
def db_save():
    """保存股票数据到数据库"""
    symbol = request.args.get('symbol')
    if not symbol:
        return jsonify({'error': '请输入股票代码'})

    try:
        # 获取数据
        data = fetcher.get_stock_history(symbol)
        if data.empty:
            return jsonify({'error': '获取数据失败'})

        price_info = fetcher.get_current_price(symbol)
        info = {
            '代码': symbol,
            '名称': price_info.get('name', '-'),
            '最新价': price_info.get('price', 0),
            '涨跌幅': price_info.get('change_pct', 0),
            '行业': price_info.get('sector', '-'),
            '更新时间': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        success = database.save_stock_data(symbol, data, info)
        return jsonify({'success': success, 'message': f'已保存 {symbol} 数据'})
    except Exception as e:
        return jsonify({'error': str(e)})


@app.route('/api/db/load')
def db_load():
    """从数据库加载股票数据"""
    symbol = request.args.get('symbol')
    if not symbol:
        return jsonify({'error': '请输入股票代码'})

    try:
        data = database.load_stock_data(symbol)
        info = database.load_stock_info(symbol)

        if data.empty:
            return jsonify({'error': '数据库中没有该股票数据，请先保存'})

        history = {
            'symbol': symbol,
            'name': info.get('名称', '-'),
            'dates': [d.strftime("%Y-%m-%d") for d in data.index],
            'prices': [float(v) for v in data['close']],
            'volumes': [float(v) for v in data['volume']],
            'highs': [float(v) for v in data['high']],
            'lows': [float(v) for v in data['low']],
            'opens': [float(v) for v in data['open']],
            'change_pcts': [float(v) for v in data['change_pct']] if 'change_pct' in data.columns else []
        }

        return jsonify(history)
    except Exception as e:
        return jsonify({'error': str(e)})


@app.route('/api/db/update')
def db_update():
    """更新数据库中的股票数据"""
    symbol = request.args.get('symbol')
    if not symbol:
        return jsonify({'error': '请输入股票代码'})

    try:
        success = database.update_stock(symbol, fetcher)
        if success:
            return jsonify({'success': True, 'message': f'已更新 {symbol} 数据'})
        return jsonify({'error': '更新失败'})
    except Exception as e:
        return jsonify({'error': str(e)})


@app.route('/api/db/list')
def db_list():
    """列出数据库中所有股票"""
    try:
        stocks = database.list_stocks()
        return jsonify({'stocks': stocks})
    except Exception as e:
        return jsonify({'error': str(e)})


@app.route('/api/db/delete')
def db_delete():
    """删除数据库中的股票"""
    symbol = request.args.get('symbol')
    if not symbol:
        return jsonify({'error': '请输入股票代码'})

    try:
        success = database.delete_stock(symbol)
        return jsonify({'success': success, 'message': f'已删除 {symbol}'})
    except Exception as e:
        return jsonify({'error': str(e)})


@app.route('/api/db/info')
def db_info():
    """获取股票数据库信息"""
    symbol = request.args.get('symbol')
    if not symbol:
        return jsonify({'error': '请输入股票代码'})

    try:
        info = database.load_stock_info(symbol)
        last_update = database.get_last_update(symbol)

        if not info:
            return jsonify({'error': '数据库中没有该股票'})

        return jsonify({
            'info': info,
            'last_update': last_update
        })
    except Exception as e:
        return jsonify({'error': str(e)})


if __name__ == '__main__':
    print("股票策略分析系统启动中...")
    print("请在浏览器中打开: http://127.0.0.1:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
