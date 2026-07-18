"""
交易策略模块
实现文档中的1万本金交易策略
"""

from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime


@dataclass
class TradeResult:
    """单次交易结果"""
    symbol: str
    buy_date: str
    sell_date: str
    buy_price: float
    sell_price: float
    shares: int
    profit: float
    profit_pct: float
    hold_days: int
    exit_reason: str  # 'stop_loss', 'take_profit', 'time_exit', 'manual'


@dataclass
class Account:
    """账户状态"""
    total_capital: float = 10000  # 总本金
    available_cash: float = 7000  # 可用资金（70%仓位）
    reserve_cash: float = 3000    # 备用金（30%保留）
    position_limit: float = 4000  # 单只股票最大仓位
    max_positions: int = 3        # 最大持仓数量
    daily_loss_limit: float = 300 # 单日最大亏损限制

    def __post_init__(self):
        self.current_positions = {}  # 当前持仓
        self.daily_pnl = 0           # 当日盈亏
        self.trade_history = []      # 交易历史


class TradingStrategy:
    """
    1万本金保守交易策略

    核心规则：
    - 总仓位不超70%，保留30%现金
    - 单只股票最多4000元
    - 分仓2-3只
    - 止盈4%-6%，止损3%-5%
    - 单日亏损超300元停手
    """

    def __init__(self, account: Optional[Account] = None):
        self.account = account or Account()
        self.take_profit_range = (0.04, 0.06)  # 止盈4%-6%
        self.stop_loss_range = (0.03, 0.05)     # 止损3%-5%

    def can_buy(self, symbol: str, price: float, date: str) -> tuple[bool, str]:
        """
        判断是否可以买入

        Returns:
            (是否可以买入, 原因说明)
        """
        # 检查现金是否充足
        if self.account.available_cash < price * 100:  # 至少买1手
            return False, "现金不足"

        # 检查持仓数量
        if len(self.account.current_positions) >= self.account.max_positions:
            return False, "持仓数量已达上限"

        # 检查单日亏损是否超限
        if self.account.daily_pnl <= -self.account.daily_loss_limit:
            return False, "单日亏损已达上限，今日停手"

        # 检查单只股票仓位
        max_cost = min(self.account.position_limit, self.account.available_cash)
        if max_cost < price * 100:
            return False, "资金不足买入1手"

        # 价格筛选：5-15元区间
        if price < 5 or price > 15:
            return False, f"价格{price:.2f}不在5-15元区间"

        return True, "可以买入"

    def calculate_shares(self, price: float) -> int:
        """计算可买入股数（100股的整数倍）"""
        max_cost = min(self.account.position_limit, self.account.available_cash)
        max_shares = int(max_cost / price / 100) * 100
        return max_shares if max_shares >= 100 else 0

    def buy(self, symbol: str, price: float, date: str, shares: Optional[int] = None) -> Optional[dict]:
        """
        买入操作

        Returns:
            买入结果或None
        """
        can_buy, reason = self.can_buy(symbol, price, date)
        if not can_buy:
            print(f"[{date}] 无法买入 {symbol}: {reason}")
            return None

        if shares is None:
            shares = self.calculate_shares(price)

        cost = shares * price
        self.account.available_cash -= cost
        self.account.current_positions[symbol] = {
            'symbol': symbol,
            'buy_date': date,
            'buy_price': price,
            'shares': shares,
            'cost': cost,
            'stop_loss': price * (1 - self.stop_loss_range[1]),  # 用5%止损
            'take_profit': price * (1 + self.take_profit_range[0])  # 用4%止盈
        }

        result = {
            'action': 'buy',
            'symbol': symbol,
            'date': date,
            'price': price,
            'shares': shares,
            'cost': cost,
            'remaining_cash': self.account.available_cash
        }

        print(f"[{date}] 买入 {symbol} {shares}股 @{price:.2f}元，成本{cost:.2f}元")
        return result

    def check_exit(self, symbol: str, price: float, date: str) -> Optional[str]:
        """
        检查是否需要卖出

        Returns:
            卖出原因: 'stop_loss', 'take_profit', None
        """
        if symbol not in self.account.current_positions:
            return None

        position = self.account.current_positions[symbol]
        profit_pct = (price - position['buy_price']) / position['buy_price']

        # 检查止损
        if profit_pct <= -self.stop_loss_range[1]:
            return 'stop_loss'

        # 检查止盈
        if profit_pct >= self.take_profit_range[0]:
            return 'take_profit'

        return None

    def sell(self, symbol: str, price: float, date: str, reason: str = 'manual') -> Optional[TradeResult]:
        """
        卖出操作

        Returns:
            交易结果
        """
        if symbol not in self.account.current_positions:
            print(f"[{date}] {symbol} 无持仓")
            return None

        position = self.account.current_positions[symbol]
        shares = position['shares']
        buy_price = position['buy_price']

        # 计算盈亏
        profit = (price - buy_price) * shares
        profit_pct = (price - buy_price) / buy_price
        hold_days = (datetime.strptime(date, "%Y%m%d") -
                     datetime.strptime(position['buy_date'], "%Y%m%d")).days

        # 更新账户
        self.account.available_cash += price * shares
        del self.account.current_positions[symbol]
        self.account.daily_pnl += profit

        # 记录交易
        result = TradeResult(
            symbol=symbol,
            buy_date=position['buy_date'],
            sell_date=date,
            buy_price=buy_price,
            sell_price=price,
            shares=shares,
            profit=profit,
            profit_pct=profit_pct,
            hold_days=hold_days,
            exit_reason=reason
        )
        self.account.trade_history.append(result)

        profit_str = f"+{profit:.2f}" if profit > 0 else f"{profit:.2f}"
        print(f"[{date}] 卖出 {symbol} {shares}股 @{price:.2f}元，盈亏{profit_str}元({profit_pct*100:.2f}%)，持有{hold_days}天，原因:{reason}")

        return result

    def check_all_positions(self, prices: dict, date: str) -> List[TradeResult]:
        """
        检查所有持仓并执行止盈止损

        Args:
            prices: {symbol: current_price}
        """
        results = []
        for symbol in list(self.account.current_positions.keys()):
            if symbol in prices:
                exit_reason = self.check_exit(symbol, prices[symbol], date)
                if exit_reason:
                    result = self.sell(symbol, prices[symbol], date, exit_reason)
                    if result:
                        results.append(result)
        return results

    def get_account_summary(self) -> dict:
        """获取账户摘要"""
        total_value = self.account.available_cash
        total_cost = 0

        for pos in self.account.current_positions.values():
            total_value += pos['shares'] * pos['buy_price']  # 用成本价计算
            total_cost += pos['cost']

        win_trades = [t for t in self.account.trade_history if t.profit > 0]
        lose_trades = [t for t in self.account.trade_history if t.profit < 0]

        return {
            'total_capital': self.account.total_capital,
            'available_cash': self.account.available_cash,
            'position_value': total_value - self.account.available_cash,
            'total_value': total_value,
            'trade_count': len(self.account.trade_history),
            'win_count': len(win_trades),
            'lose_count': len(lose_trades),
            'win_rate': len(win_trades) / len(self.account.trade_history) if self.account.trade_history else 0,
            'total_profit': sum(t.profit for t in self.account.trade_history),
            'max_profit': max((t.profit for t in self.account.trade_history), default=0),
            'max_loss': min((t.profit for t in self.account.trade_history), default=0)
        }

    def print_summary(self):
        """打印账户摘要"""
        summary = self.get_account_summary()
        print("\n" + "="*50)
        print("账户摘要")
        print("="*50)
        print(f"总本金: {summary['total_capital']:.2f} 元")
        print(f"可用现金: {summary['available_cash']:.2f} 元")
        print(f"持仓市值: {summary['position_value']:.2f} 元")
        print(f"总交易次数: {summary['trade_count']}")
        print(f"盈利次数: {summary['win_count']}")
        print(f"亏损次数: {summary['lose_count']}")
        print(f"胜率: {summary['win_rate']*100:.2f}%")
        print(f"总盈亏: {summary['total_profit']:.2f} 元")
        print(f"最大单笔盈利: {summary['max_profit']:.2f} 元")
        print(f"最大单笔亏损: {summary['max_loss']:.2f} 元")
        print("="*50)


if __name__ == "__main__":
    # 测试策略
    account = Account()
    strategy = TradingStrategy(account)

    # 模拟买入
    strategy.buy("000001", 10.0, "20240101", 300)
    strategy.buy("600000", 8.0, "20240102", 400)

    # 模拟止盈
    strategy.sell("000001", 10.5, "20240110", 'take_profit')

    # 模拟止损
    strategy.sell("600000", 7.5, "20240115", 'stop_loss')

    strategy.print_summary()
