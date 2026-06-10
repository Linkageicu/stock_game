"""
测试数据接口是否正常
"""

import akshare as ak
import time


def test_interface():
    """测试各个接口"""
    print("="*60)
    print("测试 akshare 数据接口")
    print("="*60)

    success_count = 0

    # 测试1: 东方财富实时行情
    print("\n[测试1] 东方财富实时行情接口...")
    try:
        time.sleep(1)
        df = ak.stock_zh_a_spot_em()
        if not df.empty:
            print(f"✓ 成功！获取到 {len(df)} 只股票")
            print(f"  示例: {df[['代码', '名称', '最新价', '涨跌幅']].head(2).to_string(index=False)}")
            success_count += 1
        else:
            print("✗ 返回空数据")
    except Exception as e:
        print(f"✗ 失败: {str(e)[:80]}")

    # 测试2: 上证实时行情
    print("\n[测试2] 上证实时行情接口...")
    try:
        time.sleep(1)
        df = ak.stock_sh_a_spot_em()
        if not df.empty:
            print(f"✓ 成功！获取到 {len(df)} 只股票")
            success_count += 1
        else:
            print("✗ 返回空数据")
    except Exception as e:
        print(f"✗ 失败: {str(e)[:80]}")

    # 测试3: 深证实时行情
    print("\n[测试3] 深证实时行情接口...")
    try:
        time.sleep(1)
        df = ak.stock_sz_a_spot_em()
        if not df.empty:
            print(f"✓ 成功！获取到 {len(df)} 只股票")
            success_count += 1
        else:
            print("✗ 返回空数据")
    except Exception as e:
        print(f"✗ 失败: {str(e)[:80]}")

    # 测试4: 历史数据
    print("\n[测试4] 历史数据接口...")
    try:
        time.sleep(1)
        df = ak.stock_zh_a_hist(symbol="000001", period="daily", start_date="20241001", end_date="20241201")
        if not df.empty:
            print(f"✓ 成功！获取到 {len(df)} 条数据")
            print(f"  最新: {df['日期'].iloc[-1]} 收盘:{df['收盘'].iloc[-1]}")
            success_count += 1
        else:
            print("✗ 返回空数据")
    except Exception as e:
        print(f"✗ 失败: {str(e)[:80]}")

    # 测试5: 指数数据
    print("\n[测试5] 指数数据接口...")
    try:
        time.sleep(1)
        df = ak.stock_zh_index_daily(symbol="sh000001")
        if not df.empty:
            print(f"✓ 成功！上证指数最新: {df['close'].iloc[-1]:.2f}")
            success_count += 1
        else:
            print("✗ 返回空数据")
    except Exception as e:
        print(f"✗ 失败: {str(e)[:80]}")

    print("\n" + "="*60)
    print(f"测试完成！成功: {success_count}/5")
    print("="*60)

    if success_count == 0:
        print("\n⚠️ 所有接口均失败，可能原因:")
        print("  1. 网络连接问题 - 请检查网络")
        print("  2. 防火墙/代理问题 - 尝试关闭代理")
        print("  3. 数据源维护中 - 请稍后重试")
        print("  4. Python 版本问题 - 当前使用 Python 3.13")
        print("\n建议:")
        print("  - 稍等几分钟后重试")
        print("  - 检查是否能访问浏览器访问东方财富网")
    elif success_count < 5:
        print("\n✓ 部分接口可用，系统将使用可用接口")
    else:
        print("\n✓ 所有接口正常！")


if __name__ == "__main__":
    test_interface()
