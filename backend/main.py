"""
股票策略分析系统 - 主程序
整合数据获取、策略回测、实时监控功能
"""

import sys
from data_fetcher import StockDataFetcher
from strategy import TradingStrategy, Account
from backtest import Backtester
import pandas as pd


def print_menu():
    """打印主菜单"""
    print("\n" + "="*50)
    print("   股票策略分析系统")
    print("="*50)
    print("1. 获取股票列表")
    print("2. 查看股票实时行情")
    print("3. 下载历史数据")
    print("4. 策略回测")
    print("5. 月度收益模拟")
    print("6. 筛选低价股")
    print("0. 退出")
    print("="*50)


def get_stock_list(fetcher: StockDataFetcher):
    """获取股票列表"""
    print("\n正在获取A股列表...")
    df = fetcher.get_stock_list()

    if not df.empty:
        print(f"\n共 {len(df)} 只股票")
        print("\n前10只:")
        print(df[['代码', '名称', '最新价', '涨跌幅', '成交量']].head(10).to_string(index=False))

        # 保存到文件
        filename = "stock_list.csv"
        df.to_csv(filename, index=False)
        print(f"\n完整列表已保存到 {filename}")


def get_realtime_price(fetcher: StockDataFetcher):
    """查看实时行情"""
    symbol = input("\n请输入股票代码(如 000001): ").strip()

    if not symbol:
        print("代码不能为空")
        return

    print(f"\n正在查询 {symbol}...")
    price_data = fetcher.get_current_price(symbol)

    if price_data:
        print(f"\n{'='*40}")
        print(f"股票: {price_data.get('name')} ({price_data.get('symbol')})")
        print(f"最新价: {price_data.get('price'):.2f}")
        print(f"涨跌幅: {price_data.get('change_pct'):+.2f}%")
        print(f"今开: {price_data.get('open'):.2f}")
        print(f"最高: {price_data.get('high'):.2f}")
        print(f"最低: {price_data.get('low'):.2f}")
        print(f"成交量: {price_data.get('volume'):,.0f}")
        print(f"更新时间: {price_data.get('update_time')}")
        print(f"{'='*40}")
    else:
        print("未找到该股票")


def download_history(fetcher: StockDataFetcher):
    """下载历史数据"""
    symbol = input("\n请输入股票代码(如 000001): ").strip()

    if not symbol:
        print("代码不能为空")
        return

    print(f"\n正在下载 {symbol} 历史数据...")
    data = fetcher.get_stock_history(symbol)

    if not data.empty:
        filename = f"{symbol}_history.csv"
        fetcher.save_to_csv(data, filename)
        print(f"\n数据范围: {data.index.min()} 至 {data.index.max()}")
        print(f"共 {len(data)} 条记录")
        print("\n最新5天:")
        print(data.tail().to_string())
    else:
        print("下载失败")


def run_backtest(fetcher: StockDataFetcher):
    """运行策略回测"""
    print("\n--- 策略回测 ---")
    print("1. 单只股票回测")
    print("2. 多只股票对比")

    choice = input("\n请选择 (1/2): ").strip()

    backtester = Backtester(initial_capital=10000)

    if choice == "1":
        symbol = input("\n请输入股票代码(如 000001): ").strip()
        if not symbol:
            print("代码不能为空")
            return

        start_date = input("开始日期(如20210101，回车默认3年前): ").strip() or None
        end_date = input("结束日期(如20240101，回车默认今天): ").strip() or None

        result = backtester.run_simple_backtest(symbol, start_date or "20210101", end_date or "20240101")

        if result.get('total_trades', 0) > 0:
            print(f"\n回测结果:")
            print(f"  交易次数: {result['total_trades']}")
            print(f"  胜率: {result['win_rate']*100:.1f}%")
            print(f"  总盈亏: {result['total_profit']:.2f} 元")
            print(f"  收益率: {result['profit_rate']*100:.2f}%")
            print(f"  最大回撤: {result['max_drawdown']*100:.2f}%")
            print(f"  平均持仓: {result['avg_hold_days']:.1f} 天")

            # 分析结论
            print(f"\n分析结论:")
            if result['profit_rate'] > 0:
                print(f"  策略有效，盈利 {result['total_profit']:.2f} 元")
                print(f"  年化收益约 {result['profit_rate']/3*100:.1f}%")
            else:
                print(f"  该股票不适合此策略")
        else:
            print("回测期间未产生交易")

    elif choice == "2":
        symbols_input = input("\n请输入股票代码，用逗号分隔(如 000001,600000,000002): ").strip()
        symbols = [s.strip() for s in symbols_input.split(',') if s.strip()]

        if not symbols:
            print("请输入至少一个股票代码")
            return

        start_date = input("开始日期(如20210101): ").strip() or "20210101"
        end_date = input("结束日期(如20240101): ").strip() or "20240101"

        print(f"\n正在回测 {len(symbols)} 只股票...")
        results_df = backtester.run_multi_stock_backtest(symbols, start_date, end_date)

        if not results_df.empty:
            print("\n回测对比结果:")
            print(results_df.to_string(index=False))

            filename = "backtest_results.csv"
            results_df.to_csv(filename, index=False)
            print(f"\n结果已保存到 {filename}")


