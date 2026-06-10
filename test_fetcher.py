"""测试改进的数据获取器"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from data_fetcher import StockDataFetcher

print("="*60)
print("测试改进后的数据获取器")
print("="*60)

fetcher = StockDataFetcher(use_cache=True)

# 测试获取股票列表
print("\n[测试] 获取股票列表...")
try:
    df = fetcher.get_stock_list()
    if not df.empty:
        print(f"成功! 获取到 {len(df)} 只股票")
        print(df.head(3))
    else:
        print("返回空数据")
except Exception as e:
    print(f"失败: {e}")

print("\n测试完成")
