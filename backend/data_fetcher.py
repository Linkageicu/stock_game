"""
股票数据获取模块 - 改进版
根据 https://blog.csdn.net/gitblog_00248/article/details/160138210 的技巧优化
"""

import akshare as ak
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional, List
import time
import random
import os


class StockDataFetcher:
    """股票数据获取器 - 改进版"""

    def __init__(self, use_cache=True):
        self.use_cache = use_cache
        self.cache_dir = './cache'
        if use_cache:
            os.makedirs(self.cache_dir, exist_ok=True)

        # 根据文章建议的参数
        self.max_retries = 5  # 增加重试次数
        self.base_delay = 2   # 基础延迟
        self.request_delay = 3  # 请求间隔

    def _exponential_backoff_wait(self, attempt):
        """指数退避策略 - 文章推荐方法"""
        wait_time = (2 ** attempt) + random.uniform(0, 1)
        print(f"第{attempt + 1}次重试，等待{wait_time:.1f}秒...")
        time.sleep(wait_time)

    def _robust_fetch(self, fetch_func, *args, **kwargs):
        """增强型数据获取函数 - 文章推荐方法"""
        last_error = None

        for attempt in range(self.max_retries):
            try:
                result = fetch_func(*args, **kwargs)

                if result is not None and not result.empty:
                    return result
                else:
                    print(f"返回空数据，尝试重试...")

            except Exception as e:
                last_error = e
                print(f"请求失败: {str(e)[:80]}")

                # 最后一次不再等待
                if attempt < self.max_retries - 1:
                    self._exponential_backoff_wait(attempt)

        # 所有重试都失败
        raise last_error if last_error else Exception("获取数据失败")

    def get_stock_list(self) -> pd.DataFrame:
        """获取 A 股股票列表"""
        # 检查缓存
        if self.use_cache:
            cached = self._load_cache('stock_list')
            if cached is not None:
                print("使用缓存的股票列表")
                return cached

        print("正在获取股票列表...")
        try:
            df = self._robust_fetch(ak.stock_zh_a_spot_em)
            print(f"✓ 获取到 {len(df)} 只股票")

            # 保存缓存
            if self.use_cache:
                self._save_cache('stock_list', df, expire_hours=1)

            return df

        except Exception as e:
            print(f"获取股票列表失败: {e}")
            return pd.DataFrame()

    def get_stock_history(self, symbol: str, period: str = "daily",
                         start_date: Optional[str] = None,
                         end_date: Optional[str] = None) -> pd.DataFrame:
        """
        获取单只股票历史数据 - 使用文章推荐方法
        """
        if not end_date:
            end_date = datetime.now().strftime("%Y%m%d")
        if not start_date:
            start_date = (datetime.now() - timedelta(days=365*3)).strftime("%Y%m%d")

        # 检查缓存
        cache_key = f'hist_{symbol}_{start_date}_{end_date}'
        if self.use_cache:
            cached = self._load_cache(cache_key)
            if cached is not None:
                print(f"使用缓存的 {symbol} 历史数据")
                return cached

        print(f"正在获取 {symbol} 历史数据...")

        try:
            # 文章推荐的参数设置
            df = self._robust_fetch(
                ak.stock_zh_a_hist,
                symbol=symbol,
                period=period,
                start_date=start_date,
                end_date=end_date,
                adjust="qfq"  # 前复权
            )

            if df.empty:
                print(f"股票 {symbol} 无数据")
                return pd.DataFrame()

            # 标准化列名
            df = self._format_history_data(df)

            # 保存缓存
            if self.use_cache:
                self._save_cache(cache_key, df, expire_hours=24)

            return df

        except Exception as e:
            print(f"获取 {symbol} 历史数据失败: {e}")
            return pd.DataFrame()

    def _format_history_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """格式化历史数据"""
        col_mapping = {
            '日期': 'date', '开盘': 'open', '最高': 'high', '最低': 'low',
            '收盘': 'close', '成交量': 'volume', '成交额': 'amount',
            '振幅': 'amplitude', '涨跌幅': 'change_pct', '涨跌额': 'change', '换手率': 'turnover'
        }

        # 只重命名存在的列
        for old_col, new_col in col_mapping.items():
            if old_col in df.columns:
                df.rename(columns={old_col: new_col}, inplace=True)

        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)

        # 确保数值类型
        numeric_cols = ['open', 'high', 'low', 'close', 'volume']
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')

        return df

    def get_current_price(self, symbol: str) -> dict:
        """获取股票实时行情"""
        # 先检查股票列表缓存
        stock_list = self.get_stock_list()
        if stock_list.empty:
            return {}

        stock = stock_list[stock_list['代码'] == symbol]
        if stock.empty:
            return {}

        row = stock.iloc[0]
        return {
            'symbol': symbol,
            'name': str(row.get('名称', '-')),
            'price': float(row.get('最新价', 0)),
            'change_pct': float(row.get('涨跌幅', 0)),
            'volume': float(row.get('成交量', 0)),
            'amount': float(row.get('成交额', 0)),
            'high': float(row.get('最高', 0)),
            'low': float(row.get('最低', 0)),
            'open': float(row.get('今开', 0)),
            'update_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

    def batch_fetch_stocks(self, symbols: List[str], delay: int = 3) -> dict:
        """
        批量获取多只股票数据 - 文章推荐方法
        使用指数退避 + 随机延迟避免被封
        """
        print(f"批量获取 {len(symbols)} 只股票数据...")

        results = {}

        for i, symbol in enumerate(symbols):
            print(f"[{i+1}/{len(symbols)}] 获取 {symbol}...")

            try:
                data = self.get_stock_history(symbol)
                results[symbol] = data

                # 控制请求频率 - 文章建议2-5秒
                if i < len(symbols) - 1:
                    actual_delay = delay + random.uniform(0, 2)
                    print(f"等待 {actual_delay:.1f} 秒...")
                    time.sleep(actual_delay)

            except Exception as e:
                print(f"获取 {symbol} 失败: {e}")
                results[symbol] = None

        success_count = sum(1 for v in results.values() if v is not None and not v.empty)
        print(f"批量获取完成: {success_count}/{len(symbols)} 成功")

        return results

    def get_stock_by_price_range(self, min_price: float = 5, max_price: float = 15) -> List[dict]:
        """获取指定价格区间的股票"""
        df = self.get_stock_list()
        if df.empty:
            return []

        df['最新价'] = pd.to_numeric(df['最新价'], errors='coerce')
        df['涨跌幅'] = pd.to_numeric(df['涨跌幅'], errors='coerce')

        df = df[(df['最新价'] >= min_price) & (df['最新价'] <= max_price)]
        df = df[df['涨跌幅'] < 9.5]  # 排除涨停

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

        print(f"找到 {len(result)} 只 {min_price}-{max_price} 元区间的股票")
        return result

    def _load_cache(self, key: str):
        """从缓存加载数据"""
        if not self.use_cache:
            return None

        import pickle
        from pathlib import Path

        cache_file = Path(self.cache_dir) / f"{key}.pkl"

        if cache_file.exists():
            try:
                # 检查缓存是否过期
                file_time = datetime.fromtimestamp(cache_file.stat().st_mtime)
                cache_age_hours = (datetime.now() - file_time).total_seconds() / 3600

                # 日线数据缓存24小时，实时数据缓存1小时
                if 'hist_' in key and cache_age_hours < 24:
                    with open(cache_file, 'rb') as f:
                        return pickle.load(f)
                elif 'stock_list' in key and cache_age_hours < 1:
                    with open(cache_file, 'rb') as f:
                        return pickle.load(f)

            except Exception as e:
                print(f"读取缓存失败: {e}")

        return None

    def _save_cache(self, key: str, data, expire_hours=24):
        """保存数据到缓存"""
        if not self.use_cache:
            return

        import pickle
        from pathlib import Path

        cache_file = Path(self.cache_dir) / f"{key}.pkl"

        try:
            with open(cache_file, 'wb') as f:
                pickle.dump(data, f)
            print(f"已缓存数据: {key}")
        except Exception as e:
            print(f"保存缓存失败: {e}")

    def clear_cache(self, older_than_hours=24):
        """清理过期缓存"""
        from pathlib import Path

        cache_dir = Path(self.cache_dir)
        if not cache_dir.exists():
            return

        now = datetime.now()
        deleted = 0

        for cache_file in cache_dir.glob("*.pkl"):
            file_time = datetime.fromtimestamp(cache_file.stat().st_mtime)
            age_hours = (now - file_time).total_seconds() / 3600

            if age_hours > older_than_hours:
                cache_file.unlink()
                deleted += 1

        print(f"清理了 {deleted} 个过期缓存文件")


if __name__ == "__main__":
    print("="*60)
    print("测试改进后的数据获取器")
    print("="*60)

    fetcher = StockDataFetcher(use_cache=True)

    # 测试1: 获取股票列表
    print("\n[测试1] 获取股票列表...")
    stocks = fetcher.get_stock_list()
    if not stocks.empty:
        print(f"成功！获取到 {len(stocks)} 只股票")
    else:
        print("失败")

    # 测试2: 获取单只股票历史
    print("\n[测试2] 获取历史数据...")
    history = fetcher.get_stock_history("000001", start_date="20241001", end_date="20241201")
    if not history.empty:
        print(f"成功！获取到 {len(history)} 条数据")
    else:
        print("失败")

    # 测试3: 批量获取
    print("\n[测试3] 批量获取...")
    test_symbols = ["000001", "000002", "600000"]
    results = fetcher.batch_fetch_stocks(test_symbols, delay=2)

    success = sum(1 for v in results.values() if v is not None and not v.empty)
    print(f"批量获取结果: {success}/{len(test_symbols)} 成功")
