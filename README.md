# Prompt-Buffer Experiment

探索 LLM 在'忘记'输入后的响应模式揭示其 prompt processingmemory retention 和 templating 机制。

## 项目描述

这是一个研究型项目，通过 API 包装、prompt engineering 和上下文窗口压力测试，系统性地研究 LLM 的上下文处理机制。项目专注于两个核心现象：

1. **上下文窗口压力测试**：测试不同上下文长度对 LLM 响应质量的影响
2. **Prompt Amnesia 模拟**：模拟 LLM 的"遗忘"效果，如上下文截断、指令覆盖等

## 目标

- 测量 LLM 在不同上下文长度下的响应质量变化
- 评估不同 prompt engineering 技术对"遗忘"效果的影响
- 识别 LLM 的关键性能阈值和模式
- 生成可复现的实验数据和分析报告

## 技术栈

- **后端**: FastAPI, uvicorn
- **LLM API**: OpenAI, Anthropic
- **数据处理**: Python, tiktoken
- **测试**: pytest, httpx
- **可视化**: Plotly (JavaScript)

## 目录结构

```
prompt-buffer-experiment/
├── backend/          # 后端模块 (API 客户端、评估器、数据加载器)
│   ├── api_client.py    # LLM API 客户端 (OpenAI, Anthropic)
│   ├── context_manager.py # 上下文管理器 (token 计数、截断、压缩)
│   ├── prompt_engine.py   # Prompt 引擎 (遗忘效果模拟)
│   ├── evaluator.py       # 响应评估器
│   ├── data_loader.py     # 数据加载器
│   ├── api.py             # FastAPI 后端服务
│   └── log.py             # 日志记录模块
├── frontend/         # 前端界面 (HTML/CSS/JS)
│   ├── index.html         # 主页面
│   ├── style.css          # 样式文件
│   └── main.js            # 前端逻辑
├── data/             # 数据集 (SQuAD、TruthfulQA 等)
│   └── sample_squad.json  # SQuAD 小样本
├── templates/        # Prompt 模板
│   └── prompt_templates.json
├── tests/            # 单元测试
│   ├── test_api_client.py
│   ├── test_context_manager.py
│   ├── test_evaluator.py
│   ├── test_data_loader.py
│   └── test_prompt_engine.py
├── results/          # 实验结果输出
├── docs/             # 文档
│   ├── experimental_design.md
│   ├── data_sources.md
│   └── results_interpretation.md
├── experiments/      # 实验报告
├── notebooks/        # Jupyter notebooks
├── logs/             # 日志文件
├── main.py           # 主入口
├── requirements.txt  # Python 依赖
└── README.md         # 项目说明
```

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置 API Keys

```bash
cp .env.example .env
# 编辑 .env 填入你的 API keys
```

### 运行测试

```bash
# 运行完整测试套件
pytest

# 运行主测试脚本
python main.py --help
```

### 启动 Web 服务

```bash
uvicorn backend.api:app --reload
```

然后在浏览器中访问 `http://localhost:8000`

## 使用示例

### 基本命令行测试

```bash
# 运行上下文窗口测试（使用 mock 模式）
python main.py --context-size 1000,4000,8000 --num-samples 3

# 运行 amnesia prompt 测试
python main.py --amnesia --num-samples 5

# 使用真实 API 运行测试（需要配置 .env）
python main.py --provider openai --model gpt-4o-mini --context-size 1000,4000 --num-samples 2
```

### 使用 FastAPI 服务

```bash
# 启动开发服务器
uvicorn backend.api:app --reload

# 访问交互式 API 文档
open http://localhost:8000/docs
```

### Python API 调用示例

```python
from backend.api_client import OpenAIClient, AnthropicClient
from backend.context_manager import ContextManager
from backend.prompt_engine import PromptEngine
from backend.evaluator import ResponseEvaluator

# 初始化客户端
client = OpenAIClient()

# 运行查询
response = client.query("What is Python?", max_tokens=100)
print(f"Response: {response}")

# 上下文管理
cm = ContextManager("cl100k_base")
tokens = cm.count_tokens("Hello world")
truncated = cm.truncate_context("long text...", max_tokens=100)

# Prompt 引擎
pe = PromptEngine()
amnesia_prompt = pe.add_forget_instruction("Original prompt")

# 评估响应
evaluator = ResponseEvaluator()
coherence = evaluator.coherence_score(response)
```

### Docker 部署

```bash
# 构建镜像
docker build -t prompt-buffer-experiment .

# 运行容器（挂载环境变量）
docker run -p 8000:8000 --env-file .env prompt-buffer-experiment

# 使用 docker-compose
docker-compose up -d
```

### API 文档

#### 环境变量

| 变量 | 必填 | 描述 |
|------|------|------|
| `OPENAI_API_KEY` | 是 | OpenAI API 密钥 |
| `ANTHROPIC_API_KEY` | 是 | Anthropic API 密钥 |

#### 命令行参数

```bash
python main.py --help
```

| 参数 | 类型 | 默认 | 描述 |
|------|------|------|------|
| `--provider` | str | openai | LLM provider (openai/anthropic) |
| `--model` | str | 默认 | 模型名称 |
| `--context-size` | str | 1k,4k,8k | 上下文大小列表 |
| `--amnesia` | flag | false | 运行 Amnesia 测试 |
| `--dataset` | str | squad | 数据集名称 |
| `--num-samples` | int | 5 | 测试样本数 |
| `--output` | str | results | 输出目录 |
| `--verbose` | flag | false | 详细输出 |

#### FastAPI 端点

| 端点 | 方法 | 描述 |
|------|------|------|
| `/` | GET | 根路径 |
| `/health` | GET | 健康检查 |
| `/api/test` | POST | 触发测试 |
| `/api/results` | GET | 获取测试结果 |
| `/api/results/history` | GET | 获取历史记录 |
| `/api/stats` | GET | 获取统计信息 |
| `/api/clear` | POST | 清除结果 |

## 许可证

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助欢迎打赏支持！

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
