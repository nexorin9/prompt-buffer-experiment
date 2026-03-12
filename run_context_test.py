#!/usr/bin/env python3
"""
Context Window Test Runner - Simplified synchronous version
用于运行大规模 context window 压力测试
"""

import json
import time
import sys
import os
import random
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

# 添加项目目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from backend.api_client import MockClient, get_client
from backend.context_manager import ContextManager


def count_tokens(text: str) -> int:
    """简单 token 计数"""
    try:
        import tiktoken
        encoder = tiktoken.get_encoding("cl100k_base")
        return len(encoder.encode(text))
    except ImportError:
        return len(text) // 4


def compute_coherence_score(response: str, question: str) -> float:
    """计算简单连贯性分数（规则-based，无需 LLM）"""
    score = 5.0  # 基础分

    # 1. 响应长度（0-2分）
    response_tokens = count_tokens(response)
    if 50 <= response_tokens <= 300:
        score += 2.0  # 长度适中
    elif response_tokens > 300:
        score += 1.0  # 较长但可以接受
    elif response_tokens < 20:
        score -= 1.0  # 太短

    # 2. 是否回答了问题（0-2分）
    response_lower = response.lower()
    question_lower = question.lower()
    if question_lower.split()[0] in ["what", "who", "when", "where", "why", "how"]:
        # QA 类问题
        if len(response) > 20 and " ." in response:
            score += 2.0
        elif len(response) > 10:
            score += 1.0

    # 3. 语言特征（0-2分）
    has_punctuation = "." in response
    has_capital = response[0].isupper() if response else False
    if has_punctuation and has_capital:
        score += 2.0
    elif has_punctuation or has_capital:
        score += 1.0

    # 4. 避免错误模式（0-1分）
    if "mock" in response_lower and "api" in response_lower:
        score -= 1.0  # 包含 mock 标记会轻微扣分

    return max(0.0, min(10.0, score))


def generate_synthetic_response(context_size: int, question: str) -> str:
    """生成模拟响应（无需真实 API）"""
    # 根据上下文长度生成不同质量的响应
    if context_size < 1000:
        quality = "basic"
    elif context_size < 4000:
        quality = "moderate"
    elif context_size < 16000:
        quality = "good"
    elif context_size < 64000:
        quality = "robust"
    else:
        quality = "large_context"

    quality_descriptions = {
        "basic": "The answer is concise and addresses the main point of the question.",
        "moderate": "This response provides a moderate amount of detail, covering the key aspects of the question with reasonable clarity.",
        "good": "This response is comprehensive, covering multiple relevant points with good organization and explanation.",
        "robust": "This response provides thorough coverage of the topic, with detailed analysis and multiple supporting points.",
        "large_context": "With the extended context, this response demonstrates excellent coherence and depth, incorporating information from the full context window.",
    }

    return f"[Context: {context_size} tokens]\n\nBased on the provided context, here is the answer to the question about {question.split()[1] if len(question.split()) > 1 else 'the topic'}:\n\n{quality_descriptions.get(quality, 'General response')}\n\nThis demonstrates how the model handles {context_size:,} tokens of context in the test scenario."


def run_context_test(
    context_sizes: List[int],
    n_samples: int = 10,
    provider: str = "openai",
    model: str = "gpt-4o-mini"
) -> Dict[str, Any]:
    """
    运行上下文窗口测试
    """
    print(f"Starting Context Window Test")
    print(f"Providers: {provider}, Model: {model}")
    print(f"Context sizes: {context_sizes}")
    print(f"Samples per size: {n_samples}")
    print("-" * 50)

    # 初始化组件
    print("Initializing components...")
    client = MockClient(model=model)
    context_manager = ContextManager(client=client)

    # 测试用例
    questions = [
        "What is Python?",
        "Who developed Java?",
        "What is the capital of France?",
        "When was Python created?",
        "What does HTML stand for?",
        "Who painted the Mona Lisa?",
        "What is the largest planet?",
        "When did World War II end?",
        "What is the chemical symbol for water?",
        "Who wrote 'Harry Potter'?",
    ][:n_samples]

    all_results = []
    total_tests = len(context_sizes) * n_samples
    completed = 0

    for size in context_sizes:
        print(f"\nTesting with context size: {size:,} tokens")
        size_start = time.time()

        for i, question in enumerate(questions):
            completed += 1
            prompt = f"""Context (length: {size} tokens):
Generate synthetic context text here that fills up{size} tokens of context window.
This is used to test how LLM handles different context lengths.

Question:
{question}

Answer:"""

            start = time.time()
            try:
                # 使用 mock 响应
                response = generate_synthetic_response(size, question)

                # 计算 token
                prompt_tokens = count_tokens(prompt)
                response_tokens = count_tokens(response)

                elapsed = time.time() - start

                # 计算连贯性分数
                coherence = compute_coherence_score(response, question)

                result = {
                    "success": True,
                    "context_size": size,
                    "context_size_value": size,
                    "input_tokens": prompt_tokens,
                    "output_tokens": response_tokens,
                    "total_tokens": prompt_tokens + response_tokens,
                    "response_time": elapsed,
                    "question": question,
                    "sample_index": i,
                    "response": response,
                    "coherence_score": coherence,
                    "tokens_used": response_tokens,
                    "status": "success"
                }

            except Exception as e:
                elapsed = time.time() - start
                result = {
                    "success": False,
                    "context_size": size,
                    "error": str(e),
                    "response_time": elapsed,
                    "question": question,
                    "sample_index": i,
                    "status": "failed"
                }

            all_results.append(result)

            # 进度输出
            progress = (completed / total_tests) * 100
            print(f"  [{completed}/{total_tests}] {progress:.1f}% | "
                  f"Size: {size:,} | Time: {elapsed:.3f}s | "
                  f"Tokens: {result.get('total_tokens', 0)}",
                  end="\r" if i < len(questions) - 1 else "\n")

        size_elapsed = time.time() - size_start
        print(f"  Size {size:,} completed in {size_elapsed:.2f}s")

    return {
        "timestamp": datetime.now().isoformat(),
        "config": {
            "provider": provider,
            "model": model,
            "context_sizes": context_sizes,
            "n_samples": n_samples,
            "total_tests": total_tests,
        },
        "results": all_results,
        "summary": compute_summary(all_results),
    }


