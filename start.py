"""
股票策略分析系统 - 启动脚本
"""

import os
import sys


def main():
    print("="*60)
    print("   股票策略分析系统")
    print("="*60)
    print()
    print("请选择运行模式:")
    print("  1. 演示模式 (模拟数据，无需网络)")
    print("  2. 真实数据模式 (需要网络连接)")
    print()

    choice = input("请输入选择 (1/2，默认1): ").strip() or "1"

    if choice == "2":
        print()
        print("正在启动真实数据模式...")
        print("注意: 需要稳定的网络连接")
        os.environ['DEMO_MODE'] = 'false'

        # 先测试网络连接
        try:
            from data_fetcher import StockDataFetcher
            test_fetcher = StockDataFetcher()
            print("测试网络连接...")
            df = test_fetcher.get_stock_list()
            if df.empty:
                print("警告: 无法获取数据，请检查网络连接")
                input("按回车继续使用演示模式...")
                os.environ['DEMO_MODE'] = 'true'
                from data_fetcher_demo import StockDataFetcher as DemoFetcher
                StockDataFetcher = DemoFetcher
        except Exception as e:
            print(f"错误: {e}")
            input("按回车切换到演示模式...")
            os.environ['DEMO_MODE'] = 'true'
            from data_fetcher_demo import StockDataFetcher as DemoFetcher
            StockDataFetcher = DemoFetcher
    else:
        print()
        print("正在启动演示模式...")
        os.environ['DEMO_MODE'] = 'true'
        from data_fetcher_demo import StockDataFetcher

    # 导入并启动 Flask 应用
    from app import app
    print()
    print("="*60)
    print("服务启动成功!")
    print("请在浏览器中打开: http://127.0.0.1:5000")
    print("按 Ctrl+C 停止服务")
    print("="*60)
    print()

    app.run(debug=True, host='0.0.0.0', port=5000)


if __name__ == '__main__':
    main()