def monthly_simulation(fetcher: StockDataFetcher):
    """月度收益模拟"""
    symbol = input("\n请输入股票代码(如 000001): ").strip()

    if not symbol:
        print("代码不能为空")
        return

    months = input("模拟月数(默认36): ").strip()
    months = int(months) if months.isdigit() else 36

    backtester = Backtester()
    result = backtester.simulate_monthly_returns(symbol, months)

    if result:
        print(f"\n{symbol} 月度收益模拟 ({result['simulated_months']}个月):")
        print(f"  累计收益: {result['total_return']*100:.2f}%")
        print(f"  月均收益: {result['avg_monthly_return']*100:.2f}%")

        years = result['years_to_double']
        if years < float('inf'):
            print(f"\n  预计翻倍时间: {years:.1f} 年 (约{int(years*12)}个月)")

            # 对比文档中的预期
            print(f"\n与文档对比:")
            print(f"  文档预期: 约3年翻倍(月均3%)")
            print(f"  实际模拟: {years:.1f}年翻倍(月均{result['avg_monthly_return']*100:.2f}%)")

            if years < 3:
                print(f"  结论: 表现优于文档预期")
            else:
                print(f"  结论: 需要更长时间或提升胜率")
        else:
            print(f"\n  按当前策略无法实现翻倍")
    else:
        print("模拟失败，请检查股票代码")


def filter_low_price_stocks(fetcher: StockDataFetcher):
    """筛选低价股"""
    print("\n--- 筛选5-15元区间股票 ---")

    min_price = input("最低价格(默认5): ").strip()
    min_price = float(min_price) if min_price else 5

    max_price = input("最高价格(默认15): ").strip()
    max_price = float(max_price) if max_price else 15

    print(f"\n正在筛选 {min_price}-{max_price} 元区间的股票...")
    stocks = fetcher.get_stock_by_price_range(min_price, max_price)

    if stocks:
        print(f"\n找到 {len(stocks)} 只符合条件的股票:")
        print(f"\n{'代码':<10}{'名称':<12}{'价格':<10}{'涨跌幅':<10}{'成交量':<15}")
        print("-"*60)

        for stock in stocks[:20]:  # 只显示前20只
            print(f"{stock['symbol']:<10}{stock['name']:<12}{stock['price']:<10.2f}{stock['change_pct']:<10.2f}{stock['volume']:<15,.0f}")

        # 保存到文件
        df = pd.DataFrame(stocks)
        filename = f"stocks_{min_price}-{max_price}yuan.csv"
        df.to_csv(filename, index=False)
        print(f"\n完整列表已保存到 {filename}")


def main():
    """主函数"""
    fetcher = StockDataFetcher()

    print("\n欢迎使用股票策略分析系统!")
    print("基于文档中的1万本金保守交易策略")

    while True:
        print_menu()
        choice = input("\n请选择功能 (0-6): ").strip()

        if choice == "1":
            get_stock_list(fetcher)
        elif choice == "2":
            get_realtime_price(fetcher)
        elif choice == "3":
            download_history(fetcher)
        elif choice == "4":
            run_backtest(fetcher)
        elif choice == "5":
            monthly_simulation(fetcher)
        elif choice == "6":
            filter_low_price_stocks(fetcher)
        elif choice == "0":
            print("\n再见!")
            break
        else:
            print("\n无效选择，请重新输入")

        input("\n按回车继续...")


if __name__ == "__main__":
    main()
