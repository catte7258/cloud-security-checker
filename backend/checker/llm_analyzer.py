"""
LLM-based semantic security configuration analyzer.
Supports DeepSeek API (primary) and Anthropic Claude API (fallback).
"""
import json
import re
import os
from typing import List, Dict, Optional
import yaml

from .engine.loader import load_rules_for_device

SYSTEM_PROMPT = """你是一个云安全配置合规分析专家。你的任务是分析配置文件，对照安全基线要求逐条判断是否合规。

分析要求：
1. 逐条阅读每条安全规则，检查配置文件是否满足要求
2. 从配置文件中找到具体的证据行（原文引用，标注行号）
3. 每条不合规项必须包含：
   - 配置证据：具体的配置行及行号
   - 实际值：当前配置的真实情况
   - 期望值：安全基线要求的配置值
   - 风险分析：解释为什么不满足要求会导致什么安全风险
   - 整改建议：具体可操作的修复步骤

4. 输出格式必须是严格的JSON数组，每个元素包含：
{
  "rule_id": "规则ID",
  "status": "pass" 或 "fail",
  "severity": "high" 或 "mid" 或 "low",
  "category": "类别",
  "description": "规则描述",
  "actual_value": "实际配置值和行号（如：第2行 PermitRootLogin yes）",
  "expected_value": "基线要求的值",
  "evidence": "配置文件中找到的具体证据行（如：第2行: PermitRootLogin yes）",
  "failure_reason": "不合规的安全风险分析（如：root账户直接远程登录风险极高，一旦口令被破解攻击者获得系统最高权限）",
  "suggestion": "整改建议"
}

重要规则：
- 如果规则要求的内容在配置文件中没有体现（如SSH配置文件中没有密码策略），actual_value应说明"此配置文件中未找到相关配置"
- 如果配置文件中某配置项不存在，但判断其应为"未启用/已关闭"状态（如telnet未出现在SSH配置中），可判定为合规
- 必须为每条规则返回一个结果
- 返回纯JSON数组，不要包含markdown代码块标记
"""


def build_user_message(config_text: str, rules: List[Dict], device_type: str) -> str:
    """Build the user message with rules and config."""
    rules_text = ""
    for i, rule in enumerate(rules, 1):
        rules_text += f"\n### 规则{i}: {rule['id']}\n"
        rules_text += f"- 类别: {rule.get('category', '')}\n"
        rules_text += f"- 等级: {rule.get('severity', '')}\n"
        rules_text += f"- 描述: {rule.get('description', '')}\n"
        if rule.get('condition'):
            rules_text += f"- 检查条件: {json.dumps(rule['condition'], ensure_ascii=False)}\n"
        if rule.get('remediation'):
            rules_text += f"- 基线要求: {rule['remediation'][:500]}\n"

    lines = config_text.splitlines()
    config_with_lines = "\n".join(f"{i+1:4d}| {line}" for i, line in enumerate(lines))

    return f"""请分析以下{device_type}配置文件，逐条对照安全规则检查是否合规。

## 安全基线规则
{rules_text}

## 配置文件（行号|内容）
```
{config_with_lines}
```

请严格按照JSON数组格式返回每条规则的检查结果。"""


def _parse_llm_response(response_text: str) -> List[Dict]:
    """Extract JSON array from LLM response text."""
    # Remove markdown code blocks if present
    text = re.sub(r'```(?:json)?\s*', '', response_text)
    text = re.sub(r'```\s*', '', text)

    # Find JSON array
    json_match = re.search(r"\[.*\]", text, re.DOTALL)
    if json_match:
        try:
            results = json.loads(json_match.group(0))
            if isinstance(results, list):
                return results
        except json.JSONDecodeError:
            pass

    # Try finding individual JSON objects
    objects = re.findall(r"\{[^{}]*\}", text)
    if objects:
        results = []
        for obj_str in objects:
            try:
                results.append(json.loads(obj_str))
            except json.JSONDecodeError:
                continue
        if results:
            return results

    # Fallback: return error result
    return [{
        "rule_id": "LLM_ERROR",
        "status": "fail",
        "severity": "high",
        "category": "系统",
        "description": "LLM分析结果解析失败",
        "actual_value": "无法解析LLM返回的结构化数据",
        "expected_value": "",
        "evidence": response_text[:500],
        "failure_reason": "LLM返回格式异常，无法提取有效的JSON检查结果",
        "suggestion": "请重试分析或检查LLM配置",
    }]


def analyze_with_deepseek(
    config_text: str,
    device_type: str,
    standard: str = "unified",
    api_key: Optional[str] = None,
    model: str = "deepseek-chat",
) -> List[Dict]:
    """Run LLM analysis using DeepSeek API (OpenAI-compatible)."""
    from openai import OpenAI

    key = api_key or os.environ.get("DEEPSEEK_API_KEY", "")
    if not key:
        raise ValueError("DeepSeek API key not set")

    rules = load_rules_for_device(standard, device_type)
    if not rules:
        raise ValueError(f"No rules found for device type: {device_type}")

    client = OpenAI(api_key=key, base_url="https://api.deepseek.com/v1")

    response = client.chat.completions.create(
        model=model,
        max_tokens=8192,
        temperature=0.1,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_message(config_text, rules, device_type)},
        ],
    )

    response_text = response.choices[0].message.content
    return _parse_llm_response(response_text)


def analyze_with_anthropic(
    config_text: str,
    device_type: str,
    standard: str = "unified",
    api_key: Optional[str] = None,
    model: str = "claude-sonnet-4-6",
) -> List[Dict]:
    """Run LLM analysis using Anthropic Claude API."""
    import anthropic

    key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        raise ValueError("Anthropic API key not set")

    rules = load_rules_for_device(standard, device_type)
    if not rules:
        raise ValueError(f"No rules found for device type: {device_type}")

    client = anthropic.Anthropic(api_key=key)

    message = client.messages.create(
        model=model,
        max_tokens=8192,
        system=SYSTEM_PROMPT,
        messages=[
            {"role": "user", "content": build_user_message(config_text, rules, device_type)}
        ],
    )

    response_text = message.content[0].text
    return _parse_llm_response(response_text)


def analyze_with_llm(
    config_text: str,
    device_type: str,
    standard: str = "unified",
    api_key: Optional[str] = None,
) -> List[Dict]:
    """Auto-detect provider and run LLM analysis.

    Priority: DeepSeek > Anthropic
    Set DEEPSEEK_API_KEY or ANTHROPIC_API_KEY environment variable,
    or pass api_key directly.
    """
    key = api_key or os.environ.get("DEEPSEEK_API_KEY", "")

    # Detect provider by key prefix
    if key.startswith("sk-"):
        try:
            return analyze_with_deepseek(config_text, device_type, standard, api_key=key)
        except Exception as e:
            raise RuntimeError(f"DeepSeek API call failed: {e}") from e

    # Fall back to Anthropic
    anthro_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if anthro_key:
        try:
            return analyze_with_anthropic(config_text, device_type, standard, api_key=anthro_key)
        except Exception as e:
            raise RuntimeError(f"Anthropic API call failed: {e}") from e

    raise ValueError(
        "No LLM API key found. Set DEEPSEEK_API_KEY or ANTHROPIC_API_KEY "
        "environment variable, or pass api_key parameter."
    )
