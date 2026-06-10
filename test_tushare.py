"""
测试是否可以用 Tushare
"""

import sys
import io

# 修复 Windows 控制台编码问题
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

try:
    import tushare as ts
    print("Tushare 已安装")

    # 测试不需要 token 的接口
    print("\n测试获取股票列表...")
    df = ts.get_stock_basics()
    if not df.empty:
        print(f"成功！获取到 {len(df)} 只股票")
        print(df.head())
    else:
        print("返回空数据")

except ImportError:
    print("Tushare 未安装，运行: pip install tushare")
except Exception as e:
    print(f"失败: {e}")
