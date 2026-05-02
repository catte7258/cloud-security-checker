"""
LLM vs Mechanical Rule Engine comparison engine.
Identifies discrepancies between rule-based and LLM-based analysis results.
"""
from typing import List, Dict, Optional
from collections import defaultdict

COMPARISON_RESULTS = {
    'agree_pass': '一致通过',
    'agree_fail': '一致不通过',
    'llm_stricter': 'LLM发现漏报（规则过松）',
    'mech_stricter': '规则引擎误报（规则过严）',
    'llm_error': 'LLM分析异常',
}


def compare_results(
    mechanical_results: List[Dict],
    llm_results: List[Dict],
) -> Dict:
    """
    Compare mechanical vs LLM results per rule_id.
    Returns summary and detailed comparisons.
    """
    # Index by rule_id
    mech_map = _index_results(mechanical_results)
    llm_map = _index_results(llm_results)

    all_rule_ids = sorted(set(list(mech_map.keys()) + list(llm_map.keys())))

    summary = defaultdict(int)
    comparisons = []

    for rid in all_rule_ids:
        mech = mech_map.get(rid)
        llm = llm_map.get(rid)

        mech_status = mech['status'] if mech else 'na'
        llm_status = llm['status'] if llm else 'na'

        # Determine comparison result
        if llm and llm.get('rule_id') == 'LLM_ERROR':
            result_type = 'llm_error'
        elif mech_status == 'pass' and llm_status == 'pass':
            result_type = 'agree_pass'
        elif mech_status == 'fail' and llm_status == 'fail':
            result_type = 'agree_fail'
        elif mech_status == 'pass' and llm_status == 'fail':
            result_type = 'llm_stricter'
        elif mech_status == 'fail' and llm_status == 'pass':
            result_type = 'mech_stricter'
        else:
            result_type = 'llm_error'  # one side missing

        summary[result_type] += 1

        comparison = {
            'rule_id': rid,
            'result': result_type,
            'result_label': COMPARISON_RESULTS.get(result_type, ''),
            'mechanical': _simplify_result(mech),
            'llm': _simplify_result(llm),
            'optimization_hint': _get_optimization_hint(result_type, mech, llm),
        }
        comparisons.append(comparison)

    return {
        'summary': dict(summary),
        'total_rules': len(all_rule_ids),
        'discrepancy_count': summary.get('llm_stricter', 0) + summary.get('mech_stricter', 0),
        'discrepancy_rate': round(
            (summary.get('llm_stricter', 0) + summary.get('mech_stricter', 0))
            / max(len(all_rule_ids), 1) * 100, 1
        ),
        'comparisons': comparisons,
    }


def aggregate_comparisons(tasks_comparisons: List[Dict]) -> Dict:
    """
    Aggregate comparisons across multiple tasks to find frequently-disagreeing rules.
    Returns rules ranked by how often they have llm_stricter discrepancies.
    """
    rule_stats = defaultdict(lambda: {
        'llm_stricter': 0, 'mech_stricter': 0,
        'agree_pass': 0, 'agree_fail': 0,
        'total_appearances': 0,
    })

    for comp in tasks_comparisons:
        for item in comp.get('comparisons', []):
            rid = item['rule_id']
            result = item['result']
            rule_stats[rid][result] = rule_stats[rid].get(result, 0) + 1
            rule_stats[rid]['total_appearances'] += 1

    # Rank by llm_stricter count (most opportunities for improvement)
    ranked = []
    for rid, stats in sorted(rule_stats.items(),
                             key=lambda x: x[1]['llm_stricter'], reverse=True):
        total = max(stats['total_appearances'], 1)
        ranked.append({
            'rule_id': rid,
            'llm_stricter_count': stats['llm_stricter'],
            'mech_stricter_count': stats['mech_stricter'],
            'discrepancy_rate': round(
                (stats['llm_stricter'] + stats['mech_stricter']) / total * 100, 1
            ),
            'is_critical': stats['llm_stricter'] >= 2,  # flag if appears >=2 times
        })

    return {
        'total_tasks': len(tasks_comparisons),
        'critical_rules': [r for r in ranked if r['is_critical']],
        'all_rules': ranked,
    }


def _index_results(results: List[Dict]) -> Dict:
    """Index results by rule_id, handling duplicates."""
    index = {}
    for r in results or []:
        rid = r.get('rule_id', '')
        if rid and rid not in index:
            index[rid] = r
    return index


def _simplify_result(r: Optional[Dict]) -> Optional[Dict]:
    """Extract only comparison-relevant fields from a result."""
    if not r:
        return {'status': 'na', 'actual_value': ''}
    return {
        'status': r.get('status', 'na'),
        'severity': r.get('severity', ''),
        'actual_value': (r.get('actual_value', '') or '')[:300],
        'expected_value': r.get('expected_value', '')[:200],
        'description': r.get('description', '')[:200],
        'evidence': r.get('evidence', '')[:500],
        'failure_reason': r.get('failure_reason', '')[:300],
        'suggestion': r.get('suggestion', '')[:300],
    }


def _get_optimization_hint(result_type: str, mech: Optional[Dict], llm: Optional[Dict]) -> str:
    """Generate optimization hint based on discrepancy type."""
    if result_type == 'llm_stricter':
        llm_reason = llm.get('failure_reason', '') if llm else ''
        return (
            f'规则引擎未检测到LLM发现的问题。'
            + (f'LLM风险分析: {llm_reason[:150]}' if llm_reason else '')
            + ' 建议检查规则condition，可能需要增加额外检查路径或放宽匹配条件。'
        )
    elif result_type == 'mech_stricter':
        return '规则引擎标记为不合规，但LLM语义分析认为是合规配置。建议检查规则condition是否过于严格，是否需要添加not_exists例外处理。'
    elif result_type == 'agree_fail':
        return '两边一致认为不合规 — 规则正确，无需优化。'
    elif result_type == 'agree_pass':
        return '两边一致认为合规 — 规则正确，无需优化。'
    return ''
