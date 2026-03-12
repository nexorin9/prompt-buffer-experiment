"""
FastAPI Backend Service
提供 REST API 服务，支持交互式测试和结果查询。
"""

import os
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path
import json
import asyncio
import threading

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field


# 添加项目根目录到路径
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.api_client import get_client, LLMClient, OpenAIClient, AnthropicClient
from backend.context_manager import ContextManager, ContextWindowTestRunner
from backend.prompt_engine import PromptEngine
from backend.evaluator import ResponseEvaluator
from backend.data_loader import DataLoader


# FastAPI 应用
app = FastAPI(
    title="Prompt-Buffer Experiment API",
    description="API for LLM Context Window and Amnesia Testing",
    version="1.0.0"
)

# 静态文件目录
app.mount("/static", StaticFiles(directory="frontend"), name="static")


# Pydantic 模型
class TestRequest(BaseModel):
    provider: str = "openai"
    model: Optional[str] = None
    context_sizes: List[int] = Field(default=[1000, 4000, 8000])
    amnesia: bool = False
    num_samples: int = Field(default=5, ge=1, le=50)
    dataset: str = "squad"


class TestStatus(BaseModel):
    test_id: str
    status: str = "pending"  # pending, running, completed, failed
    progress: int = 0
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    results: Optional[Dict] = None
    error: Optional[str] = None


class StatsResponse(BaseModel):
    total_tests: int
    successful_tests: int
    failed_tests: int
    avg_response_time: float
    last_test: Optional[str] = None


# 内存存储
test_results: Dict[str, Dict] = {}
test_status: Dict[str, TestStatus] = {}
test_history: List[Dict] = []
test_lock = asyncio.Lock()