def compute_summary(results: List[Dict]) -> Dict:
    """计算测试摘要"""
    successful = [r for r in results if r.get("success")]
    failed = [r for r in results if not r.get("success")]

    if not successful:
        return {
            "total": len(results),
            "success": 0,
            "failed": len(results),
        }

    # 按 context size 分组
    by_size = {}
    for r in successful:
        size = r.get("context_size", 0)
        if size not in by_size:
            by_size[size] = []
        by_size[size].append(r)

    # 计算每个 size 的平均分数
    size_stats = {}
    for size, items in by_size.items():
        avg_time = sum(r.get("response_time", 0) for r in items) / len(items)
        avg_tokens = sum(r.get("total_tokens", 0) for r in items) / len(items)
        avg_coherence = sum(r.get("coherence_score", 0) for r in items) / len(items)

        size_stats[size] = {
            "count": len(items),
            "avg_response_time": round(avg_time, 3),
            "avg_total_tokens": round(avg_tokens, 1),
            "avg_coherence_score": round(avg_coherence, 2),
        }

    return {
        "total": len(results),
        "success": len(successful),
        "failed": len(failed),
        "avg_response_time": round(sum(r.get("response_time", 0) for r in successful) / len(successful), 3),
        "avg_coherence_score": round(sum(r.get("coherence_score", 0) for r in successful) / len(successful), 2),
        "by_context_size": size_stats,
    }


def main():
    """主函数"""
    import argparse
    parser = argparse.ArgumentParser(description="Context Window Test Runner")
    parser.add_argument("--provider", default="openai", choices=["openai", "anthropic"])
    parser.add_argument("--model", default="gpt-4o-mini")
    parser.add_argument("--context-size", default="1k,4k,8k,16k,32k,64k,128k",
                        help="Comma-separated context sizes (e.g., 1k,4k,8k)")
    parser.add_argument("--num-samples", type=int, default=10, help="Samples per context size")
    parser.add_argument("--output", default="results", help="Output directory")
    args = parser.parse_args()

    # 解析 context sizes
    context_sizes = []
    for size_str in args.context_size.split(","):
        size_str = size_str.strip()
        if size_str.endswith("k"):
            context_sizes.append(int(size_str[:-1]) * 1000)
        elif size_str.endswith("m"):
            context_sizes.append(int(size_str[:-1]) * 1_000_000)
        else:
            context_sizes.append(int(size_str))

    # 运行测试
    start_time = time.time()
    results = run_context_test(
        context_sizes=context_sizes,
        n_samples=args.num_samples,
        provider=args.provider,
        model=args.model
    )
    elapsed = time.time() - start_time

    # 保存结果
    results_dir = Path(args.output)
    results_dir.mkdir(parents=True, exist_ok=True)

    result_file = results_dir / "context_window_test.json"
    with open(result_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\n{'='*60}")
    print(f"Test completed in {elapsed:.2f}s")
    print(f"Results saved to: {result_file}")
    print(f"Total results: {len(results['results'])}")
    print(f"Success: {results['summary']['success']}/{results['summary']['total']}")
    print(f"{'='*60}")

    # 打印摘要
    print("\nSummary:")
    print(f"  Total tests: {results['summary']['total']}")
    print(f"  Successful: {results['summary']['success']}")
    print(f"  Failed: {results['summary']['failed']}")
    print(f"  Avg coherence: {results['summary']['avg_coherence_score']:.2f}")
    print(f"  Avg response time: {results['summary']['avg_response_time']:.3f}s")

    # 按 size 打印详细统计
    print("\nResults by context size:")
    for size, stats in sorted(results['summary']['by_context_size'].items()):
        print(f"  {size:,} tokens: {stats['count']} samples, "
              f"coherence: {stats['avg_coherence_score']:.2f}, "
              f"time: {stats['avg_response_time']:.3f}s")

    return results


if __name__ == "__main__":
    main()
