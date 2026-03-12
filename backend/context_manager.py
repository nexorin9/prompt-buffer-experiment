"""
Context Manager Module
支持 token 计数、截断、压缩等功能，用于上下文窗口压力测试。
"""

import logging
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

import tiktoken

from backend.api_client import OpenAIClient, AnthropicClient, LLMClient


class TruncationStrategy(Enum):
    """截断策略"""
    HEAD = "head"       # 保留尾部，截断头部
    TAIL = "tail"       # 保留头部，截断尾部
    MIXED = "mixed"     # 混合截断
    Center = "center"   # 保留中间，截断两头


@dataclass
class TokenStats:
    """Token 统计信息"""
    total_tokens: int
    prompt_tokens: int
    completion_tokens: int
    model: str
    estimated: bool


class ContextManager:
    """上下文管理器：处理 token 计数、截断、压缩"""

    def __init__(
        self,
        client: Optional[LLMClient] = None,
        default_model: str = "gpt-4o-mini"
    ):
        self.client = client
        self.default_model = default_model
        self._encoders: Dict[str,any] = {}

    def count_tokens(self, text: str, model: Optional[str] = None) -> int:
        """
        计算文本的 token 数
       优先使用 LLMClient，否则使用 tiktoken
        """
        model = model or self.default_model

        if self.client:
            return self.client.count_tokens(text)

        # 使用 tiktoken
        try:
            if model not in self._encoders:
                try:
                    self._encoders[model] = tiktoken.encoding_for_model(model)
                except KeyError:
                    # 未知模型，使用 cl100k_base
                    self._encoders[model] = tiktoken.get_encoding("cl100k_base")
            return len(self._encoders[model].encode(text))
        except Exception:
            # 兜底：使用 cl100k_base
            if "cl100k_base" not in self._encoders:
                self._encoders["cl100k_base"] = tiktoken.get_encoding("cl100k_base")
            return len(self._encoders["cl100k_base"].encode(text))

    def count_tokens_batch(self, texts: List[str], model: Optional[str] = None) -> List[int]:
        """批量计算多个文本的 token 数"""
        return [self.count_tokens(text, model) for text in texts]

    def truncate_context(
        self,
        text: str,
        max_tokens: int,
        strategy: TruncationStrategy = TruncationStrategy.TAIL,
        model: Optional[str] = None
    ) -> str:
        """
        按 token 数截断上下文
        :param text: 原始文本
        :param max_tokens: 最大 token 数
        :param strategy: 截断策略
        :param model: 模型名称
        :return: 截断后的文本
        """
        total_tokens = self.count_tokens(text, model)

        if total_tokens <= max_tokens:
            return text

        # 使用 tiktoken 进行精确截断
        try:
            if model not in self._encoders:
                try:
                    self._encoders[model] = tiktoken.encoding_for_model(model)
                except KeyError:
                    self._encoders[model] = tiktoken.get_encoding("cl100k_base")
            encoder = self._encoders[model]
        except Exception:
            if "cl100k_base" not in self._encoders:
                self._encoders["cl100k_base"] = tiktoken.get_encoding("cl100k_base")
            encoder = self._encoders["cl100k_base"]

        tokens = encoder.encode(text)

        if strategy == TruncationStrategy.HEAD:
            # 保留尾部
            truncated_tokens = tokens[-max_tokens:]
        elif strategy == TruncationStrategy.TAIL:
            # 保留头部
            truncated_tokens = tokens[:max_tokens]
        elif strategy == TruncationStrategy.MIXED:
            # 均匀截断
            keep_each_side = max_tokens // 2
            truncated_tokens = tokens[:keep_each_side] + tokens[-(max_tokens - keep_each_side):]
        elif strategy == TruncationStrategy.CENTER:
            # 保留中间
            start = (len(tokens) - max_tokens) // 2
            truncated_tokens = tokens[start:start + max_tokens]
        else:
            truncated_tokens = tokens[:max_tokens]

        return encoder.decode(truncated_tokens)

    def truncate_context_preserve_breaks(
        self,
        text: str,
        max_tokens: int,
        max_lines: Optional[int] = None,
        model: Optional[str] = None
    ) -> str:
        """
        截断上下文时保留段落结构（按行截断）
        """
        lines = text.split('\n')
        current_tokens = 0
        result_lines = []

        for line in lines:
            line_tokens = self.count_tokens(line + '\n', model)
            if current_tokens + line_tokens <= max_tokens:
                result_lines.append(line)
                current_tokens += line_tokens
            else:
                # 尝试截断这行
                remaining = max_tokens - current_tokens
                if remaining > 0:
                    truncated_line = self.truncate_context(line, remaining, model=model)
                    result_lines.append(truncated_line)
                break

        return '\n'.join(result_lines)

    def compress_context(
        self,
        text: str,
        max_tokens: int,
        model: Optional[str] = None,
        compression_ratio: float = 0.7
    ) -> str:
        """
        使用摘要技术压缩长上下文
        简单实现：抽取关键句子
        """
        if self.client is None:
            # 无 client，使用简单截断
            return self.truncate_context(text, max_tokens)

        # 计算需要保留的 token 数（按 compression_ratio）
        target_tokens = int(max_tokens * compression_ratio)

        # 使用 LLM 生成摘要
        prompt = f"""请将以下文本压缩为不超过 {target_tokens} tokens 的摘要，保留关键信息：

{text[:8000]}  # 限制输入长度

请直接返回摘要内容，不要添加其他文本。"""

        try:
            summary = self.client.query(prompt, max_tokens=target_tokens)
            return summary
        except Exception:
            # 压缩失败，使用简单截断
            return self.truncate_context(text, max_tokens)

    def dynamic_truncate(
        self,
        messages: List[Dict[str, str]],
        max_total_tokens: int,
        preserve_role: str = "user"
    ) -> List[Dict[str, str]]:
        """
        动态截断对话历史，保留关键对话轮次
        :param messages: 对话历史 [(role, content), ...]
        :param max_total_tokens: 总 token 限制
        :param preserve_role: 要保留的角色（如 'user' 或 'assistant'）
        :return: 截断后的对话历史
        """
        total_tokens = sum(self.count_tokens(msg["content"]) for msg in messages)

        if total_tokens <= max_total_tokens:
            return messages

        # 从旧到新移除对话，保留用户消息
        result = []
        current_tokens = 0

        for msg in reversed(messages):
            msg_tokens = self.count_tokens(msg["content"])
            if current_tokens + msg_tokens <= max_total_tokens:
                result.insert(0, msg)
                current_tokens += msg_tokens
            elif msg["role"] == preserve_role:
                # 保留用户消息（截断）
                result.insert(0, {
                    "role": msg["role"],
                    "content": self.truncate_context(msg["content"], max_total_tokens - current_tokens)
                })
                break

        return result


