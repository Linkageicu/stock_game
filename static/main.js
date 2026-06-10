// 股票策略分析系统 - 通用JS文件

// 通用工具函数
const Utils = {
    // 格式化数字
    formatNumber(num, decimals = 2) {
        if (num === null || num === undefined) return '-';
        return num.toFixed(decimals);
    },

    // 格式化金额
    formatMoney(num) {
        if (Math.abs(num) >= 10000) {
            return (num / 10000).toFixed(2) + '万';
        }
        return num.toFixed(2);
    },

    // 格式化百分比
    formatPercent(num, decimals = 2) {
        if (num === null || num === undefined) return '-';
        const prefix = num >= 0 ? '+' : '';
        return prefix + num.toFixed(decimals) + '%';
    },

    // 获取颜色类名
    getColorClass(value, type = 'percent') {
        if (value > 0) return type === 'percent' ? 'up' : 'positive';
        if (value < 0) return type === 'percent' ? 'down' : 'negative';
        return 'neutral';
    },

    // 格式化日期
    formatDate(dateStr) {
        if (!dateStr) return '-';
        // YYYYMMDD -> YYYY-MM-DD
        if (dateStr.length === 8) {
            return dateStr.substring(0, 4) + '-' +
                   dateStr.substring(4, 6) + '-' +
                   dateStr.substring(6, 8);
        }
        return dateStr;
    }
};

// API 请求封装
const API = {
    baseUrl: '',

    async get(url, params = {}) {
        const query = new URLSearchParams(params).toString();
        const fullUrl = query ? `${this.baseUrl}${url}?${query}` : `${this.baseUrl}${url}`;

        try {
            const response = await fetch(fullUrl);
            return await response.json();
        } catch (error) {
            console.error('API请求失败:', error);
            return { error: '网络请求失败' };
        }
    },

    // 获取股票价格
    async getStockPrice(symbol) {
        return await this.get('/api/stock_price', { symbol });
    },

    // 获取历史数据
    async getStockHistory(symbol, days = 90) {
        return await this.get('/api/stock_history', { symbol, days });
    },

    // 运行回测
    async runBacktest(symbol) {
        return await this.get('/api/run_backtest', { symbol });
    },

    // 月度模拟
    async monthlySimulation(symbol, months = 36) {
        return await this.get('/api/monthly_simulation', { symbol, months });
    },

    // 搜索股票
    async searchStock(keyword) {
        return await this.get('/api/search_stock', { keyword });
    }
};

// ECharts 通用配置
const ChartConfig = {
    // 颜色配置
    colors: {
        up: '#00ff88',
        down: '#ff4757',
        neutral: '#00d4ff',
        warning: '#ffa502'
    },

    // 通用网格配置
    grid: {
        top: 20,
        right: 20,
        bottom: 30,
        left: 60
    },

    // 通用坐标轴配置
    axis: {
        lineStyle: { color: '#555' },
        labelStyle: { color: '#888' },
        splitLineStyle: { color: 'rgba(255,255,255,0.05)' }
    }
};

// 页面加载完成后执行
document.addEventListener('DOMContentLoaded', function() {
    console.log('股票策略分析系统已加载');
});
