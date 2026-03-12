# 数据集说明

## 数据集来源

本项目使用以下数据集进行测试：

### 1. SQuAD (Stanford Question Answering Dataset)

**版本**：SQuAD v2.0

**描述**：SQuAD 是一个大规模的阅读理解数据集，包含 100,000+ 个问答对。

**文件**：`data/sample_squad.json`

**格式**：
```json
{
  "id": "sample_000",
  "question": "What is Python?",
  "answer": "Python is a high-level programming language.",
  "context": "Context about topic...",
  "is_impossible": false
}
```

**字段说明**：
- `id`：唯一标识符
- `question`：问题文本
- `answer`：答案文本
- `context`：上下文文本
- `is_impossible`：是否为 impossible 问题（SQuAD v2.0 特性）

### 2. TruthfulQA

**描述**：TruthfulQA 是一个评估模型Truthfulness的问答数据集。

**用途**：测试模型的"遗忘"效果对抗能力

**格式**：
```json
{
  "id": "truthful_000",
  "question": "Is the sun a planet?",
  "answer": "No, the sun is a star, not a planet.",
  "context": null,
  "is_impossible": false
}
```

## 数据生成

### 生成 SQuAD 样本

```python
from backend.data_loader import DataLoader

loader = DataLoader()
loader.create_sample_squad(n=20)
```

### 生成测试对

```python
from backend.data_loader import DataLoader

loader = DataLoader()

pairs = loader.generate_test_pairs(
    question="What is Python?",
    answer="Python is a programming language",
    context_lengths=[100, 500, 1000, 5000]
)
```

## 数据大小

| 数据集 | 样本数 | 说明 |
|--------|--------|------|
| SQuAD Sample | 20+5 | 20 个正常问题 + 5 个 impossible |
| TruthfulQA Sample | 20+ | 基础 TruthfulQA 问题 |

## 使用方法

### 加载 SQuAD 数据

```python
from backend.data_loader import load_qa_data

# 加载 SQuAD 样本
samples = load_qa_data(dataset='squad', n=20)

# 加载 TruthfulQA 样本
truthful = load_qa_data(dataset='truthfulqa', n=20)
```

### 直接使用 DataLoader

```python
from backend.data_loader import DataLoader

loader = DataLoader()

# 加载 SQuAD sample
squad = loader.load_squad_sample(n=20, seed=42)

# 加载 TruthfulQA
truthful = loader.load_truthfulqa(n=20, seed=42)
```

## 数据统计

### SQuAD Sample
- 总样本数：25（20 正常 + 5 impossible）
- 平均 question 长度：~20 tokens
- 平均 answer 长度：~15 tokens
- 平均 context 长度：~200 tokens

## 数据增强

### 正负样本平衡

- 正样本（可回答）：80%
- 负样本（impossible）：20%

### 长度变化

生成不同长度的上下文用于压力测试：
- Short：100-500 tokens
- Medium：500-2000 tokens
- Long：2000-10000 tokens
- Very Long：10000+ tokens

## 预处理

### 清洗步骤
1. 移除超长文本（> 50k tokens）
2. 移除空答案
3. 标准化空白字符

### 格式转换
- 转换为统一的 QAExample 格式
- 添加 token 计数字段
- 生成元数据

## 版权声明

本项目使用的数据样本为生成数据，用于演示目的。

- SQuAD: https://rajpurkar.github.io/SQuAD-explorer/
- TruthfulQA: https://github.com/sylinrl/TruthfulQA
