"""
股票数据获取模块 - 演示模式
支持模拟数据和手动导入
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, List
from pathlib import Path


class StockDataFetcher:
    """股票数据获取器 - 演示模式"""

    def __init__(self, demo_mode=True):
        self.demo_mode = demo_mode
        self.today = datetime.now().strftime("%Y%m%d")
        self.data_dir = Path('./data')
        self.data_dir.mkdir(exist_ok=True)

    def get_stock_list(self) -> pd.DataFrame:
        """获取 A 股股票列表（演示数据）"""
        if self.demo_mode:
            return self._get_demo_stock_list()

        # 尝试从本地文件加载
        local_file = self.data_dir / 'stock_list.csv'
        if local_file.exists():
            df = pd.read_csv(local_file)
            print(f"从本地加载 {len(df)} 只股票")
            return df

        return pd.DataFrame()

    def _get_demo_stock_list(self) -> pd.DataFrame:
        """生成演示用的股票列表"""
        print("使用演示模式 - 股票列表")

        demo_stocks = [
            ('000001', '平安银行', 12.50, 1.2, 1500000),
            ('000002', '万科A', 8.80, -0.5, 2000000),
            ('000063', '中兴通讯', 28.60, 2.1, 800000),
            ('000333', '美的集团', 65.20, 0.8, 500000),
            ('000651', '格力电器', 35.40, -0.3, 900000),
            ('000858', '五粮液', 145.80, 1.5, 300000),
            ('600000', '浦发银行', 7.20, 0.6, 1800000),
            ('600036', '招商银行', 32.50, 1.1, 1200000),
            ('600519', '贵州茅台', 1680.00, 0.9, 50000),
            ('600887', '伊利股份', 28.90, -0.2, 600000),
            ('601318', '中国平安', 42.30, 0.7, 1000000),
            ('601398', '工商银行', 5.10, 0.3, 3000000),
            ('601939', '建设银行', 6.80, 0.4, 2500000),
            ('601288', '农业银行', 3.90, 0.2, 2800000),
            ('002415', '海康威视', 32.80, 1.3, 700000),
            ('002594', '比亚迪', 220.50, 2.5, 200000),
            ('300059', '东方财富', 15.60, 1.8, 1500000),
            ('300750', '宁德时代', 185.20, 3.1, 400000),
            ('000661', '长春高新', 125.40, -1.2, 100000),
            ('600276', '恒瑞医药', 42.80, 0.5, 400000),
        ]

        df = pd.DataFrame(demo_stocks, columns=['代码', '名称', '最新价', '涨跌幅', '成交量'])
        df['成交额'] = df['最新价'] * df['成交量']
        df['今开'] = df['最新价'] * (1 - df['涨跌幅'] / 100 * 0.5)
        df['最高'] = df['最新价'] * (1 + abs(df['涨跌幅']) / 100 * 0.7)
        df['最低'] = df['最新价'] * (1 - abs(df['涨跌幅']) / 100 * 0.5)

        return df

    def get_stock_history(self, symbol: str, period: str = "daily",
                         start_date: Optional[str] = None,
                         end_date: Optional[str] = None) -> pd.DataFrame:
        """获取单只股票历史数据"""
        # 尝试从本地文件加载
        local_file = self.data_dir / f'{symbol}_history.csv'
        if local_file.exists():
            df = pd.read_csv(local_file, index_col=0, parse_dates=True)
            print(f"从本地加载 {symbol} 历史数据: {len(df)} 条")
            return df

        # 使用模拟数据
        if self.demo_mode:
            return self._get_demo_history(symbol, start_date, end_date)

        return pd.DataFrame()

    def _get_demo_history(self, symbol: str, start_date: Optional[str] = None,
                         end_date: Optional[str] = None) -> pd.DataFrame:
        """生成演示用的历史数据"""
        if not end_date:
            end_date = datetime.now()
        else:
            end_date = pd.to_datetime(end_date)

        if not start_date:
            start_date = end_date - timedelta(days=90)
        else:
            start_date = pd.to_datetime(start_date)

        # 获取当前价格
        stock_list = self.get_stock_list()
        stock = stock_list[stock_list['代码'] == symbol]

        if stock.empty:
            return pd.DataFrame()

        current_price = float(stock['最新价'].values[0])

        # 生成模拟历史数据
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        # 只保留工作日
        dates = [d for d in dates if d.weekday() < 5]

        data = []
        price = current_price * 0.9  # 起始价格

        for date in dates:
            # 随机波动
            change = np.random.randn() * 0.02  # 2% 标准差
            price = price * (1 + change)

            # 日内波动
            high = price * (1 + abs(np.random.randn()) * 0.01)
            low = price * (1 - abs(np.random.randn()) * 0.01)
            open_price = price * (1 + np.random.randn() * 0.005)

            # 成交量
            volume = np.random.randint(500000, 2000000)

            data.append({
                'date': date,
                'open': round(open_price, 2),
                'high': round(high, 2),
                'low': round(low, 2),
                'close': round(price, 2),
                'volume': volume,
                'change_pct': round(change * 100, 2)
            })

        df = pd.DataFrame(data)
        df.set_index('date', inplace=True)

        print(f"生成 {symbol} 模拟数据: {len(df)} 条")
        return df

    def get_current_price(self, symbol: str) -> dict:
        """获取股票实时行情"""
        stock_list = self.get_stock_list()
        stock = stock_list[stock_list['代码'] == symbol]

        if stock.empty:
            return {}

        row = stock.iloc[0]
        return {
            'symbol': symbol,
            'name': str(row['名称']),
            'price': float(row['最新价']),
            'change_pct': float(row['涨跌幅']),
            'volume': float(row['成交量']),
            'amount': float(row['成交额']),
            'high': float(row['最高']),
            'low': float(row['最低']),
            'open': float(row['今开']),
            'update_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

    def get_stock_by_price_range(self, min_price: float = 5, max_price: float = 15) -> List[dict]:
        """获取指定价格区间的股票"""
        df = self.get_stock_list()
        df = df[(df['最新价'] >= min_price) & (df['最新价'] <= max_price)]

        result = []
        for _, row in df.iterrows():
            result.append({
                'symbol': str(row['代码']),
                'name': str(row['名称']),
                'price': float(row['最新价']),
                'change_pct': float(row['涨跌幅']),
                'volume': float(row['成交量']),
                'amount': float(row['成交额'])
            })

        return result

    def import_from_csv(self, symbol: str, csv_path: str) -> bool:
        """从 CSV 文件导入股票数据"""
        try:
            df = pd.read_csv(csv_path)
            # 保存到本地
            local_path = self.data_dir / f'{symbol}_history.csv'
            df.to_csv(local_path)
            print(f"已导入 {symbol} 数据: {len(df)} 条")
            return True
        except Exception as e:
            print(f"导入失败: {e}")
            return False


# 创建全局实例
fetcher = StockDataFetcher(demo_mode=True)


if __name__ == "__main__":
    print("测试演示模式数据获取...")

    # 测试股票列表
    stocks = fetcher.get_stock_list()
    print(f"\n股票列表: {len(stocks)} 只")
    print(stocks.head())

    # 测试历史数据
    history = fetcher.get_stock_history("000001")
    print(f"\n历史数据: {len(history)} 条")
    print(history.tail())

    # 测试实时价格
    price = fetcher.get_current_price("000001")
    print(f"\n实时价格: {price}")
