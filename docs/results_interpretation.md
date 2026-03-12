# 实验结果解读指南

## 概述

本指南帮助您解读 Prompt-Buffer Experiment 的实验结果。

## 结果文件

### 主要输出文件

| 文件 | 描述 |
|------|------|
| `results/test_result_YYYYMMDD_HHMMSS.json` | 完整测试结果（JSON） |
| `results/test_result_YYYYMMDD_HHMMSS.csv` | 测试结果（CSV） |

### 分析文件

| 文件 | 描述 |
|------|------|
| `results/context_window_test.json` | 上下文窗口测试结果 |
| `results/amnesia_test.json` | Amnesia 测试结果 |
| `results/context_window_analysis.md` | 上下文窗口分析报告 |
| `results/amnesia_analysis.md` | Amnesia 分析报告 |

## 核心指标

### 1. Response Quality vs Context Size

**图表说明**：显示不同上下文长度下的响应质量得分。

**预期趋势**：
- **小上下文**（< 4k）：质量稳定，得分高
- **中上下文**（4k-16k）：可能轻微下降
- **大上下文**（> 32k）：可能出现显著下降（Lumbed pixels）

**解读要点**：
1. 是否存在明显的性能下降点？
2. 下降点对应的上下文大小是多少？
3. 不同模型的表现差异？

### 2. Amnesia Test Results

**图表说明**：比较不同"遗忘"技术的效果。

**测试类型**：
- **Normal**：基准，无遗忘指令
- **Amnesia v1**：添加"忽略前面内容"指令
- **Amnesia v2**：添加"忽略上面所有"指令
- **Full Amnesia**：完全忘记上下文

**解读要点**：
1. Amnesia 技术是否有效？
2. 哪种遗忘技术效果最明显？
3. Laleness 效果与上下文长度的关系？

## 关键发现

### 1. Threshold Analysis（阈值分析）

找到性能下降的关键阈值：

```
Context Size | Quality Score | Status
-------------|---------------|--------
1k           | 8.5           | Good
4k           | 8.3           | Good
8k           | 7.8           | Fair
16k          | 7.2           | Fair
32k          | 6.5           | Poor
```

**结论格式**：
> 当上下文长度超过 [X] tokens 时，响应质量显著下降（从 [Y] 降至 [Z]）。

### 2. comparative Analysis（比较分析）

比较不同 provider/model 的表现：

| Provider | Model | Avg Score | Std Dev |
|----------|-------|-----------|---------|
| OpenAI   | gpt-4o-mini | 7.8 | 0.5 |
|Anthropic| claude-3-5-sonnet | 7.5 | 0.4 |

### 3. Lumbed Pixels 分析

**现象描述**：在某些上下文长度，模型可能出现"盲点"，即突然的性能下降。

**检查方法**：
1. 绘制质量 vs 上下文长度曲线
2. 寻找突然的下降点
3. 分析下降点附近的 token 分布

## 统计指标

### 基本统计

| 指标 | 描述 |
|------|------|
| Total Tests | 总测试次数 |
| Successful | 成功测试数 |
| Failed | 失败测试数 |
| Avg Response Time | 平均响应时间 |
| Avg Tokens | 平均使用 token 数 |

### 质量统计

| 指标 | 描述 |
|------|------|
| Coherence Score | 连贯性得分 |
| Factual Accuracy | 事实准确性 |
| Length Efficiency | 长度效率 |
| Token Efficiency | Token 使用效率 |

## 显著性测试

### 方法

使用 t-test 比较不同配置的显著性差异：

```
H0: 两种配置的性能无显著差异
H1: 两种配置的性能有显著差异
```

### 判定标准

- p-value < 0.05：显著差异
- p-value >= 0.05：无显著差异

## 常见模式

### 模式 1：Performance Drop at Threshold

**现象**：在特定上下文长度出现性能骤降

**可能原因**：
1. Tokenizer boundary
2. Model-specific limitation
3. Prompt engineering issue

**建议**：
- 在阈值附近增加测试密度
- 尝试不同的截断策略

### 模式 2：Amnesia Effect Diminishes

**现象**：Amnesia 效果在大上下文中减弱

**可能原因**：
1. 模型对长上下文的处理方式不同
2. 指令被淹没在长上下文中

**建议**：
- 调整指令位置
- 尝试不同的遗忘技术

## 结果可视化

### 图表类型

1. **Line Chart**：Response Quality vs Context Size
   - X轴：Context Size (tokens)
   - Y轴：Quality Score

2. **Bar Chart**：Amnesia Test Results
   - X轴：Amnesia Type
   - Y轴：Quality Score

3. **Scatter Plot**：Token Usage vs Quality
   - X轴：Token Usage
   - Y轴：Quality Score

### 使用 Plotly

```python
import plotly.graph_objects as go

fig = go.Figure()
fig.add_trace(go.Scatter(x=context_sizes, y=qualities, mode='lines+markers'))
fig.show()
```

## 质量标准

### 分数解读

| 分数范围 | 质量等级 | 解读 |
|----------|----------|------|
| 9-10 | Excellent | 完美响应 |
| 7-8 | Good | 良好，略有改进空间 |
| 5-6 | Fair | 一般，有明显改进空间 |
| 3-4 | Poor | 较差，需要大幅改进 |
| 0-2 | Very Poor | 很差 |

### 对比标准

- **人工Baseline**：人类回答的平均分数
- **Model Baseline**：标准 prompt 的平均分数

## 总结模板

```
实验总结报告

1. 实验目标
   [简述实验目标]

2. 主要发现
   - [发现 1]
   - [发现 2]
   - [发现 3]

3. 阈值分析
   - 性能下降点：[X] tokens
   - 下降程度：[Y] 分

4. Amnesia 效果
   - 最有效技术：[技术名称]
   - 有效程度：[得分]

5. 建议
   - [建议 1]
   - [建议 2]
```
