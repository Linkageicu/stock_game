"""
回测模块
用历史数据验证交易策略
"""

import pandas as pd
from typing import List, Dict, Optional
from datetime import datetime
from strategy import TradingStrategy, Account, TradeResult


class Backtester:
    """策略回测器"""

    def __init__(self, initial_capital: float = 10000, fetcher=None):
        self.account = Account(total_capital=initial_capital)
        self.strategy = TradingStrategy(self.account)
        if fetcher is None:
            from data_fetcher import StockDataFetcher
            fetcher = StockDataFetcher()
        self.fetcher = fetcher

    def run_simple_backtest(self, symbol: str, start_date: str, end_date: str) -> Dict:
        """
        单只股票简单回测
        使用简单的买入持有策略测试止盈止损效果
        """
        print(f"\n开始回测 {symbol} ({start_date} - {end_date})...")

        # 获取历史数据
        data = self.fetcher.get_stock_history(symbol, start_date=start_date, end_date=end_date)
        if data.empty:
            print(f"无法获取 {symbol} 数据")
            return {}

        results = []
        in_position = False
        buy_price = 0
        buy_date = ""
        shares = 0

        for idx, row in data.iterrows():
            date_str = idx.strftime("%Y%m%d")
            price = row['close']

            # 简单策略：开盘后半小时不操作，用收盘价判断
            # 这里简化为直接用收盘价

            if not in_position:
                # 检查是否满足买入条件
                can_buy, _ = self.strategy.can_buy(symbol, price, date_str)
                if can_buy:
                    shares = self.strategy.calculate_shares(price)
                    if shares > 0:
                        self.strategy.buy(symbol, price, date_str, shares)
                        in_position = True
                        buy_price = price
                        buy_date = date_str

            else:
                # 检查是否卖出
                exit_reason = self.strategy.check_exit(symbol, price, date_str)
                if exit_reason:
                    result = self.strategy.sell(symbol, price, date_str, exit_reason)
                    if result:
                        results.append(result)
                    in_position = False

        # 强制平仓
        if in_position:
            last_date = data.index[-1].strftime("%Y%m%d")
            last_price = data['close'].iloc[-1]
            result = self.strategy.sell(symbol, last_price, last_date, 'time_exit')
            if result:
                results.append(result)

        return self._analyze_results(results, symbol)

    def _analyze_results(self, results: List[TradeResult], symbol: str) -> Dict:
        """分析回测结果"""
        if not results:
            return {'symbol': symbol, 'trades': 0}

        total_profit = sum(r.profit for r in results)
        win_trades = [r for r in results if r.profit > 0]
        lose_trades = [r for r in results if r.profit <= 0]

        # 计算最大回撤
        cumulative = []
        running_total = 0
        for r in results:
            running_total += r.profit
            cumulative.append(running_total)

        max_drawdown = 0
        peak = cumulative[0] if cumulative else 0
        for val in cumulative:
            if val > peak:
                peak = val
            drawdown = (peak - val) / (self.account.total_capital + peak) if peak > 0 else 0
            max_drawdown = max(max_drawdown, drawdown)

        avg_hold_days = sum(r.hold_days for r in results) / len(results)

        return {
            'symbol': symbol,
            'total_trades': len(results),
            'win_trades': len(win_trades),
            'lose_trades': len(lose_trades),
            'win_rate': len(win_trades) / len(results) if results else 0,
            'total_profit': total_profit,
            'avg_profit': total_profit / len(results) if results else 0,
            'max_profit': max((r.profit for r in results), default=0),
            'max_loss': min((r.profit for r in results), default=0),
            'profit_rate': total_profit / self.account.total_capital,
            'max_drawdown': max_drawdown,
            'avg_hold_days': avg_hold_days,
            'trades': results
        }

    def run_multi_stock_backtest(self, symbols: List[str], start_date: str, end_date: str) -> pd.DataFrame:
        """多股票回测"""
        all_results = []

        for symbol in symbols:
            self.account = Account()  # 重置账户
            self.strategy.account = self.account

            result = self.run_simple_backtest(symbol, start_date, end_date)
            if result and result.get('total_trades', 0) > 0:
                all_results.append({
                    '代码': symbol,
                    '交易次数': result['total_trades'],
                    '胜率': f"{result['win_rate']*100:.1f}%",
                    '总盈亏': f"{result['total_profit']:.2f}",
                    '收益率': f"{result['profit_rate']*100:.2f}%",
                    '最大回撤': f"{result['max_drawdown']*100:.2f}%",
                    '平均持仓天数': f"{result['avg_hold_days']:.1f}",
                    '最大单笔盈利': f"{result['max_profit']:.2f}",
                    '最大单笔亏损': f"{result['max_loss']:.2f}"
                })

        return pd.DataFrame(all_results)

    def simulate_monthly_returns(self, symbol: str, months: int = 36) -> Dict:
        """
        模拟月度收益情况
        估算按文档策略需要多久翻倍
        """
        print(f"\n模拟 {symbol} {months}个月的投资表现...")

        data = self.fetcher.get_stock_history(symbol)
        if data.empty or len(data) < months * 20:
            print("数据不足")
            return {}

        # 随机抽取36个交易月（简化模拟）
        monthly_returns = []

        for i in range(min(months, len(data) // 20)):
            start_idx = i * 20
            end_idx = min(start_idx + 20, len(data))
            month_data = data.iloc[start_idx:end_idx]

            if len(month_data) < 10:
                continue

            # 计算当月涨跌
            start_price = month_data['close'].iloc[0]
            end_price = month_data['close'].iloc[-1]
            month_return = (end_price - start_price) / start_price

            # 应用止盈止损
            for _, row in month_data.iterrows():
                price = row['close']
                daily_change = (price - start_price) / start_price

                # 止损
                if daily_change <= -0.05:
                    month_return = -0.05
                    break
                # 止盈
                elif daily_change >= 0.06:
                    month_return = 0.06
                    break

            monthly_returns.append(month_return)

        total_return = sum(monthly_returns)
        avg_monthly = total_return / len(monthly_returns) if monthly_returns else 0

        # 估算翻倍时间
        if avg_monthly > 0:
            months_to_double = int(1 / avg_monthly)
        else:
            months_to_double = float('inf')

        return {
            'symbol': symbol,
            'simulated_months': len(monthly_returns),
            'total_return': total_return,
            'avg_monthly_return': avg_monthly,
            'months_to_double': months_to_double,
            'years_to_double': months_to_double / 12 if months_to_double != float('inf') else float('inf')
        }

    def print_comparison(self, conservative_result: Dict, aggressive_result: Dict):
        """对比保守和激进策略"""
        print("\n" + "="*60)
        print("策略对比：保守 vs 激进")
        print("="*60)

        print(f"\n保守策略 (止盈4%-6%, 止损3%-5%):")
        if conservative_result:
            print(f"  月均收益: {conservative_result.get('avg_monthly_return', 0)*100:.2f}%")
            print(f"  预计翻倍时间: {conservative_result.get('years_to_double', 0):.1f} 年")

        print(f"\n激进策略 (止盈10%+, 止损放宽):")
        if aggressive_result:
            print(f"  月均收益: {aggressive_result.get('avg_monthly_return', 0)*100:.2f}%")
            print(f"  预计翻倍时间: {aggressive_result.get('years_to_double', 0):.1f} 年")

        print("\n结论：")
        print("  保守策略：慢但稳，回撤小")
        print("  激进策略：快但风险大，容易大亏")
        print("="*60)


def main():
    """主函数 - 演示回测功能"""
    backtester = Backtester(initial_capital=10000)

    # 测试几只常见股票
    test_symbols = ["000001", "600000", "000002", "600519"]

    print("="*60)
    print("股票策略回测系统")
    print("="*60)

    # 单股票回测示例
    print("\n【示例1】单只股票回测 - 平安银行(000001)")
    result = backtester.run_simple_backtest("000001", "20210101", "20240101")

    if result.get('total_trades', 0) > 0:
        print(f"\n回测结果:")
        print(f"  交易次数: {result['total_trades']}")
        print(f"  胜率: {result['win_rate']*100:.1f}%")
        print(f"  总盈亏: {result['total_profit']:.2f} 元")
        print(f"  收益率: {result['profit_rate']*100:.2f}%")
        print(f"  最大回撤: {result['max_drawdown']*100:.2f}%")
        print(f"  平均持仓: {result['avg_hold_days']:.1f} 天")

    # 月度收益模拟
    print("\n【示例2】月度收益模拟")
    monthly_sim = backtester.simulate_monthly_returns("000001", months=36)

    if monthly_sim:
        print(f"\n模拟结果 ({monthly_sim['simulated_months']}个月):")
        print(f"  累计收益: {monthly_sim['total_return']*100:.2f}%")
        print(f"  月均收益: {monthly_sim['avg_monthly_return']*100:.2f}%")
        print(f"  预计翻倍时间: {monthly_sim['years_to_double']:.1f} 年")

    backtester.strategy.print_summary()


if __name__ == "__main__":
    main()
