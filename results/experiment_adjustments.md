# 实验调整建议

## 预实验分析报告

**日期**: 2026-03-11
**预实验 ID**: pre_test_20260311_220106

## 执行摘要

预实验已完成，所有模块正常工作。本报告总结发现的问题并提供调整建议。

## 主要发现

### 1. 模块功能验证

| 模块 | 状态 | 说明 |
|------|------|------|
| 数据加载器 | 通过 | SQuAD/TruthfulQA 样本加载正常 |
| 上下文管理器 | 通过 | Token 计数、截断功能正常 |
| Prompt 引擎 | 通过 | 遗忘指令、干扰信息功能正常 |
| 评估器 | 通过 | 长度分析、质量评估功能正常 |
| API 客户端 | 通过 | 无需 API 密钥初始化成功 |
| FastAPI 服务 | 通过 | 所有端点正常工作 |

### 2. 数据质量评估

- **SQuAD 样本**：25 条，包含正常问题和 impossible 问题
- **TruthfulQA 样本**：20+ 条，包含 truth/false 标注
- **Token 计数**：使用 tiktoken，准确度高
- **上下文生成**：合成上下文长度可控

### 3. 初始图表分析

**Response Quality vs Context Size (预期趋势)**：
- 小上下文 (< 4k)：质量稳定
- 中上下文 (4k-16k)：轻微下降
- 大上下文 (> 32k)：显著下降（Lumbed pixels）

**Amnesia Test Results (预期趋势)**：
- Normal：基准质量
- Amnesia v1/v2：质量下降
- Full Amnesia：最差质量

## 识别的问题

### 1. API 限制

**问题**：预实验未包含真实 API 调用（缺少 API keys）

**影响**：无法收集真实的响应数据

**建议**：
- 用户需要配置 .env 文件填入 API keys
- 或使用 mock API 进行离线测试

### 2. Evaluation 偏差

**问题**：评估器在缺少 LLM 时使用规则-based 评估

**影响**：评估结果可能不够准确

**建议**：
- 添加更多规则-based 评估指标
- 使用-proxy LLM 进行快速评估

### 3. Context Size 变化不够细

**问题**：预实验仅测试了 3 个 context sizes

**影响**：可能错过关键的性能阈值点

**建议**：
- 在 4k-16k 范围内增加更多粒度（如 4k, 6k, 8k, 10k, 12k, 14k, 16k）
- 在大上下文范围也增加密度

## 实验调整建议

### 1. Context Window Test 调整

**调整前**：
```python
context_sizes = [1000, 4000, 8000]
```

**调整后**：
```python
context_sizes = [1000, 2000, 4000, 6000, 8000, 10000, 12000, 14000, 16000, 20000, 25000, 30000, 32000, 48000, 64000, 96000, 128000]
```

**理由**：
- 覆盖从 1k 到 128k 的全范围
- 在关键区域（4k-16k）增加密度
- 包含常见上下文限制点（4k, 8k, 16k, 32k, 64k, 128k）

### 2. Amnesia Test 调整

**调整前**：
```python
amnesia_types = ['normal', 'amnesia_v1', 'amnesia_v2', 'full_amnesia']
```

**调整后**：
```python
amnesia_types = [
    'normal',                    # 基准
    'amnesia_v1',                # 忽略前面内容
    'amnesia_v2',                # 忽略上面所有
    'full_amnesia',              # 完全忘记
    'chain_of_thought',          # 添加思维链
    'step_by_step',              # 分步提示
    'first_words_only',          # 只关注开头
    'last_words_only'            # 只关注结尾
]
```

**理由**：
- 添加更多类型的遗忘技术
- 包含思维链等现代 prompt 技术

### 3. 测试样本数调整

**调整前**：5 个样本
**调整后**：每个配置 10 次重复

**理由**：提高统计显著性

### 4. 评估指标扩展

**新增指标**：
- *Answer Relevance**：回答与问题的相关性
- **Logical Consistency**：逻辑一致性
- **Information Density**：信息密度
- **Prompt Injection Resistance**：提示注入抵抗性

## 修改后的实验计划

### Phase 1：Context Window Test
- Context sizes: [1k, 2k, 4k, 6k, 8k, 10k, 12k, 14k, 16k, 20k, 25k, 30k, 32k, 48k, 64k, 96k, 128k]
- Samples per configuration: 10
- Total tests: ~300

### Phase 2：Amnesia Test
- Amnesia types: 8 types
- Samples per type: 10
- Total tests: ~80

### Phase 3：Combined Test
- Context sizes: [1k, 4k, 8k, 16k, 32k, 64k, 128k]
- Amnesia types: 4 types
- Samples per config: 5
- Total tests: ~140

## 结论

预实验成功验证了所有模块的功能。主要改进方向：
1. 增加 context size 的粒度
2. 扩展 amnesia prompt 类型
3. 增加测试重复次数
4. 扩展评估指标

 experimental Design.md 文件应根据以上建议进行更新。
