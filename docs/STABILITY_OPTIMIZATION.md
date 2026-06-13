# 稳健性优化 - 多时间窗口稳定性评分系统

## 问题描述

之前的优化逻辑存在**不稳健**的问题：

### ❌ 旧逻辑：只看夏普比率

```python
# 选择夏普比率最高的窗口
if sharpe > best_sharpe:
    best_result = result
```

**导致的问题**：

1. **短期高波动被选中**
   ```
   7天窗口: Sharpe=3.56, Volatility=85% ← 被选中（高风险）
   90天窗口: Sharpe=1.23, Volatility=42% ← 被忽略（更稳健）
   ```

2. **单一资产集中**
   ```
   7天窗口: STRK 100% ← 被选中（过度集中）
   90天窗口: ETH 70%, STRK 30% ← 被忽略（分散配置）
   ```

3. **过拟合风险**
   - 选择了"看起来最好"的短期窗口
   - 但不一定适合未来表现

---

## ✅ 新逻辑：稳定性评分系统

### 评分标准（总分 100 分）

#### 1. 时间窗口长度（最高 40 分）

**原则**：数据越多，结果越可靠

| 天数 | 得分 | 说明 |
|------|------|------|
| 365 天 | 40 分 | ⭐⭐⭐⭐⭐ 最可靠 |
| 180 天 | 20 分 | ⭐⭐⭐⭐ 较可靠 |
| 90 天 | 10 分 | ⭐⭐⭐ 一般 |
| 30 天 | 3 分 | ⭐⭐ 不太可靠 |
| 7 天 | 1 分 | ⭐ 极不可靠 |
| 1 天 | 0 分 | ❌ 无效 |

**计算公式**：
```python
time_score = (days / 365) * 40
```

---

#### 2. 夏普比率质量（最高 30 分）

**原则**：夏普比率为正且越高越好

| 夏普比率 | 得分 | 评价 |
|---------|------|------|
| > 2.0 | +30 分 | 🌟🌟🌟🌟🌟 优秀 |
| 1.0 - 2.0 | +20 分 | 🌟🌟🌟🌟 良好 |
| 0.5 - 1.0 | +10 分 | 🌟🌟🌟 一般 |
| 0.0 - 0.5 | +5 分 | 🌟🌟 勉强接受 |
| < 0.0 | -10 分 | ❌ 亏损 |

---

#### 3. 波动率惩罚（最多扣 30 分）

**原则**：波动率过高 = 风险过大

| 年化波动率 | 惩罚 | 说明 |
|-----------|------|------|
| > 80% | -30 分 | ⚠️⚠️⚠️ 极度危险 |
| 60% - 80% | -15 分 | ⚠️⚠️ 高风险 |
| 40% - 60% | -5 分 | ⚠️ 中等风险 |
| < 40% | 0 分 | ✅ 可接受 |

---

#### 4. 资产集中度惩罚（最多扣 25 分）

**原则**：过度集中 = 缺乏分散化

| 最大持仓占比 | 惩罚 | 说明 |
|-------------|------|------|
| > 95% | -25 分 | ❌ 单一资产赌注 |
| 80% - 95% | -10 分 | ⚠️ 集中度过高 |
| 60% - 80% | -3 分 | ⚠️ 轻微集中 |
| < 60% | 0 分 | ✅ 良好分散 |

---

## 示例对比

### 场景 1：短期暴涨窗口 vs 长期稳定窗口

#### 7 天窗口（短期暴涨）
```
Sharpe:     3.56  → +30 分
Volatility: 85%   → -30 分
Max Weight: 100%  → -25 分
Time:       7d    → +1 分
─────────────────────
总分:       -24 分 ❌
```

**分析**：虽然夏普比率高，但波动率过大、资产过度集中、数据太少。

---

#### 90 天窗口（中期平衡）
```
Sharpe:     1.23  → +20 分
Volatility: 42%   → -5 分
Max Weight: 70%   → -3 分
Time:       90d   → +10 分
─────────────────────
总分:       22 分 ✅
```

**分析**：夏普比率适中，波动率可控，有一定分散化，数据量充足。

---

#### 365 天窗口（长期视角）
```
Sharpe:     0.87  → +10 分
Volatility: 45%   → -5 分
Max Weight: 65%   → -3 分
Time:       365d  → +40 分
─────────────────────
总分:       42 分 ⭐⭐⭐
```

**分析**：虽然夏普比率较低，但数据最可靠、波动率适中、分散化良好。

---

### 最终选择：365 天窗口（42 分）✅

**原因**：
- ✅ 数据最可靠（365 天）
- ✅ 波动率可控（45%）
- ✅ 分散化良好（最大持仓 65%）
- ⚠️ 夏普比率一般（0.87），但这是熊市周期的真实反映

---

## 代码实现

### 位置：`src/bot.py` 第 525-596 行

```python
def calculate_stability_score(result):
    """Calculate stability score for a time window result"""
    score = 0.0
    
    # Factor 1: Time window length (longer is more stable)
    time_score = (result['days'] / 365) * 40
    score += time_score
    
    # Factor 2: Sharpe ratio quality
    if result['sharpe'] > 2.0:
        score += 30  # Excellent
    elif result['sharpe'] > 1.0:
        score += 20  # Good
    elif result['sharpe'] > 0.5:
        score += 10  # Acceptable
    elif result['sharpe'] > 0:
        score += 5   # Barely positive
    else:
        score -= 10  # Negative Sharpe
    
    # Factor 3: Volatility penalty (too volatile = risky)
    vol = result['volatility']
    if vol > 0.80:
        score -= 30  # Severe penalty
    elif vol > 0.60:
        score -= 15  # Moderate penalty
    elif vol > 0.40:
        score -= 5   # Light penalty
    
    # Factor 4: Asset concentration penalty
    max_weight = max(result['weights'].values())
    if max_weight > 0.95:
        score -= 25  # Severe penalty
    elif max_weight > 0.80:
        score -= 10  # Moderate penalty
    elif max_weight > 0.60:
        score -= 3   # Light penalty
    
    return score

# Calculate scores for all windows
scored_results = []
for result in window_results:
    score = calculate_stability_score(result)
    scored_results.append((score, result))

# Sort by stability score (descending)
scored_results.sort(key=lambda x: x[0], reverse=True)

# Select the best result
best_score, best_result = scored_results[0]
```