# 工具函数
def load_results_from_file(filepath: str = "results") -> List[Dict]:
    """从文件加载结果"""
    results = []
    results_dir = Path(filepath)

    if results_dir.exists():
        for file in results_dir.glob("*.json"):
            try:
                with open(file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        results.extend(data)
                    elif isinstance(data, dict):
                        results.append(data)
            except Exception:
                continue

    return results


def get_test_id() -> str:
    """生成测试 ID"""
    return f"test_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{os.urandom(4).hex()}"


# API 路由
@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "Prompt-Buffer Experiment API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "alive", "timestamp": datetime.now().isoformat()}


@app.post("/api/test")
async def run_test(
    request: TestRequest,
    background_tasks: BackgroundTasks
):
    """
    触发测试执行
    返回测试 ID，实际测试在后台运行
    """
    test_id = get_test_id()

    # 初始化测试状态
    test_status[test_id] = TestStatus(
        test_id=test_id,
        status="pending",
        progress=0,
        started_at=datetime.now().isoformat()
    )

    # 后台运行测试
    background_tasks.add_task(run_test_background, test_id, request)

    return {
        "test_id": test_id,
        "status": "started",
        "message": f"Test '{test_id}' has started in the background"
    }


async def run_test_background(test_id: str, request: TestRequest):
    """后台运行测试"""
    test_status[test_id].status = "running"

    try:
        # 初始化客户端
        provider = request.provider
        model = request.model or ('gpt-4o-mini' if provider == 'openai' else 'claude-3-5-sonnet')

        client = get_client(provider=provider, model=model)
        context_manager = ContextManager(client=client)
        prompt_engine = PromptEngine(model=model)
        evaluator = ResponseEvaluator(client=client)
        data_loader = DataLoader()

        runner = ContextWindowTestRunner(
            client=client,
            context_manager=context_manager
        )

        # 运行测试
        if request.amnesia:
            # Amnesia 测试
            results = await simulate_amnesia_test(request, client, context_manager)
        else:
            # 上下文窗口测试
            results = await simulate_context_test(request, client, context_manager, runner)

        # 保存结果
        test_results[test_id] = {
            "test_id": test_id,
            "timestamp": datetime.now().isoformat(),
            "config": request.dict(),
            "results": results
        }

        # 更新测试状态
        test_status[test_id].status = "completed"
        test_status[test_id].progress = 100
        test_status[test_id].completed_at = datetime.now().isoformat()
        test_status[test_id].results = results

        # 添加到历史
        test_history.append({
            "test_id": test_id,
            "timestamp": datetime.now().isoformat(),
            "provider": request.provider,
            "amnesia": request.amnesia,
            "num_samples": request.num_samples
        })

    except Exception as e:
        test_status[test_id].status = "failed"
        test_status[test_id].error = str(e)
        test_status[test_id].completed_at = datetime.now().isoformat()


async def simulate_context_test(request: TestRequest, client, context_manager, runner):
    """模拟上下文测试"""
    results = []
    total_tasks = len(request.context_sizes) * request.num_samples

    for i, size in enumerate(request.context_sizes):
        for j in range(request.num_samples):
            # 模拟测试（实际应该调用 runner.run_test）
            result = await runner.run_test(
                context_size=size,
                prompt=f"Test question {j+1}",
                max_tokens=500
            )
            result['context_size_value'] = size
            results.append(result)

            # 更新进度
            progress = int(((i * request.num_samples + j + 1) / total_tasks) * 100)
            if test_id := next((k for k, v in test_status.items() if v.status == "running"), None):
                test_status[test_id].progress = progress

    return results


async def simulate_amnesia_test(request: TestRequest, client, context_manager):
    """模拟 Amnesia 测试"""
    results = []
    amnesia_types = ['normal', 'amnesia_v1', 'amnesia_v2', 'full_amnesia']
    total_tasks = len(amnesia_types) * request.num_samples

    for i, amnesia_type in enumerate(amnesia_types):
        for j in range(request.num_samples):
            # 生成测试提示
            context = context_manager.generate_synthetic_context(2000)
            full_prompt = f"Context (length: 2000 tokens):\n{context}\n\nQuestion:\nTest question {j+1}\n\nAnswer:"

            start_time = client.count_tokens(full_prompt)

            try:
                response = await client.query(full_prompt, max_tokens=500)
                elapsed = 0.5  # 模拟时间

                result = {
                    "success": True,
                    "amnesia_type": amnesia_type,
                    "prompt_length": len(full_prompt),
                    "response": response,
                    "response_time": elapsed,
                    "tokens_used": context_manager.count_tokens(response),
                }
            except Exception as e:
                elapsed = 0.5
                result = {
                    "success": False,
                    "amnesia_type": amnesia_type,
                    "error": str(e),
                    "response_time": elapsed,
                }

            results.append(result)
            progress = int(((i * request.num_samples + j + 1) / total_tasks) * 100)
            if test_id := next((k for k, v in test_status.items() if v.status == "running"), None):
                test_status[test_id].progress = progress

    return results


# Results API
@app.get("/api/results")
async def get_results(test_id: Optional[str] = None):
    """获取测试结果"""
    if test_id:
        if test_id not in test_results:
            raise HTTPException(status_code=404, detail=f"Test '{test_id}' not found")
        return test_results[test_id]

    return {
        "tests": list(test_results.values()),
        "total": len(test_results)
    }


@app.get("/api/results/history")
async def get_results_history():
    """获取历史测试记录"""
    return {
        "history": test_history,
        "total": len(test_history)
    }


# Stats API
@app.get("/api/stats")
async def get_stats():
    """获取统计信息"""
    # 从文件加载额外结果
    file_results = load_results_from_file()

    total_tests = len(test_results) + len(file_results)
    successful = sum(1 for r in test_results.values() if r.get('results') and any(res.get('success') for res in r.get('results', [])))

    # 计算平均响应时间
    all_times = []
    for result in test_results.values():
        if 'results' in result:
            for res in result['results']:
                if res.get('response_time'):
                    all_times.append(res['response_time'])

    avg_time = sum(all_times) / len(all_times) if all_times else 0

    last_test = None
    if test_history:
        last_test = test_history[-1]['timestamp']

    return StatsResponse(
        total_tests=total_tests,
        successful_tests=successful,
        failed_tests=total_tests - successful,
        avg_response_time=round(avg_time, 3),
        last_test=last_test
    )


# Clear API
@app.post("/api/clear")
async def clear_results(confirm: bool = False):
    """清除历史结果"""
    if not confirm:
        return {"message": "Confirm delete by setting confirm=true"}

    test_results.clear()
    test_history.clear()
    test_status.clear()

    return {"message": "All results cleared"}


@app.delete("/api/results/{test_id}")
async def delete_test(test_id: str):
    """删除单个测试记录"""
    if test_id not in test_results:
        raise HTTPException(status_code=404, detail=f"Test '{test_id}' not found")

    del test_results[test_id]

    # 从历史中移除
    test_history[:] = [h for h in test_history if h.get('test_id') != test_id]

    return {"message": f"Test '{test_id}' deleted"}


# Results file API
@app.get("/api/results/file/{filename}")
async def get_result_file(filename: str):
    """获取结果文件"""
    filepath = Path("results") / filename

    if not filepath.exists():
        raise HTTPException(status_code=404, detail=f"File '{filename}' not found")

    return FileResponse(filepath)


# Frontend page
@app.get("/api/page")
async def get_page():
    """返回前端页面"""
    index_path = Path("frontend") / "index.html"
    if index_path.exists():
        with open(index_path, 'r', encoding='utf-8') as f:
            return f.read()
    return {"message": "Frontend not found"}


# Error handlers
@app.exception_handler(404)
async def not_found(request, exc):
    return JSONResponse(status_code=404, content={"detail": "Not found"})


@app.exception_handler(500)
async def server_error(request, exc):
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


# Startup event
@app.on_event("startup")
async def startup_event():
    """应用启动时的初始化"""
    # 确保目录存在
    Path("results").mkdir(parents=True, exist_ok=True)
    Path("logs").mkdir(parents=True, exist_ok=True)

    # 从文件加载已有结果
    global test_results
    test_results = {k: v for k, v in test_results.items()}  # 可以扩展为从文件加载


# Main
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
