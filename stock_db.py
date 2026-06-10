"""
股票数据存储模块
使用 Excel 文件作为本地数据库
"""

import os
import pandas as pd
from datetime import datetime
from pathlib import Path


class StockDatabase:
    """股票本地数据库 - 使用Excel文件存储"""

    def __init__(self, db_dir='./database'):
        self.db_dir = Path(db_dir)
        self.db_dir.mkdir(exist_ok=True)
        print(f"数据库目录: {self.db_dir.absolute()}")

    def get_stock_path(self, symbol: str) -> Path:
        """获取股票数据文件路径"""
        return self.db_dir / f"{symbol}.xlsx"

    def save_stock_data(self, symbol: str, data: pd.DataFrame, info: dict = None) -> bool:
        """
        保存股票数据到Excel

        Args:
            symbol: 股票代码
            data: 历史数据DataFrame
            info: 股票基本信息 {名称, 行业, 最新价等}
        """
        try:
            filepath = self.get_stock_path(symbol)

            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                # 写入历史数据
                if not data.empty:
                    data.to_excel(writer, sheet_name='历史数据', index=True)

                # 写入基本信息
                if info:
                    info_df = pd.DataFrame([info])
                    info_df.to_excel(writer, sheet_name='基本信息', index=False)

                # 写入更新记录
                update_log = pd.DataFrame([{
                    '更新时间': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    '数据条数': len(data),
                    '最新日期': data.index.max().strftime("%Y-%m-%d") if not data.empty else '-'
                }])
                update_log.to_excel(writer, sheet_name='更新记录', index=False)

            print(f"已保存 {symbol} 数据到 {filepath.name}")
            return True

        except Exception as e:
            print(f"保存失败: {e}")
            return False

    def load_stock_data(self, symbol: str) -> pd.DataFrame:
        """从Excel加载股票历史数据"""
        try:
            filepath = self.get_stock_path(symbol)
            if not filepath.exists():
                return pd.DataFrame()

            data = pd.read_excel(filepath, sheet_name='历史数据', index_col=0)
            data.index = pd.to_datetime(data.index)
            return data

        except Exception as e:
            print(f"加载失败: {e}")
            return pd.DataFrame()

    def load_stock_info(self, symbol: str) -> dict:
        """从Excel加载股票基本信息"""
        try:
            filepath = self.get_stock_path(symbol)
            if not filepath.exists():
                return {}

            info_df = pd.read_excel(filepath, sheet_name='基本信息')
            if not info_df.empty:
                return info_df.iloc[0].to_dict()
            return {}

        except Exception as e:
            print(f"加载信息失败: {e}")
            return {}

    def get_last_update(self, symbol: str) -> str:
        """获取最后更新时间"""
        try:
            filepath = self.get_stock_path(symbol)
            if not filepath.exists():
                return "未存储"

            log_df = pd.read_excel(filepath, sheet_name='更新记录')
            if not log_df.empty:
                return log_df.iloc[0]['更新时间']
            return "未知"

        except Exception:
            return "未知"

    def list_stocks(self) -> list:
        """列出所有已存储的股票"""
        stocks = []
        for filepath in self.db_dir.glob("*.xlsx"):
            symbol = filepath.stem
            info = self.load_stock_info(symbol)
            stocks.append({
                'symbol': symbol,
                'name': info.get('名称', '-'),
                'last_update': self.get_last_update(symbol),
                'data_count': info.get('数据条数', 0)
            })
        return sorted(stocks, key=lambda x: x['symbol'])

    def delete_stock(self, symbol: str) -> bool:
        """删除股票数据"""
        try:
            filepath = self.get_stock_path(symbol)
            if filepath.exists():
                filepath.unlink()
                print(f"已删除 {symbol} 数据")
                return True
            return False
        except Exception as e:
            print(f"删除失败: {e}")
            return False

    def update_stock(self, symbol: str, fetcher) -> bool:
        """
        更新股票数据（从网络拉取最新数据）

        Args:
            symbol: 股票代码
            fetcher: StockDataFetcher 实例
        """
        try:
            print(f"正在更新 {symbol}...")

            # 获取最新数据
            data = fetcher.get_stock_history(symbol)
            if data.empty:
                print(f"获取 {symbol} 数据失败")
                return False

            # 获取基本信息
            price_info = fetcher.get_current_price(symbol)
            info = {
                '代码': symbol,
                '名称': price_info.get('name', '-'),
                '最新价': price_info.get('price', 0),
                '涨跌幅': price_info.get('change_pct', 0),
                '更新时间': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

            # 保存
            return self.save_stock_data(symbol, data, info)

        except Exception as e:
            print(f"更新失败: {e}")
            return False

    def batch_update(self, symbols: list, fetcher) -> dict:
        """批量更新多个股票"""
        results = {'success': [], 'failed': []}

        for symbol in symbols:
            if self.update_stock(symbol, fetcher):
                results['success'].append(symbol)
            else:
                results['failed'].append(symbol)

        return results


class HotStocksManager:
    """热门股票管理"""

    # 热门股票列表（预设）
    HOT_STOCKS = [
        # 银行板块
        {'symbol': '000001', 'name': '平安银行', 'sector': '银行'},
        {'symbol': '600000', 'name': '浦发银行', 'sector': '银行'},
        {'symbol': '600036', 'name': '招商银行', 'sector': '银行'},
        {'symbol': '601166', 'name': '兴业银行', 'sector': '银行'},
        {'symbol': '601398', 'name': '工商银行', 'sector': '银行'},
        {'symbol': '601939', 'name': '建设银行', 'sector': '银行'},
        {'symbol': '601288', 'name': '农业银行', 'sector': '银行'},

        # 科技板块
        {'symbol': '000063', 'name': '中兴通讯', 'sector': '科技'},
        {'symbol': '002415', 'name': '海康威视', 'sector': '科技'},
        {'symbol': '300059', 'name': '东方财富', 'sector': '科技'},
        {'symbol': '300750', 'name': '宁德时代', 'sector': '新能源'},

        # 消费板块
        {'symbol': '600519', 'name': '贵州茅台', 'sector': '白酒'},
        {'symbol': '000858', 'name': '五粮液', 'sector': '白酒'},
        {'symbol': '000568', 'name': '泸州老窖', 'sector': '白酒'},
        {'symbol': '600887', 'name': '伊利股份', 'sector': '食品'},

        # 新能源
        {'symbol': '002594', 'name': '比亚迪', 'sector': '新能源'},
        {'symbol': '300124', 'name': '汇川技术', 'sector': '新能源'},

        # 医药
        {'symbol': '000661', 'name': '长春高新', 'sector': '医药'},
        {'symbol': '600276', 'name': '恒瑞医药', 'sector': '医药'},
        {'symbol': '300760', 'name': '迈瑞医疗', 'sector': '医疗'},

        # 地产
        {'symbol': '000002', 'name': '万科A', 'sector': '地产'},
        {'symbol': '000001', 'name': '平安银行', 'sector': '金融'},

        # 保险
        {'symbol': '601318', 'name': '中国平安', 'sector': '保险'},
        {'symbol': '601601', 'name': '中国太保', 'sector': '保险'},
        {'symbol': '601628', 'name': '中国人寿', 'sector': '保险'},
    ]

    # 热门板块
    HOT_SECTORS = [
        '银行', '白酒', '新能源', '科技', '医药', '保险', '地产', '食品'
    ]

    @classmethod
    def get_hot_stocks(cls, sector: str = None, limit: int = 20) -> list:
        """获取热门股票列表"""
        stocks = cls.HOT_STOCKS
        if sector:
            stocks = [s for s in stocks if s.get('sector') == sector]
        return stocks[:limit]

    @classmethod
    def get_by_sector(cls) -> dict:
        """按板块分组获取热门股票"""
        result = {}
        for stock in cls.HOT_STOCKS:
            sector = stock.get('sector', '其他')
            if sector not in result:
                result[sector] = []
            result[sector].append(stock)
        return result


# 全局数据库实例
db = StockDatabase()


if __name__ == "__main__":
    # 测试数据库功能
    from data_fetcher import StockDataFetcher

    fetcher = StockDataFetcher()
    database = StockDatabase()

    # 测试保存
    print("测试保存数据...")
    data = fetcher.get_stock_history("000001")
    if not data.empty:
        info = {
            '代码': '000001',
            '名称': '平安银行',
            '最新价': 10.5,
            '涨跌幅': 1.2
        }
        database.save_stock_data("000001", data, info)

    # 测试加载
    print("\n测试加载数据...")
    loaded = database.load_stock_data("000001")
    print(f"加载到 {len(loaded)} 条数据")

    # 测试列表
    print("\n已存储的股票:")
    stocks = database.list_stocks()
    for s in stocks:
        print(f"  {s['symbol']} - {s['name']} - {s['last_update']}")

    # 测试热门股票
    print("\n热门股票:")
    hot_stocks = HotStocksManager.get_hot_stocks()
    for s in hot_stocks[:10]:
        print(f"  {s['symbol']} - {s['name']} ({s['sector']})")
