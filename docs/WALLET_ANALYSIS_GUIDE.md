# 钱包分析功能完整指南

## 📖 目录

1. [功能概述](#功能概述)
2. [快速开始](#快速开始)
3. [API 配置](#api-配置)
4. [工作原理](#工作原理)
5. [结果解读](#结果解读)
6. [常见问题](#常见问题)
7. [技术细节](#技术细节)

---

## 功能概述

### 核心功能

Telegram Bot 支持**完整的钱包地址分析**功能：

- ✅ **自动检测代币** - 支持 10,000+ 种加密货币
- ✅ **全量持仓查询** - 通过三层 API 回退机制获取完整持仓
- ✅ **智能优化** - 多时间窗口稳定性评分系统
- ✅ **可视化图表** - 有效前沿、资产配置、相关性矩阵
- ✅ **风险提示** - 仓位集中度警告、市场状态检测

### 支持的区块链

- Ethereum (ETH)
- Binance Smart Chain (BSC)
- Polygon (MATIC)
- Arbitrum
- Optimism
- Avalanche
- 更多 EVM 兼容链...

---

## 快速开始

### 1. 基本用法

```
/wallet <钱包地址> <区块链网络>
```

**示例**：
```
/wallet 0x396343362be2A4dA1cE0C1C210945346fb82Aa49 ethereum
/wallet 0xYourAddress bsc
/wallet 0xYourAddress polygon
```

### 2. 查看分析结果

Bot 会返回：
- 📊 当前持仓详情
- 💰 总资产价值
- 🎯 优化建议（最大夏普组合、最小波动组合）
- ⚠️ 风险提示（如果仓位过度集中）

### 3. 交互式按钮

分析完成后，你可以点击按钮查看：
- 📈 **有效前沿** - 风险收益曲线
- 🥧 **资产配置** - 饼图展示
- 📉 **风险分析** - VaR、CVaR、最大回撤
- 🔗 **相关性矩阵** - 资产间相关性

---

## API 配置

### 三层 API 回退机制

系统按以下顺序尝试获取钱包数据：

#### 1️⃣ DeBank API（免费，无需配置）

**优点**：
- ✅ 完全免费
- ✅ 无需 API Key
- ✅ 支持主流链

**限制**：
- ⚠️ 可能缺少小市值代币
- ⚠️ 某些新链不支持

**配置**：无需配置，开箱即用

---

#### 2️⃣ Covalent API（推荐，需要配置）

**优点**：
- ✅ 最完整的持仓数据
- ✅ 支持 150+ 条链
- ✅ 包含 NFT 和 DeFi 头寸

**配置步骤**：

1. 注册账号：https://www.covalenthq.com/
2. 获取 API Key
3. 编辑 `.env` 文件：
   ```env
   COVALENT_API_KEY=your_api_key_here
   ```

**免费额度**：每月 100,000 次请求

---

#### 3️⃣ Etherscan API（备用）

**优点**：
- ✅ ERC-20 代币数据准确
- ✅ 实时性强

**限制**：
- ⚠️ 只支持 Ethereum
- ⚠️ 需要分别查询每个代币

**配置步骤**：

1. 注册账号：https://etherscan.io/apis
2. 获取 API Key
3. 编辑 `.env` 文件：
   ```env
   ETHERSCAN_API_KEY=your_api_key_here
   ```

**免费额度**：每秒 5 次请求

---

### API 优先级

```
DeBank (免费) → Covalent (完整) → Etherscan (备用)
```

系统会自动尝试，直到获取到数据为止。

---

## 工作原理

### 数据获取流程

```mermaid
graph TD
    A[用户输入钱包地址] --> B{尝试 DeBank API}
    B -->|成功| C[解析持仓数据]
    B -->|失败| D{尝试 Covalent API}
    D -->|成功| C
    D -->|失败| E{尝试 Etherscan API}
    E -->|成功| C
    E -->|失败| F[返回错误]
    C --> G[自动检测代币 ID]
    G --> H[获取历史价格数据]
    H --> I[多窗口对比优化]
    I --> J[生成分析报告]
```

### 代币自动检测

系统使用 **CoinGecko API** 自动检测代币：

1. **预定义映射** - 68 种常见代币（BTC、ETH、USDT 等）
2. **智能搜索** - 通过 CoinGecko Search API 查找未知代币
3. **模糊匹配** - 支持代币名称、符号、合约地址搜索

**示例**：
```
STRK → starknet (自动检测)
LOVE → love-2 (自动检测)
WETH → weth (自动检测)
```

### 多窗口稳定性评分

系统测试 **6 个时间窗口**，选择最稳健的结果：

| 窗口 | 天数 | 评分因素 |
|------|------|---------|
| 1 Day | 1 | 数据太少，通常跳过 |
| 1 Week | 7 | 超短期，高波动 |
| 1 Month | 30 | 短期趋势 |
| 3 Months | 90 | ⭐ 中期平衡 |
| 6 Months | 180 | 中长期视角 |
| 1 Year | 365 | 长期跨周期 |

**评分标准**：
- 时间窗口长度（40 分）- 数据越多越可靠
- 夏普比率质量（30 分）- 风险调整后收益
- 波动率惩罚（-30 分）- 过高波动扣分
- 资产集中度惩罚（-25 分）- 缺乏分散化扣分

**最终选择**：总分最高的窗口

---

## 结果解读

### 1. 当前持仓

```
💼 钱包持仓分析

ETH:  $5,038 (98.9%) ⚠️
USDT: $51   (1.0%)
STRK: $4.8  (0.1%)

总资产: $5,093.80
```

**解读**：
- ⚠️ **仓位集中度警告** - ETH 占比 98.9%，存在单一资产风险
- 如果 ETH 下跌 20%，资产将缩水 ~$1,000

---

### 2. 优化结果

#### 最小波动率组合

```
USDT: 99.8%
收益率: -2.8%
波动率: 0.3%
夏普比率: -16.00
```

**解读**：
- 目标：**让资产波动最小**
- USDT 是稳定币，几乎不波动
- 但收益也很低（甚至为负）
- 适合极端风险厌恶者

---

#### 最大夏普组合 ⭐

```
ETH:  69.5%
STRK: 30.5%

收益率: 183.29%
波动率: 50.94%
夏普比率: 3.56 ✅
```

**解读**：
- 夏普比率 3.56 = **极优秀**（>3.0 属于顶级水平）
- 但这是基于历史数据的回测结果
- 属于**激进型配置**（波动率 50%+）

---

### 3. 夏普比率参考

| 夏普比率 | 评价 | 说明 |
|---------|------|------|
| > 3.0 | 🌟🌟🌟🌟🌟 极优秀 | 顶级对冲基金水平 |
| 2.0 - 3.0 | 🌟🌟🌟🌟 优秀 | 专业投资者水平 |
| 1.0 - 2.0 | 🌟🌟🌟 良好 | 普通基金水平 |
| 0.5 - 1.0 | 🌟🌟 一般 | 勉强可接受 |
| 0.0 - 0.5 | 🌟 较差 | 风险调整收益低 |
| < 0.0 | ❌ 亏损 | 整体亏钱 |

---

### 4. 实用配置建议

考虑到你的交易风格（合约、HYPE、Polymarket），推荐：

**平衡型配置**（推荐）：
```
ETH:  70%   ← 核心持仓
USDT: 20%   ← 现金储备（抄底、合约保证金）
STRK: 10%   ← 高风险敞口
```

**优势**：
- ✅ 降低单一资产风险
- ✅ 保留流动性
- ✅ 保持灵活性

---

## 常见问题

### Q1: 为什么有些代币没有显示？

**原因**：
1. DeBank API 可能不包含小市值代币
2. 代币太新，CoinGecko 尚未收录
3. 非标准 ERC-20 代币

**解决方案**：
- 配置 Covalent API（最完整）
- 等待代币被 CoinGecko 收录

---

### Q2: 为什么优化结果是 100% 单一资产？

**原因**：
1. **熊市周期** - 所有资产都亏损，优化器选择"亏得最少"的
2. **时间窗口太短** - 短期暴涨导致某个资产表现突出
3. **数据质量问题** - 时间戳未对齐或样本量不足

**解决方案**：
- ✅ 系统已实现多窗口稳定性评分，自动避免这种情况
- 检查日志中的稳定性评分详情
- 考虑使用更长的时间窗口

---

### Q3: 夏普比率为负数是什么意思？

**含义**：整个样本期间，投资组合整体亏损。

**示例**：
```
过去 365 天：
  ETH:  -15%
  STRK: -45%
  USDT: +0.5%

优化结果：
  ETH: 100% （亏得最少）
  Sharpe: -0.37
```

**解读**：
- 这不是模型错误，而是**市场现实**
- 优化器找到了"亏得最少"的方案
- 反映了熊市周期的真实情况

---

### Q4: 为什么相关性矩阵显示 0.00？

**原因**：
1. **数据窗口太短** - 7 天或更短的数据容易产生噪音
2. **时间戳未对齐** - 不同代币的价格时间点不一致

**解决方案**：
- ✅ 系统已修复：重采样到日级别，确保时间戳对齐
- ✅ 使用 inner join，只保留完整数据
- ✅ 添加数据质量检查，警告样本量不足

---

### Q5: 如何获得更准确的分析？

**最佳实践**：

1. **配置 Covalent API** - 获取最完整的持仓数据
2. **选择合适的区块链** - 确保地址和链匹配
3. **理解模型局限性** - 只看历史，不预测未来
4. **结合基本面分析** - 不要盲目跟随优化结果
5. **定期重新平衡** - 市场变化后重新运行分析

---

## 技术细节

### 数据质量保障

#### 1. 时间戳对齐

```python
# Resample to daily frequency to ensure alignment
df = df[['price']].resample('D').mean()

# Use inner join to keep only complete data
prices_df = prices_df.join(df, how='inner')
```

**效果**：所有资产使用相同的日期索引，消除错位。

---

#### 2. 数据质量检查

```python
if len(prices_df) < 7:
    logger.warning(f"⚠️ Only {len(prices_df)} days of aligned data")
    logger.warning("Consider using a longer time window")
```

**效果**：自动警告样本量不足的情况。

---

#### 3. 缺失值处理

```python
# Forward fill missing values
prices_df.ffill(inplace=True)
prices_df.dropna(inplace=True)
```

**效果**：确保数据完整性。

---

### API 速率限制处理

系统实现了**智能重试机制**：

```python
def _make_request_with_retry(url, params, max_retries=3):
    for attempt in range(max_retries):
        try:
            # Rate limiting delay
            if attempt > 0:
                delay = 1 * (2 ** attempt)  # 指数退避
                time.sleep(delay)
            
            response = requests.get(url, params=params)
            
            # Handle 429 Too Many Requests
            if response.status_code == 429:
                retry_after = int(response.headers.get('Retry-After', 1))
                time.sleep(retry_after)
                continue
            
            return response
        except Exception as e:
            if attempt < max_retries - 1:
                continue
            raise
```

**特性**：
- ✅ 速率限制（1 秒间隔）
- ✅ 自动重试（最多 3 次）
- ✅ 指数退避（2s, 4s, 8s...）
- ✅ 尊重 Retry-After 头

---

### Telegram Bot 超时配置

钱包分析可能耗时 30-50 秒，系统已配置：

```python
from telegram.request import HTTPXRequest

request = HTTPXRequest(
    connection_pool_size=8,
    connect_timeout=30.0,
    read_timeout=60.0,  # 增加到 60 秒
    write_timeout=30.0,
    pool_timeout=30.0
)

application = Application.builder().token(token).request(request).build()
```

**效果**：避免因超时导致的连接中断。

---

### 按钮交互优化

点击按钮查看图表时，系统会：

1. 显示"正在生成..."提示
2. 生成图表
3. **删除提示消息**
4. 发送清晰的图片

**代码**：
```python
await query.edit_message_text("Generating chart...")
chart_img = generate_chart()
await query.message.delete()  # 删除加载提示
await context.bot.send_photo(chat_id=..., photo=chart_img)
```

**效果**：不会看到"消息被撤回"的现象，体验更流畅。

---

## 相关文件

### 核心代码

- [src/bot.py](../src/bot.py) - Telegram Bot 主逻辑
- [src/services/data_fetcher.py](../src/services/data_fetcher.py) - 数据获取服务
- [src/services/optimizer.py](../src/services/optimizer.py) - 投资组合优化器
- [src/services/visualizer.py](../src/services/visualizer.py) - 图表可视化

### 配置文件

- [src/config/constants.py](../src/config/constants.py) - 常量配置
- [src/config/settings.py](../src/config/settings.py) - 环境设置
- [.env.example](../.env.example) - 环境变量模板

### 文档

- [STABILITY_OPTIMIZATION.md](./STABILITY_OPTIMIZATION.md) - 稳定性评分系统详解
- [MULTI_WINDOW_COMPARISON.md](./MULTI_WINDOW_COMPARISON.md) - 多窗口对比功能
- [PORTFOLIO_INTERPRETATION.md](./PORTFOLIO_INTERPRETATION.md) - 投资组合解读指南
- [DATA_QUALITY_FIX.md](./DATA_QUALITY_FIX.md) - 数据质量修复说明
- [BUTTON_INTERACTION_FIX.md](./BUTTON_INTERACTION_FIX.md) - 按钮交互优化

---

## 总结

### 核心价值

这个机器人最有价值的地方不是告诉你"买什么"，而是：

1. ✅ **揭示仓位集中度风险**
   - 你 98.9% 的资金在 ETH 上
   - ETH 跌 20% = 损失 $1,000

2. ✅ **量化风险调整后收益**
   - 夏普比率 3.56 确实很优秀
   - 但要理解这是基于历史的

3. ✅ **提供分散化参考**
   - 从 100% ETH → 70% ETH + 20% USDT + 10% STRK
   - 显著降低单一资产风险

4. ✅ **教育价值**
   - 理解夏普比率
   - 理解相关性
   - 理解有效前沿

---

### 下一步行动

1. **配置 Covalent API**（可选，但推荐）
   - 获取更完整的持仓数据
   - 支持更多区块链

2. **运行钱包分析**
   ```
   /wallet 0xYourAddress ethereum
   ```

3. **阅读详细文档**
   - [STABILITY_OPTIMIZATION.md](./STABILITY_OPTIMIZATION.md) - 了解如何选择稳健的时间窗口
   - [PORTFOLIO_INTERPRETATION.md](./PORTFOLIO_INTERPRETATION.md) - 学习如何解读结果

4. **结合自己的判断**
   - 优化结果仅供参考
   - 结合市场趋势和基本面分析
   - 不要盲目跟随算法建议

---

**祝投资顺利！** 🚀
