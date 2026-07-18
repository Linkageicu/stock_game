"""
股票数据存储模块
使用 MySQL 保存股票基本信息和历史行情
"""

import json
import os
from datetime import datetime

import pandas as pd
import pymysql
from pymysql.cursors import DictCursor


def _clean_value(value):
    """Convert pandas/numpy values into MySQL and JSON friendly values."""
    if pd.isna(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()
    if hasattr(value, "item"):
        return value.item()
    return value


class StockDatabase:
    """股票数据库 - 使用 MySQL 存储"""

    def __init__(self):
        self.host = os.getenv("MYSQL_HOST", "192.168.186.128")
        self.port = int(os.getenv("MYSQL_PORT", "3306"))
        self.user = os.getenv("MYSQL_USER", "root")
        self.password = os.getenv("MYSQL_PASSWORD", "root")
        self.database = os.getenv("MYSQL_DATABASE", "stock_game")
        self.charset = "utf8mb4"
        self._ensure_database()
        self._ensure_tables()
        print(f"MySQL数据库: {self.host}:{self.port}/{self.database}")

    def _connect(self, database="__default__"):
        kwargs = {
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "password": self.password,
            "charset": self.charset,
            "cursorclass": DictCursor,
            "autocommit": False,
        }
        if database == "__default__":
            kwargs["database"] = self.database
        elif database:
            kwargs["database"] = database
        return pymysql.connect(**kwargs)

    def _ensure_database(self):
        with self._connect(database=None) as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{self.database}` "
                    "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
            conn.commit()

    def _ensure_tables(self):
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS stock_info (
                        symbol VARCHAR(16) PRIMARY KEY,
                        name VARCHAR(128) NOT NULL DEFAULT '-',
                        sector VARCHAR(128) NOT NULL DEFAULT '-',
                        price DECIMAL(14,4) NULL,
                        change_pct DECIMAL(10,4) NULL,
                        info_json JSON NULL,
                        updated_at DATETIME NOT NULL,
                        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        KEY idx_stock_info_name (name)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                    COLLATE=utf8mb4_unicode_ci
                    """
                )
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS stock_history (
                        symbol VARCHAR(16) NOT NULL,
                        trade_date DATE NOT NULL,
                        open DECIMAL(14,4) NULL,
                        high DECIMAL(14,4) NULL,
                        low DECIMAL(14,4) NULL,
                        close DECIMAL(14,4) NULL,
                        volume BIGINT NULL,
                        amount DECIMAL(20,4) NULL,
                        amplitude DECIMAL(10,4) NULL,
                        change_pct DECIMAL(10,4) NULL,
                        change_amount DECIMAL(14,4) NULL,
                        turnover DECIMAL(10,4) NULL,
                        extra_json JSON NULL,
                        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (symbol, trade_date),
                        KEY idx_stock_history_date (trade_date)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                    COLLATE=utf8mb4_unicode_ci
                    """
                )
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS stock_updates (
                        symbol VARCHAR(16) PRIMARY KEY,
                        updated_at DATETIME NOT NULL,
                        data_count INT NOT NULL DEFAULT 0,
                        latest_date DATE NULL
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                    COLLATE=utf8mb4_unicode_ci
                    """
                )
            conn.commit()

    def save_stock_data(self, symbol: str, data: pd.DataFrame, info: dict = None) -> bool:
        """保存股票历史数据和基本信息到 MySQL"""
        try:
            now = datetime.now()
            info = info or {}
            name = info.get("名称") or info.get("name") or "-"
            sector = info.get("行业") or info.get("sector") or "-"
            price = _clean_value(info.get("最新价") or info.get("price"))
            change_pct = _clean_value(info.get("涨跌幅") or info.get("change_pct"))

            with self._connect() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO stock_info
                            (symbol, name, sector, price, change_pct, info_json, updated_at)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON DUPLICATE KEY UPDATE
                            name=VALUES(name),
                            sector=VALUES(sector),
                            price=VALUES(price),
                            change_pct=VALUES(change_pct),
                            info_json=VALUES(info_json),
                            updated_at=VALUES(updated_at)
                        """,
                        (
                            symbol,
                            name,
                            sector,
                            price,
                            change_pct,
                            json.dumps(info, ensure_ascii=False, default=str),
                            now,
                        ),
                    )

                    cursor.execute("DELETE FROM stock_history WHERE symbol=%s", (symbol,))
                    rows = []
                    if not data.empty:
                        for index, row in data.iterrows():
                            trade_date = pd.to_datetime(index).date()
                            extra = {
                                key: _clean_value(value)
                                for key, value in row.to_dict().items()
                                if key
                                not in {
                                    "open",
                                    "high",
                                    "low",
                                    "close",
                                    "volume",
                                    "amount",
                                    "amplitude",
                                    "change_pct",
                                    "change",
                                    "turnover",
                                }
                            }
                            rows.append(
                                (
                                    symbol,
                                    trade_date,
                                    _clean_value(row.get("open")),
                                    _clean_value(row.get("high")),
                                    _clean_value(row.get("low")),
                                    _clean_value(row.get("close")),
                                    _clean_value(row.get("volume")),
                                    _clean_value(row.get("amount")),
                                    _clean_value(row.get("amplitude")),
                                    _clean_value(row.get("change_pct")),
                                    _clean_value(row.get("change")),
                                    _clean_value(row.get("turnover")),
                                    json.dumps(extra, ensure_ascii=False, default=str) if extra else None,
                                )
                            )

                    if rows:
                        cursor.executemany(
                            """
                            INSERT INTO stock_history (
                                symbol, trade_date, open, high, low, close, volume,
                                amount, amplitude, change_pct, change_amount, turnover, extra_json
                            )
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """,
                            rows,
                        )

                    latest_date = data.index.max().date() if not data.empty else None
                    cursor.execute(
                        """
                        INSERT INTO stock_updates (symbol, updated_at, data_count, latest_date)
                        VALUES (%s, %s, %s, %s)
                        ON DUPLICATE KEY UPDATE
                            updated_at=VALUES(updated_at),
                            data_count=VALUES(data_count),
                            latest_date=VALUES(latest_date)
                        """,
                        (symbol, now, len(data), latest_date),
                    )
                conn.commit()

            print(f"已保存 {symbol} 数据到 MySQL")
            return True
        except Exception as e:
            print(f"保存失败: {e}")
            return False

    def load_stock_data(self, symbol: str) -> pd.DataFrame:
        """从 MySQL 加载股票历史数据"""
        try:
            with self._connect() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT trade_date, open, high, low, close, volume, amount,
                               amplitude, change_pct, change_amount, turnover
                        FROM stock_history
                        WHERE symbol=%s
                        ORDER BY trade_date
                        """,
                        (symbol,),
                    )
                    rows = cursor.fetchall()

            if not rows:
                return pd.DataFrame()

            data = pd.DataFrame(rows)
            data.rename(columns={"change_amount": "change"}, inplace=True)
            data["trade_date"] = pd.to_datetime(data["trade_date"])
            data.set_index("trade_date", inplace=True)
            data.index.name = "date"
            numeric_cols = [
                "open",
                "high",
                "low",
                "close",
                "volume",
                "amount",
                "amplitude",
                "change_pct",
                "change",
                "turnover",
            ]
            for col in numeric_cols:
                if col in data.columns:
                    data[col] = pd.to_numeric(data[col], errors="coerce")
            return data
        except Exception as e:
            print(f"加载失败: {e}")
            return pd.DataFrame()

    def load_stock_info(self, symbol: str) -> dict:
        """从 MySQL 加载股票基本信息"""
        try:
            with self._connect() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT * FROM stock_info WHERE symbol=%s", (symbol,))
                    row = cursor.fetchone()

            if not row:
                return {}

            info = json.loads(row["info_json"]) if row.get("info_json") else {}
            info.setdefault("代码", row["symbol"])
            info.setdefault("名称", row["name"])
            info.setdefault("行业", row["sector"])
            info.setdefault("最新价", float(row["price"]) if row["price"] is not None else 0)
            info.setdefault(
                "涨跌幅",
                float(row["change_pct"]) if row["change_pct"] is not None else 0,
            )
            return info
        except Exception as e:
            print(f"加载信息失败: {e}")
            return {}

    def get_last_update(self, symbol: str) -> str:
        """获取最后更新时间"""
        try:
            with self._connect() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "SELECT updated_at FROM stock_updates WHERE symbol=%s", (symbol,)
                    )
                    row = cursor.fetchone()
            return row["updated_at"].strftime("%Y-%m-%d %H:%M:%S") if row else "未存储"
        except Exception:
            return "未知"

    def list_stocks(self) -> list:
        """列出所有已存储的股票"""
        try:
            with self._connect() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT i.symbol, i.name, u.updated_at, u.data_count
                        FROM stock_info i
                        LEFT JOIN stock_updates u ON i.symbol = u.symbol
                        ORDER BY i.symbol
                        """
                    )
                    rows = cursor.fetchall()
            return [
                {
                    "symbol": row["symbol"],
                    "name": row["name"] or "-",
                    "last_update": row["updated_at"].strftime("%Y-%m-%d %H:%M:%S")
                    if row.get("updated_at")
                    else "未知",
                    "data_count": row.get("data_count") or 0,
                }
                for row in rows
            ]
        except Exception as e:
            print(f"列表加载失败: {e}")
            return []

    def delete_stock(self, symbol: str) -> bool:
        """删除股票数据"""
        try:
            with self._connect() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("DELETE FROM stock_history WHERE symbol=%s", (symbol,))
                    cursor.execute("DELETE FROM stock_updates WHERE symbol=%s", (symbol,))
                    cursor.execute("DELETE FROM stock_info WHERE symbol=%s", (symbol,))
                    deleted = cursor.rowcount > 0
                conn.commit()
            print(f"已删除 {symbol} 数据")
            return deleted
        except Exception as e:
            print(f"删除失败: {e}")
            return False

    def update_stock(self, symbol: str, fetcher) -> bool:
        """从数据源拉取最新数据并更新 MySQL"""
        try:
            print(f"正在更新 {symbol}...")
            data = fetcher.get_stock_history(symbol)
            if data.empty:
                print(f"获取 {symbol} 数据失败")
                return False

            price_info = fetcher.get_current_price(symbol)
            info = {
                "代码": symbol,
                "名称": price_info.get("name", "-"),
                "最新价": price_info.get("price", 0),
                "涨跌幅": price_info.get("change_pct", 0),
                "更新时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            return self.save_stock_data(symbol, data, info)
        except Exception as e:
            print(f"更新失败: {e}")
            return False

    def batch_update(self, symbols: list, fetcher) -> dict:
        """批量更新多个股票"""
        results = {"success": [], "failed": []}
        for symbol in symbols:
            if self.update_stock(symbol, fetcher):
                results["success"].append(symbol)
            else:
                results["failed"].append(symbol)
        return results


class HotStocksManager:
    """热门股票管理"""

    HOT_STOCKS = [
        {"symbol": "000001", "name": "平安银行", "sector": "银行"},
        {"symbol": "600000", "name": "浦发银行", "sector": "银行"},
        {"symbol": "600036", "name": "招商银行", "sector": "银行"},
        {"symbol": "601166", "name": "兴业银行", "sector": "银行"},
        {"symbol": "601398", "name": "工商银行", "sector": "银行"},
        {"symbol": "601939", "name": "建设银行", "sector": "银行"},
        {"symbol": "601288", "name": "农业银行", "sector": "银行"},
        {"symbol": "000063", "name": "中兴通讯", "sector": "科技"},
        {"symbol": "002415", "name": "海康威视", "sector": "科技"},
        {"symbol": "300059", "name": "东方财富", "sector": "科技"},
        {"symbol": "300750", "name": "宁德时代", "sector": "新能源"},
        {"symbol": "600519", "name": "贵州茅台", "sector": "白酒"},
        {"symbol": "000858", "name": "五粮液", "sector": "白酒"},
        {"symbol": "000568", "name": "泸州老窖", "sector": "白酒"},
        {"symbol": "600887", "name": "伊利股份", "sector": "食品"},
        {"symbol": "002594", "name": "比亚迪", "sector": "新能源"},
        {"symbol": "300124", "name": "汇川技术", "sector": "新能源"},
        {"symbol": "000661", "name": "长春高新", "sector": "医药"},
        {"symbol": "600276", "name": "恒瑞医药", "sector": "医药"},
        {"symbol": "300760", "name": "迈瑞医疗", "sector": "医疗"},
        {"symbol": "000002", "name": "万科A", "sector": "地产"},
        {"symbol": "000001", "name": "平安银行", "sector": "金融"},
        {"symbol": "601318", "name": "中国平安", "sector": "保险"},
        {"symbol": "601601", "name": "中国太保", "sector": "保险"},
        {"symbol": "601628", "name": "中国人寿", "sector": "保险"},
    ]

    HOT_SECTORS = ["银行", "白酒", "新能源", "科技", "医药", "保险", "地产", "食品"]

    @classmethod
    def get_hot_stocks(cls, sector: str = None, limit: int = 20) -> list:
        """获取热门股票列表"""
        stocks = cls.HOT_STOCKS
        if sector:
            stocks = [stock for stock in stocks if stock.get("sector") == sector]
        return stocks[:limit]

    @classmethod
    def get_by_sector(cls) -> dict:
        """按板块分组获取热门股票"""
        result = {}
        for stock in cls.HOT_STOCKS:
            sector = stock.get("sector", "其他")
            if sector not in result:
                result[sector] = []
            result[sector].append(stock)
        return result


if __name__ == "__main__":
    from data_fetcher_demo import StockDataFetcher

    fetcher = StockDataFetcher(demo_mode=True)
    database = StockDatabase()
    sample = fetcher.get_stock_history("000001")
    print(database.save_stock_data("000001", sample, {"代码": "000001", "名称": "平安银行"}))
    print(f"加载到 {len(database.load_stock_data('000001'))} 条数据")
