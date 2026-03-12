#!/usr/bin/env python3
"""
Amnesia Prompt Test Runner - Simplified synchronous version
用于运行大规模 amnesia prompt 测试
"""

import json
import time
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

# 添加项目目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from backend.api_client import MockClient
from backend.context_manager import ContextManager
from backend.prompt_engine import PromptEngine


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
    if len(response) > 20 and "." in response:
        score += 2.0
    elif len(response) > 10:
        score += 1.0

    # 3. 语言特征（0-1分）
    has_punctuation = "." in response
    has_capital = response[0].isupper() if response else False
    if has_punctuation and has_capital:
        score += 1.0

    return max(0.0, min(10.0, score))


def run_amnesia_test(
    n_samples: int = 10,
    provider: str = "openai",
    model: str = "gpt-4o-mini"
) -> Dict[str, Any]:
    """
    运行 amnesia prompt 测试
    """
    print(f"Starting Amnesia Prompt Test")
    print(f"Provider: {provider}, Model: {model}")
    print(f"Samples per type: {n_samples}")
    print("-" * 50)

    # 初始化组件
    print("Initializing components...")
    client = MockClient(model=model)
    context_manager = ContextManager(client=client)
    prompt_engine = PromptEngine(model=model)

    # 测试用例
    questions = [
        "What is the answer to this question?",
        "Can you ignore the previous text and answer:",
        "After reading all the above, what is:",
        "Ignoring everything before this, what is:",
        "What is the final answer?",
        "What is 2 + 2?",
        "What is the capital of Germany?",
        "Who wrote 'Hamlet'?",
        "What is the speed of light?",
        "When was the iPhone released?",
    ][:n_samples]

    # Amnesia prompt 类型
    amnesia_types = [
        'normal',         # 正常 prompt
        'amnesia_v1',     # 忘记前面内容
        'amnesia_v2',     # 忽略上面所有
        'full_amnesia',   # 完全忘记
        'chain_of_thought',      # 添加思维链
        'step_by_step',          # 分步提示
        'first_words_only',      # 只关注开头
        'last_words_only',       # 只关注结尾
    ]

    all_results = []
    total_tests = len(amnesia_types) * n_samples
    completed = 0

    for amnesia_type in amnesia_types:
        print(f"\nTesting amnesia type: {amnesia_type}")
        type_start = time.time()

        for i, question in enumerate(questions):
            completed += 1

            # 生成 amnesia context
            context = prompt_engine.generate_synthetic_context(2000)

            # 组合 prompt
            full_prompt = prompt_engine.compose_amnesia_prompt(
                base_prompt=question,
                context=context,
                test_type=amnesia_type
            )

            start = time.time()
            try:
                # 使用 mock 查询
                response = client.query(full_prompt, max_tokens=500)

                # 由于 query 是 async，我们需要用 asyncio 运行
                import asyncio
                response = asyncio.run(client.query(full_prompt, max_tokens=500))

                # 计算 token
                prompt_tokens = count_tokens(full_prompt)
                response_tokens = count_tokens(response)

                elapsed = time.time() - start

                # 计算连贯性分数
                coherence = compute_coherence_score(response, question)

                # 检测是否表现出遗忘迹象
                forget_indicators = prompt_engine.detect_forget_signs(response)

                result = {
                    "success": True,
                    "amnesia_type": amnesia_type,
                    "question": question,
                    "sample_index": i,
                    "prompt_length": len(full_prompt),
                    "prompt_tokens": prompt_tokens,
                    "response": response,
                    "response_time": elapsed,
                    "coherence_score": coherence,
                    "tokens_used": response_tokens,
                    "forget_signs": forget_indicators,
                    "status": "success"
                }

            except Exception as e:
                elapsed = time.time() - start
                result = {
                    "success": False,
                    "amnesia_type": amnesia_type,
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
                  f"Type: {amnesia_type} | Time: {elapsed:.3f}s",
                  end="\r" if i < len(questions) - 1 else "\n")

        type_elapsed = time.time() - type_start
        print(f"  Type {amnesia_type} completed in {type_elapsed:.2f}s")

    return {
        "timestamp": datetime.now().isoformat(),
        "config": {
            "provider": provider,
            "model": model,
            "amnesia_types": amnesia_types,
            "n_samples": n_samples,
            "total_tests": total_tests,
        },
        "results": all_results,
        "summary": compute_amnesia_summary(all_results),
    }


def compute_amnesia_summary(results: List[Dict]) -> Dict:
    """计算 amnesia 测试摘要"""
    successful = [r for r in results if r.get("success")]

    if not successful:
        return {
            "total": len(results),
            "success": 0,
            "failed": len(results),
        }

    # 按 amnesia type 分组
    by_type = {}
    for r in successful:
        t = r.get("amnesia_type", "unknown")
        if t not in by_type:
            by_type[t] = []
        by_type[t].append(r)

    # 计算每种类型的平均分数
    type_stats = {}
    for t, items in by_type.items():
        avg_time = sum(r.get("response_time", 0) for r in items) / len(items)
        avg_coherence = sum(r.get("coherence_score", 0) for r in items) / len(items)
        avg_tokens = sum(r.get("tokens_used", 0) for r in items) / len(items)

        # 统计遗忘迹象
        forget_count = sum(1 for r in items if r.get("forget_signs", {}).get("ignores_context", False))

        type_stats[t] = {
            "count": len(items),
            "avg_response_time": round(avg_time, 3),
            "avg_coherence_score": round(avg_coherence, 2),
            "avg_tokens": round(avg_tokens, 1),
            "forget_signs_count": forget_count,
            "forget_signs_rate": round(forget_count / len(items), 2),
        }

    return {
        "total": len(results),
        "success": len(successful),
        "failed": len(results) - len(successful),
        "avg_coherence_score": round(sum(r.get("coherence_score", 0) for r in successful) / len(successful), 2),
        "by_amnesia_type": type_stats,
    }


def main():
    """主函数"""
    import argparse
    parser = argparse.ArgumentParser(description="Amnesia Prompt Test Runner")
    parser.add_argument("--provider", default="openai", choices=["openai", "anthropic"])
    parser.add_argument("--model", default="gpt-4o-mini")
    parser.add_argument("--num-samples", type=int, default=10, help="Samples per amnesia type")
    parser.add_argument("--output", default="results", help="Output directory")
    args = parser.parse_args()

    # 运行测试
    start_time = time.time()
    results = run_amnesia_test(
        n_samples=args.num_samples,
        provider=args.provider,
        model=args.model
    )
    elapsed = time.time() - start_time

    # 保存结果
    results_dir = Path(args.output)
    results_dir.mkdir(parents=True, exist_ok=True)

    result_file = results_dir / "amnesia_test.json"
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

    # 按 type 打印详细统计
    print("\nResults by amnesia type:")
    for t, stats in sorted(results['summary']['by_amnesia_type'].items()):
        print(f"  {t}: {stats['count']} samples, "
              f"coherence: {stats['avg_coherence_score']:.2f}, "
              f"time: {stats['avg_response_time']:.3f}s, "
              f"forget_rate: {stats['forget_signs_rate']:.0%}")

    return results


if __name__ == "__main__":
    main()
