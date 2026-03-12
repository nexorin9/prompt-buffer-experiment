# 实验设计

## 实验目标

本实验旨在探索 LLM 的上下文处理机制，重点关注两个核心问题：

1. **上下文窗口压力测试**：当上下文长度增加时，LLM 的响应质量如何变化？
2. **Prompt Amnesia 模拟**：通过 prompt engineering 技术模拟 LLM 的"遗忘"效果

## 实验方法

### 1. 上下文窗口测试

#### 测试变量
- **自变量**：上下文长度（tokens）
  - 测试范围：1k, 4k, 8k, 16k, 32k, 64k, 128k tokens
  - 控制变量：保持内容质量一致

- **因变量**：响应质量
  - 连贯性（Coherence）
  - 准确性（Accuracy）
  - 相关性（Relevance）
  - 长度（Length）

#### 测试流程
1. 生成指定长度的合成上下文
2. 使用固定问题查询 LLM
3. 评估响应质量
4. 重复多次以确保结果可靠性

### 2. Amnesia Prompt 测试

#### 测试变量
- **自变量**：遗忘技术类型
  - Normal（基准，无遗忘指令）
  - Amnesia v1（忽略前面内容）
  - Amnesia v2（忽略上面所有）
  - Full Amnesia（完全忘记）

- **因变量**：遗忘效果
  - 与基准响应的相似度
  - 内容准确率
  - 响应长度

#### 测试流程
1. 准备长上下文和问题
2. 应用不同的遗忘 prompt 技术
3. 查询 LLM 并记录响应
4. 评估遗忘效果

## 评估指标

### 基本指标
- **Token 使用率**：响应 token 数 / 最大 token 限制
- **响应时间**：从请求到响应的时间
- **上下文长度**：输入上下文的 token 数

### 质量指标
- **连贯性**：回答是否逻辑清晰、结构合理
- **准确性**：回答是否准确、事实正确
- **相关性**：回答是否紧扣问题
- **完整性**：回答是否全面

### 统计指标
- **平均得分**：多次测试的平均质量得分
- **标准差**：结果的稳定性
- **显著性**：不同配置间的差异显著性

## 数据收集

### 记录内容
- 测试配置（provider、model、context_sizes）
- 测试结果（响应、时间、token 使用）
- 评估分数（连贯性、准确性等）
- 错误信息（如果有）

### 输出格式
```json
{
  "test_id": "test_YYYYMMDD_HHMMSS_xyz",
  "timestamp": "2026-03-11T...",
  "config": {
    "provider": "openai",
    "model": "gpt-4o-mini",
    "context_sizes": [1000, 4000, 8000]
  },
  "results": [...]
}
```

## 控制变量

- **相同的问题**：所有测试使用相同的问题序列
- **相同的温度**：使用相同的 temperature 参数
- **相同的响应长度**：限制最大 token 数
- **相同的评估标准**：使用相同的评估器参数

## 可复现性

### 种子设置
```python
import random
random.seed(42)
```

### 环境信息
- Python 版本
- 依赖版本（-openai, anthropic, tiktoken 等）
- API endpoint 版本

## 预期结果

1. **上下文窗口测试**
   - 小上下文（< 4k）：响应质量稳定
   - 中上下文（4k-16k）：可能出现轻微下降
   - 大上下文（> 32k）：可能出现显著下降（Lumbed pixels 现象）

2. **Amnesia Prompt 测试**
   - Normal：最佳质量
   - Amnesia v1/v2：质量下降
   - Full Amnesia：最差质量

## 潜在问题

1. **API 速率限制**：可能需要添加重试和延迟
2. **成本控制**：限制测试样本数量
3. **结果波动**：多次测试取平均

## 实验调整（根据预实验分析）

根据预实验结果（pre_test_20260311_220106），已生成实验调整建议，参见 `results/experiment_adjustments.md`。

### 主要调整：

1. **Context Size 增加粒度**
   - 原范围：[1k, 4k, 8k, 16k, 32k, 64k, 128k]
   - 新范围：[1k, 2k, 4k, 6k, 8k, 10k, 12k, 14k, 16k, 20k, 25k, 30k, 32k, 48k, 64k, 96k, 128k]

2. **Amnesia Types 扩展**
   - 原类型：4 种
   - 新类型：8 种（添加 chain_of_thought, step_by_step, first_words_only, last_words_only）

3. **测试重复次数增加**
   - 原：每个配置 5 次
   - 新：每个配置 10 次

4. **评估指标扩展**
   - 新增：Answer Relevance, Logical Consistency, Information Density, Prompt Injection Resistance
