"""
配置文件
根据文档中的策略参数设置
"""

# ==================== 账户配置 ====================
TOTAL_CAPITAL = 10000        # 总本金(元)
AVAILABLE_RATIO = 0.7        # 可用资金比例(70%)
RESERVE_RATIO = 0.3          # 备用金比例(30%)
POSITION_LIMIT = 4000        # 单只股票最大仓位(元)
MAX_POSITIONS = 3            # 最大持仓数量
DAILY_LOSS_LIMIT = 300       # 单日最大亏损限制(元)

# ==================== 交易策略配置 ====================
# 止盈止损
TAKE_PROFIT_MIN = 0.04       # 最低止盈(4%)
TAKE_PROFIT_MAX = 0.06       # 最高止盈(6%)
STOP_LOSS_MIN = 0.03         # 最低止损(3%)
STOP_LOSS_MAX = 0.05         # 最高止损(5%)

# 选股标准
MIN_PRICE = 5                # 最低股价(元)
MAX_PRICE = 15               # 最高股价(元)
EXCLUDE_ST = True            # 排除ST股票
EXCLUDE_HIGH_RISE = True     # 排除涨停股(>9.5%)

# 交易时机
SKIP_FIRST_30MIN = True      # 开盘30分钟不操作
BUY_AFTERNOON = True         # 下午14点左右低吸

# ==================== 数据配置 ====================
# 回测参数
DEFAULT_BACKTEST_DAYS = 365 * 3    # 默认回测3年
SIMULATION_MONTHS = 36             # 模拟月数

# 数据更新间隔(秒) - 避免频繁请求
DATA_FETCH_INTERVAL = 60

# ==================== 输出配置 ====================
SAVE_RESULTS = True          # 是否保存回测结果
OUTPUT_DIR = "./results"     # 结果输出目录