class ContextWindowTestRunner:
    """上下文窗口测试运行器"""

    def __init__(
        self,
        client: LLMClient,
        context_manager: ContextManager,
        test_cases: Optional[List[Dict]] = None
    ):
        self.client = client
        self.context_manager = context_manager
        self.test_cases = test_cases or []
        self.results: List[Dict] = []

    def add_test_case(
        self,
        name: str,
        context_size: int,
        prompt_template: str,
        expected_output: Optional[str] = None
    ):
        """添加测试用例"""
        self.test_cases.append({
            "name": name,
            "context_size": context_size,
            "prompt_template": prompt_template,
            "expected_output": expected_output
        })

    def generate_synthetic_context(self, token_count: int, seed_text: str = "The quick brown fox jumps over the lazy dog. ") -> str:
        """生成指定 token 数的合成上下文"""
        target_tokens = token_count
        current_tokens = self.context_manager.count_tokens(seed_text)
        result = seed_text

        while current_tokens < target_tokens:
            result += seed_text
            current_tokens = self.context_manager.count_tokens(result)

        return result

    async def run_test(
        self,
        context_size: int,
        prompt: str,
        max_tokens: int = 500,
        **kwargs
    ) -> Dict:
        """运行单个测试"""
        # 生成合成上下文
        context = self.generate_synthetic_context(context_size)

        # 组装 prompt
        full_prompt = f"""Context (length: {context_size} tokens):
{context}

Question:
{prompt}

Answer:"""

        # 记录开始时间
        import time
        start_time = time.time()

        try:
            # 运行查询
            response = await self.client.query(full_prompt, max_tokens=max_tokens, **kwargs)

            # 计算时间
            elapsed_time = time.time() - start_time

            # 计算 token 使用
            input_tokens = self.context_manager.count_tokens(full_prompt)
            output_tokens = self.context_manager.count_tokens(response)

            return {
                "success": True,
                "context_size": context_size,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": input_tokens + output_tokens,
                "response_time": elapsed_time,
                "response": response,
                "status": "success"
            }
        except Exception as e:
            elapsed_time = time.time() - start_time
            return {
                "success": False,
                "context_size": context_size,
                "error": str(e),
                "response_time": elapsed_time,
                "status": "failed"
            }

    async def run_batch_test(
        self,
        context_sizes: List[int],
        prompt: str,
        **kwargs
    ) -> List[Dict]:
        """批量测试"""
        results = []
        for size in context_sizes:
            result = await self.run_test(size, prompt, **kwargs)
            results.append(result)
        return results

    async def run_all_tests(self, **kwargs) -> List[Dict]:
        """运行所有测试用例"""
        results = []
        for test_case in self.test_cases:
            result = await self.run_test(
                test_case["context_size"],
                test_case["prompt_template"],
                **kwargs
            )
            result["test_name"] = test_case["name"]
            results.append(result)
        return results

    def save_results(self, filepath: str):
        """保存结果到 JSON 文件"""
        import json
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)


def create_log_file(filepath: str = "logs/context_test.log") -> logging.Logger:
    """创建日志记录器"""
    import os

    # 确保日志目录存在
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    # 创建 logger
    logger = logging.getLogger("context_test")
    logger.setLevel(logging.DEBUG)

    # 清除已有的 handler
    logger.handlers.clear()

    # 文件 handler
    file_handler = logging.FileHandler(filepath, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)

    # 格式化
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    file_handler.setFormatter(formatter)

    # 添加 handler
    logger.addHandler(file_handler)

    return logger


def format_token_stats(stats: TokenStats) -> str:
    """格式化 Token 统计信息"""
    return (
        f"Model: {stats.model}\n"
        f"Total Tokens: {stats.total_tokens}\n"
        f"Prompt Tokens: {stats.prompt_tokens}\n"
        f"Completion Tokens: {stats.completion_tokens}\n"
        f"Estimated: {stats.estimated}"
    )