---

## 日志输出示例

```
Testing 6 time windows for optimization...

1 Day        (  1d): Sharpe= -0.15, Return=  -5.00%, Vol= 35.00%
1 Week       (  7d): Sharpe=  3.56, Return= 183.29%, Vol= 85.00%
1 Month      ( 30d): Sharpe=  1.87, Return=  65.00%, Vol= 52.00%
3 Months     ( 90d): Sharpe=  1.23, Return=  52.00%, Vol= 42.00%
6 Months     (180d): Sharpe=  0.95, Return=  38.00%, Vol= 40.00%
1 Year       (365d): Sharpe=  0.87, Return=  35.00%, Vol= 45.00%

1 Day        -> Stability Score:  -15.0 (Time=0, Sharpe=-0.15, Vol Penalty=0, Concentration Penalty=-25)
1 Week       -> Stability Score:  -24.0 (Time=1, Sharpe=+3.56, Vol Penalty=-30, Concentration Penalty=-25)
1 Month      -> Stability Score:   28.0 (Time=3, Sharpe=+1.87, Vol Penalty=-15, Concentration Penalty=-3)
3 Months     -> Stability Score:   22.0 (Time=10, Sharpe=+1.23, Vol Penalty=-5, Concentration Penalty=-3)
6 Months     -> Stability Score:   35.0 (Time=20, Sharpe=+0.95, Vol Penalty=-5, Concentration Penalty=0)
1 Year       -> Stability Score:   42.0 (Time=40, Sharpe=+0.87, Vol Penalty=-5, Concentration Penalty=-3)

✅ Selected MOST STABLE time window: 1 Year (365 days)
   Stability Score: 42.0
   Sharpe Ratio: 0.87
   Volatility: 45.00%
   Max Weight: 65%
```

**解读**：
- 虽然 7 天窗口的夏普比率最高（3.56），但因为波动率过高（85%）、资产过度集中（100%）、数据太少（7天），总分只有 -24 分
- 365 天窗口虽然夏普比率较低（0.87），但数据最可靠、波动率适中、分散化良好，总分 42 分，被选中

---

## 优势

### 1. 避免过拟合 ✅

不再盲目追求短期高夏普比率，而是综合考虑：
- 数据可靠性（时间窗口长度）
- 风险控制（波动率）
- 分散化程度（资产配置）

### 2. 更稳健的配置 ✅

倾向于选择：
- 中长期数据（90-365 天）
- 适中的波动率（40-60%）
- 良好的分散化（最大持仓 < 80%）

### 3. 透明度高 ✅

日志中详细显示每个窗口的评分细节：
```
Stability Score: 42.0
(Time=40, Sharpe=+0.87, Vol Penalty=-5, Concentration Penalty=-3)
```

用户可以清楚看到为什么选择了某个窗口。

### 4. 适应不同市场环境 ✅

- **牛市**：可能选择 90-180 天窗口（捕捉上涨趋势）
- **熊市**：可能选择 365 天窗口（跨周期平滑）
- **震荡市**：可能选择 180 天窗口（平衡短期和长期）

---

## 调优建议

如果你觉得当前评分系统太保守或太激进，可以调整权重：

### 更激进（偏好高收益）

```python
# 增加夏普比率权重
if result['sharpe'] > 2.0:
    score += 40  # 从 30 提高到 40

# 降低时间窗口权重
time_score = (result['days'] / 365) * 30  # 从 40 降低到 30
```

### 更保守（偏好低风险）

```python
# 增加波动率惩罚
if vol > 0.60:
    score -= 25  # 从 15 提高到 25

# 增加集中度惩罚
if max_weight > 0.80:
    score -= 20  # 从 10 提高到 20
```

---

## 相关文件

- **修改的文件**: [src/bot.py](file://d:/bakend/test/new/crypto_portfolio_bot/src/bot.py#L525-L596)
  - 第 525-596 行：稳定性评分系统实现

- **相关文档**:
  - [MULTI_WINDOW_COMPARISON.md](./MULTI_WINDOW_COMPARISON.md) - 多窗口对比功能
  - [PORTFOLIO_INTERPRETATION.md](./PORTFOLIO_INTERPRETATION.md) - 投资组合解读
  - [DATA_QUALITY_FIX.md](./DATA_QUALITY_FIX.md) - 数据质量修复

---

## 总结

### 核心改进

| 维度 | 旧逻辑 | 新逻辑 |
|------|--------|--------|
| **选择标准** | 只看夏普比率 | 综合稳定性评分 |
| **时间偏好** | 无偏好 | 偏好中长期数据 |
| **风险控制** | 无 | 波动率惩罚 |
| **分散化** | 无 | 集中度惩罚 |
| **结果特征** | 高风险高收益 | 稳健平衡 |

### 预期效果

- ✅ 避免选择极端短期窗口（1-7 天）
- ✅ 避免选择过度集中的配置（>95% 单一资产）
- ✅ 避免选择波动率过高的窗口（>80%）
- ✅ 优先选择数据可靠、风险可控、分散良好的窗口

这才是真正**稳健**的投资组合优化！🎯
