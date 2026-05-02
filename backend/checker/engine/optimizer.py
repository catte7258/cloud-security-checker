"""
Rule optimization engine: Uses LLM to generate specific rule improvements
based on comparison discrepancies between mechanical and LLM analysis.
"""
import json
import yaml
from pathlib import Path
from typing import List, Dict, Optional


RULES_BASE_DIR = Path(__file__).parent.parent / 'rules'

OPTIMIZER_PROMPT = """你是一个安全基线规则优化专家。分析以下规则引擎与LLM分析的差异，为规则引擎生成具体的优化建议。

## 当前规则定义
{rule_definition}

## 对比结果类型: {discrepancy_type}
- llm_stricter: LLM发现了规则引擎漏掉的问题 → 规则条件需要增强
- mech_stricter: 规则引擎标记为不合规，但LLM认为实际合规 → 规则条件需要放宽

## 规则引擎的分析结果
- 状态: {mech_status}
- 实际值: {mech_actual}

## LLM深度分析结果
- 状态: {llm_status}
- 实际值: {llm_actual}
- 配置证据: {llm_evidence}
- 风险分析: {llm_failure_reason}
- 整改建议: {llm_suggestion}

## 优化要求
请返回JSON格式的优化建议：
{{
  "action": "add_path" 或 "modify_condition" 或 "adjust_value" 或 "add_exception" 或 "no_change",
  "reason": "优化理由（中文，简洁）",
  "suggested_condition": {{新的condition结构，仅当action不是no_change时提供}},
  "suggested_remediation": "优化后的整改建议（可选）",
  "confidence": "high" 或 "medium" 或 "low"
}}

注意：
- 如果两边分析一致或差异很小，使用 "no_change"
- 如果是LLM分析错误导致的差异，使用 "no_change"
- 只返回JSON，不要包含markdown代码块
"""


def generate_optimization(
    comparison: Dict,
    rule_definition: Optional[Dict] = None,
    api_key: Optional[str] = None,
) -> Dict:
    """
    Generate optimization suggestion for a single rule discrepancy using LLM.
    """
    from openai import OpenAI

    import os
    key = api_key or os.environ.get('DEEPSEEK_API_KEY', '')

    mech = comparison.get('mechanical', {})
    llm = comparison.get('llm', {})
    discrepancy_type = comparison.get('result', '')

    # Skip if no discrepancy
    if discrepancy_type in ('agree_pass', 'agree_fail'):
        return {
            'action': 'no_change',
            'reason': '两边分析结果一致，无需优化',
            'confidence': 'high',
        }

    rule_def_str = json.dumps(rule_definition, ensure_ascii=False, indent=2) if rule_definition else '未知（无法加载规则定义）'

    prompt = OPTIMIZER_PROMPT.format(
        rule_definition=rule_def_str,
        discrepancy_type=discrepancy_type,
        mech_status=mech.get('status', ''),
        mech_actual=mech.get('actual_value', '')[:500],
        llm_status=llm.get('status', ''),
        llm_actual=llm.get('actual_value', '')[:500],
        llm_evidence=llm.get('evidence', '')[:500],
        llm_failure_reason=llm.get('failure_reason', '')[:300],
        llm_suggestion=llm.get('suggestion', '')[:300],
    )

    client = OpenAI(api_key=key, base_url="https://api.deepseek.com/v1")
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            max_tokens=2048,
            temperature=0.1,
            messages=[
                {"role": "system", "content": "你是一个安全基线规则优化专家。只返回JSON格式的优化建议。"},
                {"role": "user", "content": prompt},
            ],
        )
        text = response.choices[0].message.content
        # Extract JSON
        import re
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group(0))
    except Exception:
        pass

    # Fallback: rule-based heuristic
    return _heuristic_optimization(comparison)


def _heuristic_optimization(comparison: Dict) -> Dict:
    """Fallback heuristic-based optimization when LLM is unavailable."""
    mech = comparison.get('mechanical', {})
    llm = comparison.get('llm', {})
    result_type = comparison.get('result', '')

    if result_type == 'llm_stricter':
        return {
            'action': 'modify_condition',
            'reason': f'LLM发现了规则引擎未覆盖的风险：{llm.get("failure_reason", "")[:100]}',
            'suggested_condition': {'note': '需要人工审查LLM证据后确定新condition'},
            'confidence': 'medium',
        }
    elif result_type == 'mech_stricter':
        llm_actual = llm.get('actual_value', '')
        return {
            'action': 'add_exception',
            'reason': f'规则引擎标记为不合规，但LLM认为是合规配置。实际值: {llm_actual[:100]}',
            'suggested_condition': {'note': '需要引入not_exists例外处理，或添加语义判断'},
            'confidence': 'medium',
        }
    return {'action': 'no_change', 'reason': '无可用优化策略', 'confidence': 'low'}


def load_rule_definition(device_type: str, rule_id: str) -> Optional[Dict]:
    """Load a single rule definition from the rules directory."""
    rule_dir = RULES_BASE_DIR / device_type
    if not rule_dir.exists():
        return None
    for fname in [f'{rule_id.lower()}.yaml', f'{rule_id.lower()}.yml']:
        fpath = rule_dir / fname
        if fpath.exists():
            with open(fpath, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
    return None


def apply_rule_optimization(
    device_type: str,
    rule_id: str,
    optimization: Dict,
    dry_run: bool = True,
) -> Dict:
    """Apply an optimization suggestion to a rule YAML file."""
    rule_def = load_rule_definition(device_type, rule_id)
    if not rule_def:
        return {'success': False, 'error': f'Rule {rule_id} not found for {device_type}'}

    action = optimization.get('action', 'no_change')
    if action == 'no_change':
        return {'success': True, 'action': 'no_change', 'rule': rule_id}

    # Backup original
    rule_dir = RULES_BASE_DIR / device_type
    fpath = rule_dir / f'{rule_id.lower()}.yaml'
    backup_path = fpath.with_suffix('.yaml.bak')

    if dry_run:
        return {
            'success': True,
            'action': action,
            'rule': rule_id,
            'dry_run': True,
            'original': rule_def.get('condition', {}),
            'suggested': optimization.get('suggested_condition', {}),
            'backup_would_be': str(backup_path),
        }

    # Apply changes
    suggested_condition = optimization.get('suggested_condition', {})
    if suggested_condition and action != 'no_change':
        # Read original file, backup, then modify
        original_content = fpath.read_text(encoding='utf-8')
        backup_path.write_text(original_content, encoding='utf-8')

        rule_def['condition'] = suggested_condition
        if optimization.get('suggested_remediation'):
            rule_def['remediation'] = optimization['suggested_remediation']

        with open(fpath, 'w', encoding='utf-8') as f:
            yaml.dump(rule_def, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

        return {
            'success': True,
            'action': action,
            'rule': rule_id,
            'dry_run': False,
            'backup': str(backup_path),
        }

    return {'success': False, 'error': 'Invalid optimization data'}
