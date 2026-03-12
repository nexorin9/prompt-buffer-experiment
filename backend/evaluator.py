"""
Evaluator Module
响应质量评估模块，包括 LLM-judged metrics 和外部 metrics。
"""

import re
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import tiktoken

from backend.api_client import LLMClient, OpenAIClient


@dataclass
class EvaluationResult:
    """评估结果"""
    score: float
    metrics: Dict[str, float]
    details: Dict[str, str]
    model_used: str = ""


@dataclass
class ResponseMetrics:
    """响应指标"""
    length_chars: int
    length_words: int
    length_tokens: int
    sentence_count: int
    avg_sentence_length: float
    unique_word_ratio: float
    stop_word_ratio: float


class ResponseEvaluator:
    """响应评估器：评估 LLM 生成响应的质量"""

    def __init__(
        self,
        client: Optional[LLMClient] = None,
        model: str = "gpt-4o-mini"
    ):
        self.client = client
        self.model = model
        self._encoder = None

    def _get_encoder(self):
        """获取 tiktoken 编码器"""
        if self._encoder is None:
            try:
                self._encoder = tiktoken.encoding_for_model(self.model)
            except KeyError:
                self._encoder = tiktoken.get_encoding("cl100k_base")
        return self._encoder

    def count_tokens(self, text: str) -> int:
        """计算文本 token 数"""
        return len(self._get_encoder().encode(text))

    # ===== LLM 裁决方法 =====

    async def evaluate_with_llm(
        self,
        question: str,
        response: str,
        reference: Optional[str] = None,
        criteria: str = "general"
    ) -> EvaluationResult:
        """
        使用 LLM 进行裁决评估
        :param question: 原始问题
        :param response: 待评估响应
        :param reference: 参考答案（可选）
        :param criteria: 评估标准（'general', 'factual', 'coherent', 'concise'）
        :return: EvaluationResult
        """
        if not self.client:
            return self._default_evaluation(response)

        # 根据标准选择提示模板
        prompt_template = self._get_evaluator_prompt(criteria)

        if reference:
            prompt = prompt_template.format(
                question=question,
                response=response,
                reference=reference
            )
        else:
            prompt = prompt_template.format(
                question=question,
                response=response,
                reference="No reference provided"
            )

        try:
            # 调用 LLM 裁决
            llm_response = await self.client.query(prompt, max_tokens=500)

            # 解析响应
            score, details = self._parse_llm_evaluation(llm_response)

            return EvaluationResult(
                score=score,
                metrics={},
                details=details,
                model_used=self.client.get_model_name()
            )
        except Exception as e:
            return self._default_evaluation(response, error=str(e))

    def _get_evaluator_prompt(self, criteria: str) -> str:
        """获取评估器提示模板"""
        base_prompt = """You are an expert evaluator assessing the quality of AI model responses.

Question: {question}
Response: {response}
Reference (for comparison): {reference}

Please evaluate the response based on the following criteria and provide:
1. A score from 0 to 10
2. Brief explanation

Evaluate on these aspects:
- Relevance to the question
- Accuracy (if reference provided)
- Coherence and clarity
- Completeness
"""

        if criteria == "factual":
            return base_prompt + "\n\nFocus on factual accuracy and correctness."
        elif criteria == "coherent":
            return base_prompt + "\n\nFocus on coherence, logical flow, and clarity."
        elif criteria == "concise":
            return base_prompt + "\n\nFocus on conciseness and directness."
        else:
            return base_prompt

    def _parse_llm_evaluation(self, response: str) -> Tuple[float, Dict[str, str]]:
        """解析 LLM 评估响应"""
        score = 5.0  # 默认分数
        details = {}

        # 尝试提取分数（格式：Score: 8/10 或 Score: 8）
        score_match = re.search(r'score[:\s]*([\d.]+)(?:/10)?', response, re.IGNORECASE)
        if score_match:
            try:
                score = float(score_match.group(1))
                if score > 10:
                    score = score / 10 * 10  # 处理非标准格式
            except ValueError:
                pass

        # 提取解释
        explanation_match = re.search(r' explanation[:\s]*([\s\S]+)', response, re.IGNORECASE)
        if explanation_match:
            details["explanation"] = explanation_match.group(1).strip()
        else:
            details["explanation"] = response

        # 限制分数范围
        score = max(0.0, min(10.0, score))

        return score, details

    def _default_evaluation(self, response: str, error: str = "") -> EvaluationResult:
        """默认评估（当无法调用 LLM 时）"""
        metrics = self.analyze_response(response)

        # 基础评分逻辑
        score = 5.0
        if metrics.length_tokens > 0 and metrics.length_tokens < 50:
            score -= 1  # 太短扣分
        if metrics.length_tokens > 1000:
            score -= 1  # 太长扣分
        if metrics.unique_word_ratio > 0.8:
            score += 1  # 词汇丰富加分

        score = max(0.0, min(10.0, score))

        return EvaluationResult(
            score=score,
            metrics={
                "length_tokens": metrics.length_tokens,
                "unique_word_ratio": metrics.unique_word_ratio
            },
            details={
                "note": "Default evaluation (LLM unavailable)",
                "error": error
            }
        )

    # ===== 独立评估方法 =====

    def coherence_score(
        self,
        response: str,
        question: Optional[str] = None
    ) -> EvaluationResult:
        """
        评估回答连贯性
        :param response: 回答文本
        :param question: 原始问题（可选）
        :return: 连贯性评估结果
        """
        # 使用 LLM 裁决
        if self.client:
            return self.evaluate_with_llm(
                question or "No question provided",
                response,
                criteria="coherent"
            )

        # 无 LLM 时使用规则评分
        score = self._compute_coherence_score(response)
        return EvaluationResult(
            score=score,
            metrics={"coherence_score": score},
            details={
                "note": "Rule-based evaluation (LLM unavailable)",
                "score_breakdown": self._coherence_breakdown(response)
            }
        )

    def _compute_coherence_score(self, text: str) -> float:
        """计算连贯性分数（规则-based）"""
        score = 5.0  # 基础分

        # 1. 段落结构（0-2分）
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        if len(paragraphs) >= 2 and len(text) > 100:
            score += 1  # 多段落结构良好
        elif len(paragraphs) == 1 and len(text) > 50:
            score += 0.5  # 单段落但长度足够

        # 2. 连接词使用（0-1分）
        connectors = ['however', 'therefore', 'moreover', 'furthermore', 'nevertheless',
                      ' consequently', 'Additionally', 'In addition', 'On the other hand']
        connector_count = sum(text.lower().count(c) for c in connectors)
        if connector_count >= 3:
            score += 1
        elif connector_count >= 1:
            score += 0.5

        # 3. 代词一致性（0-1分）
        pronouns = ['it', 'this', 'that', 'these', 'those']
        pronoun_count = sum(text.lower().count(p) for p in pronouns)
        if pronoun_count >= 5:
            score += 1

        # 4. 逻辑连接（0-1分）
        logical_patterns = [
            r'first.*last',
            r'for example.*:',
            r'such as',
            r'thus',
            r'as a result'
        ]
        pattern_count = sum(1 for p in logical_patterns if re.search(p, text.lower()))
        if pattern_count >= 2:
            score += 1

        return max(0.0, min(10.0, score))

    def _coherence_breakdown(self, text: str) -> Dict[str, float]:
        """连贯性评分分解"""
        return {
            "paragraph_structure": 1.0 if '\n\n' in text else 0.0,
            "connective_words": 1.0 if any(c in text.lower() for c in ['however', 'therefore']) else 0.0,
            "pronoun_usage": 1.0 if sum(text.lower().count(p) for p in ['it', 'this', 'that']) >= 3 else 0.0
        }

    def factual_accuracy(
        self,
        response: str,
        ground_truth: str
    ) -> EvaluationResult:
        """
        评估事实准确性
        :param response: 回答
        :param ground_truth: 真实答案
        :return: 事实准确性评估
        """
        if self.client:
            return self.evaluate_with_llm(
                "Compare these two answers",
                response,
                reference=ground_truth,
                criteria="factual"
            )

        # 无 LLM 时使用简单字符串相似度
        score = self._compute_factual_similarity(response, ground_truth)
        return EvaluationResult(
            score=score,
            metrics={"similarity": score},
            details={
                "note": "Rule-based evaluation (LLM unavailable)"
            }
        )

    def _compute_factual_similarity(self, text1: str, text2: str) -> float:
        """计算 factual 相似度（简单版）"""
        # 统一大小写
        t1, t2 = text1.lower(), text2.lower()

        # 计算 n-gram 重叠
        def get_ngrams(text, n=2):
            words = re.findall(r'\w+', text)
            return set(' '.join(words[i:i+n]) for i in range(len(words)-n+1))

        ngrams1 = get_ngrams(t1)
        ngrams2 = get_ngrams(t2)

        if not ngrams1 or not ngrams2:
            return 0.5

        overlap = len(ngrams1 & ngrams2)
        union = len(ngrams1 | ngrams2)

        return overlap / union if union > 0 else 0

    def length_analysis(self, response: str) -> ResponseMetrics:
        """
        分析回答长度
        :param response: 回答文本
        :return: 长度分析指标
        """
        # 字符数
        length_chars = len(response)

        # 单词数
        words = re.findall(r'\w+', response)
        length_words = len(words)

        # Token 数
        length_tokens = self.count_tokens(response)

        # 句子数
        sentences = re.split(r'[.!?]+', response)
        sentences = [s.strip() for s in sentences if s.strip()]
        sentence_count = len(sentences)

        # 平均句子长度
        avg_sentence_length = length_words / sentence_count if sentence_count > 0 else 0

        # 独特单词比率
        unique_words = set(words)
        unique_word_ratio = len(unique_words) / length_words if length_words > 0 else 0

        # 停用词比率
        stop_words = {'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for', 'from',
                      'has', 'he', 'in', 'is', 'it', 'its', 'of', 'on', 'that', 'the',
                      'to', 'was', 'were', 'will', 'with', 'this', 'have', 'has', 'had'}
        stop_word_count = sum(1 for w in words if w.lower() in stop_words)
        stop_word_ratio = stop_word_count / length_words if length_words > 0 else 0

        return ResponseMetrics(
            length_chars=length_chars,
            length_words=length_words,
            length_tokens=length_tokens,
            sentence_count=sentence_count,
            avg_sentence_length=round(avg_sentence_length, 2),
            unique_word_ratio=round(unique_word_ratio, 3),
            stop_word_ratio=round(stop_word_ratio, 3)
        )

    def token_efficiency(
        self,
        response: str,
        question: Optional[str] = None,
        expected_response: Optional[str] = None
    ) -> EvaluationResult:
        """
        计算 token 使用效率
        :param response: 回答
        :param question: 问题（可选）
        :param expected_response: 期望回答（可选）
        :return: Token 效率评估
        """
        # 计算 token 数
        response_tokens = self.count_tokens(response)
        question_tokens = self.count_tokens(question or "")

        # 效率分数（基于长度和内容质量）
        score = self._compute_token_efficiency_score(response, response_tokens)

        return EvaluationResult(
            score=score,
            metrics={
                "response_tokens": response_tokens,
                "question_tokens": question_tokens,
                "total_tokens": response_tokens + question_tokens
            },
            details={
                "response_length": len(response),
                "token_efficiency": f"{score:.2f}/10"
            }
        )

    def _compute_token_efficiency_score(self, response: str, tokens: int) -> float:
        """计算 token 效率分数"""
        # 基础分
        score = 5.0

        # 太短（< 20 tokens）扣分
        if tokens < 20:
            score -= 2
        # 太长（> 500 tokens）扣分
        elif tokens > 500:
            score -= 2
        # 适中长度（50-200 tokens）加分
        elif 50 <= tokens <= 200:
            score += 2

        # 内容密度加分
        words = re.findall(r'\w+', response)
        if len(words) > 0:
            word_token_ratio = len(words) / tokens
            if word_token_ratio > 0.8:  # 信息密度高
                score += 1.5
            elif word_token_ratio > 0.6:
                score += 0.5

        return max(0.0, min(10.0, score))

    # ===== 综合评估 =====

    async def full_evaluation(
        self,
        question: str,
        response: str,
        reference: Optional[str] = None
    ) -> Dict[str, EvaluationResult]:
        """
        完整评估（所有指标）
        :param question: 问题
        :param response: 回答
        :param reference: 参考答案（可选）
        :return: 所有评估结果字典
        """
        results = {}

        # 连贯性
        results["coherence"] = await self.evaluate_with_llm(
            question, response, reference, criteria="coherent"
        )

        # 事实准确性
        if reference:
            results["factual"] = self.factual_accuracy(response, reference)

        # 长度分析
        results["length"] = self.length_analysis(response)

        # Token 效率
        results["efficiency"] = self.token_efficiency(response, question, reference)

        return results

    def compute_overall_score(self, evaluation_results: Dict[str, EvaluationResult]) -> float:
        """
        计算综合得分
        :param evaluation_results: 各项评估结果
        :return: 综合得分（0-10）
        """
        if not evaluation_results:
            return 0.0

        weights = {
            "coherence": 0.3,
            "factual": 0.3,
            "efficiency": 0.2,
            "length": 0.2
        }

        total_score = 0.0
        for key, result in evaluation_results.items():
            weight = weights.get(key, 0.1)
            total_score += result.score * weight

        return round(total_score, 2)

    # ===== 辅助方法 =====

    def extract_key_points(self, response: str, n: int = 5) -> List[str]:
        """提取响应中的关键要点"""
        sentences = re.split(r'[.!?]+', response)
        sentences = [s.strip() for s in sentences if s.strip() and len(s) > 20]

        # 简单按长度排序
        sentences.sort(key=len, reverse=True)

        return sentences[:n]

    def detect_hallucinations(self, response: str) -> Dict[str, List[str]]:
        """
        检测潜在的幻觉迹象（规则-based）
        :param response: 回答
        :return: 幻觉迹象字典
        """
        hallucination_indicators = {
            "overly_specific_numbers": [],
            "absolute_claims": [],
            " tempList": [],
            "vague_references": []
        }

        # 过度具体的数字
        number_pattern = r'\b\d{3,}\b'
        numbers = re.findall(number_pattern, response)
        if len(numbers) > 3:
            hallucination_indicators["overly_specific_numbers"] = numbers[:5]

        # 绝对化声明
        absolute_patterns = [
            r'always\s+\w+',
            r'never\s+\w+',
            r'completely\s+\w+',
            r'absolutely\s+\w+'
        ]
        for pattern in absolute_patterns:
            matches = re.findall(pattern, response.lower())
            if matches:
                hallucination_indicators["absolute_claims"].extend(matches[:3])

        # 模糊引用
        vague_patterns = [r'they say', r'some people', r'many believe', r'it is known']
        for pattern in vague_patterns:
            if re.search(pattern, response.lower()):
                hallucination_indicators["vague_references"].append(pattern)

        return hallucination_indicators
