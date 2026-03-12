# 实验可复现性指南

## 目录

- [实验概述](#实验概述)
- [环境设置](#环境设置)
- [依赖安装](#依赖安装)
- [API 配置](#api-配置)
- [运行测试](#运行测试)
- [复现已报告结果](#复现已报告结果)
- [结果验证](#结果验证)
- [常见问题](#常见问题)

---

## 实验概述

本实验包含两个主要测试：

1. **Context Window Test**: 测试不同上下文长度对 LLM 响应质量的影响
   - Context sizes: [1k, 4k, 8k, 16k, 32k, 64k, 128k] tokens
   - Samples per size: 10
   - Total tests: 70

2. **Amnesia Prompt Test**: 测试不同"遗忘"技术对 LLM 记忆保留的影响
   - Amnesia types: 8 种类型
   - Samples per type: 10
   - Total tests: 80

---

## 环境设置

### 可复现性说明

本实验在设计上支持完全可复现：

- **随机种子固定**：所有数据加载使用 `seed=42`
- **Mock 模式**：使用确定性响应生成逻辑
- **缓存机制**：API 调用结果缓存，避免一致性问题

如需完全可复现的结果，建议使用 **Mock 模式**：

```bash
python main.py --mock --num-samples 10
```

### 系统要求

- Python 3.10+
-  suitable Operating System: Windows / Linux / macOS
- 至少 2GB 可用内存
- 网络连接（如使用真实 API）

### Docker 方式（推荐）

使用 Docker 可以确保环境完全一致：

```bash
# 构建镜像
docker build -t prompt-buffer . -f Dockerfile

# 运行测试（mock 模式，无需 API key）
docker run --rm prompt-buffer python main.py --mock --num-samples 5
```

### 本地环境

见下文的 [依赖安装](#依赖安装) 部分。

---

## 依赖安装

```bash
# 克隆或进入项目目录
cd prompt-buffer-experiment

# 安装依赖
pip install -r requirements.txt

# 验证安装
python -c "import fastapi; import openai; import anthropic; print('All dependencies installed')"
```

### 依赖版本

实验在以下版本验证：

| Package | Version |
|---------|---------|
| fastapi | 0.109.0 |
| uvicorn | 0.27.0 |
| openai | 1.12.0 |
| anthropic | 0.26.0 |
| pytest | 7.4.4 |
| httpx | 0.26.0 |
| tiktoken | 0.5.2 |
| python-dotenv | 1.0.0 |
| plotly | 5.18.0 |
| ipykernel | 6.29.0 |
| cachetools | 5.3.3 |
| pydantic | 2.5.3 |

---

## API 配置

### 选项 1：使用 Mock 模式（推荐用于快速测试）

无需任何 API 密钥，使用合成数据：

```bash
python main.py --mock --num-samples 5
```

### 选项 2：使用真实 API

创建 `.env` 文件：

```bash
# 创建 .env 文件
cp .env.example .env

# 编辑 .env，填入您的 API 密钥
EDITOR .env
```

`.env` 文件内容：

```env
# OpenAI API（用于 GPT 模型）
OPENAI_API_KEY=sk-your-openai-api-key-here

# Anthropic API（用于 Claude 模型）
ANTHROPIC_API_KEY=your-anthropic-api-key-here
```

**注意**：
- `.env` 已在 `.gitignore` 中，不会提交到 Git
- 建议使用_API_KEY 限制 API 访问范围

---

## 运行测试

### 快速测试（5 个样本）

```bash
# Mock 模式 - 无需 API key
python main.py --mock --num-samples 5
```

### 上下文窗口测试

```bash
# 测试特定的 context sizes
python main.py --mock --context-size 1k,4k,8k --num-samples 10

# 测试完整范围
python main.py --mock --context-size 1k,4k,8k,16k,32k,64k,128k --num-samples 10
```

### Amnesia Prompt 测试

```bash
python main.py --mock --amnesia --num-samples 10
```

### 指定数据集

```bash
# 使用 SQuAD 数据集
python main.py --mock --dataset squad --num-samples 10

# 使用 TruthfulQA 数据集
python main.py --mock --dataset truthfulqa --num-samples 10
```

### 使用真实 API

```bash
# OpenAI GPT-4o-mini
python main.py --provider openai --model gpt-4o-mini --num-samples 10

# Anthropic Claude 3.5 Sonnet
python main.py --provider anthropic --model claude-3-5-sonnet-20240620 --num-samples 10
```

---

## 复现已报告结果

### 复现 Context Window Test

```bash
# 使用任务 14 的配置
python main.py \
  --mock \
  --context-size 1k,4k,8k,16k,32k,64k,128k \
  --num-samples 10 \
  --output results

# 结果应保存到 results/context_window_test.json
```

**预期结果**（Mock 模式）：
- Total tests: 70
- Success rate: 100%
- Avg coherence: 9.00
- Coherence 标准差: 0.00（稳定）

### 复现 Amnesia Prompt Test

```bash
# 使用任务 15 的配置
python main.py \
  --mock \
  --amnesia \
  --num-samples 10 \
  --output results

# 结果应保存到 results/amnesia_test.json
```

**预期结果**（Mock 模式）：
- Total tests: 80
- Success rate: 100%
- Avg coherence: ~8.35
- `full_amnesia`: 8.80 coherence, 10% forget
- 其他 amnesia types: 8.00 coherence, 100% forget

---

## 结果验证

### 运行单元测试

```bash
# 使用 pytest 运行所有测试
pytest tests/ -v

# 运行特定测试文件
pytest tests/test_api_client.py -v
pytest tests/test_context_manager.py -v
pytest tests/test_evaluator.py -v
pytest tests/test_data_loader.py -v
pytest tests/test_prompt_engine.py -v
```

### 验证命令行工具

```bash
# 查看帮助
python main.py --help

# 选项说明：
# --provider: openai 或 anthropic（默认：openai）
# --model: 模型名称（默认：gpt-4o-mini）
# --context-size: 上下文大小，逗号分隔（默认：1k,4k,8k）
# --amnesia: 启用 amnesia 测试模式
# --dataset: 数据集名称（squad 或 truthfulqa）
# --num-samples: 样本数量（默认：5）
# --output: 输出目录（默认：results）
# --verbose: 详细输出模式
# --mock: 使用 mock API（无需 API key）
```

### 检查结果文件

```bash
# 查看 JSON 结果
cat results/context_window_test.json | head -100

# 查看 CSV 结果
cat results/context_window_test.csv

# 查看分析报告
cat results/context_window_analysis.md
```

---

## 结果可视化

### 使用 FastAPI Web 界面

```bash
# 启动 API 服务器
uvicorn backend.api:app --reload

# 在浏览器中访问
# http://localhost:8000
```

### 使用 Jupyter Notebook

如果提供了 notebook，可以使用：

```bash
jupyter notebook notebooks/analysis_example.ipynb
```

---

## 常见问题

### Q1: 如何解决 "ModuleNotFoundError"？

**A**: 确保在项目根目录运行，并且已安装依赖：

```bash
cd prompt-buffer-experiment
pip install -r requirements.txt
```

### Q2: Mock 模式结果与真实 API 结果差异很大？

**A**: 这是预期的。Mock 模式使用合成数据，而真实 API 有实际的 LLM 行为。Mock 模式仅用于：
- 快速开发测试
- 无 API key 时的功能验证
- 成本控制

### Q3: 如何减少 API 成本？

**A**: 使用以下策略：

1. 启用缓存：
   ```python
   # 在代码中
   client.enable_cache()
   ```

2. 使用较小的 context sizes
3. 减少 samples per configuration
4. 使用更便宜的模型（如 gpt-4o-mini）

### Q4: 结果文件在哪里？

**A**: 默认保存在 `results/` 目录：

```
results/
├── context_window_test.json
├── context_window_test.csv
├── context_window_analysis.md
├── amnesia_test.json
├── amnesia_test.csv
├── amnesia_analysis.md
└── experiment_adjustments.md
```

### Q5: 如何重置环境重新开始？

**A**:

```bash
# 清除旧结果
rm -rf results/*

# 重新运行
python main.py --mock --num-samples 5
```

### Q6: Windows 上路径问题？

**A**: Python 脚本已处理跨平台路径：

```bash
# Windows PowerShell
python main.py --mock --num-samples 5

# Windows CMD
python main.py --mock --num-samples 5
```

---

## 环境版本记录

### 可复现性配置

#### 随机种子设置

实验中所有随机操作均使用固定种子 `42`，确保可复现性：

| 文件 | 种子设置 |
|------|----------|
| `backend/data_loader.py` | `random.seed(42)` in all data load methods |
| `backend/prompt_engine.py` | Deterministic response generation |
| `backend/api_client.py` | Mock client uses deterministic responses |

#### 确定性 Mock 响应

Mock 模式使用基于 prompt 的确定性响应生成：

```python
# 示例：QA 响应基于问题关键词匹配
question_lower = question.lower().replace(" ", "")
for key, answer in answers.items():
    if key in question_lower:
        return answer
```

#### 完全可复现的运行命令

```bash
# 使用 Mock 模式（完全可复现）
python main.py --mock --context-size 1k,4k,8k --num-samples 5

# 使用真实 API（可能出现细微差异，因网络延迟和 API 响应时间）
python main.py --provider openai --model gpt-4o-mini --num-samples 5
```

### 实验运行环境

```
Python: 3.10+
OS: Windows 10/11, Linux, macOS
Working Directory: prompt-buffer-experiment/
```

### 完整依赖列表

见 `requirements.txt`。

### 版本固定

使用 `pip freeze > requirements.txt` 生成当前环境版本。

---

## 社区与支持

### 相关文件

| 文件 | 说明 |
|------|------|
| `README.md` | 项目总览 |
| `docs/experimental_design.md` | 实验方法论 |
| `docs/data_sources.md` | 数据集说明 |
| `docs/results_interpretation.md` | 结果解读 |
| `docs/deployment.md` | 部署指南 |

### 报告问题

如发现 bug 或问题，请检查：
1. Python 版本（需要 3.10+）
2. 所有依赖已安装
3. `.env` 文件正确配置（如使用真实 API）

---

*最后更新: 2026-03-11*
*Author: Auto-XUNHUAN Agent*
