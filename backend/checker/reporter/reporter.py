from typing import Optional
from checker.models import CheckTask, CheckResult


def generate_markdown(task: CheckTask, analysis_type: Optional[str] = None) -> str:
    """Generate markdown report. If analysis_type is specified, only show those results."""
    lines = []

    type_label = ''
    if analysis_type == 'mechanical':
        type_label = ' [规则引擎]'
    elif analysis_type == 'llm':
        type_label = ' [LLM深度分析]'

    lines.append(f'# 安全检查报告{type_label}\n')
    lines.append(f'- **设备**: {task.get_device_type_display()} ({task.device_name})')
    lines.append(f'- **检查规范**: {task.get_standard_display()}')
    lines.append(f'- **检查时间**: {task.created_at.strftime("%Y-%m-%d %H:%M:%S")}')

    # Get results filtered by analysis_type
    results_qs = task.results.all()
    if analysis_type:
        results_qs = results_qs.filter(analysis_type=analysis_type)

    fails_qs = results_qs.filter(status='fail').order_by('severity', 'rule_id')
    total = results_qs.count()
    passed = results_qs.filter(status='pass').count()
    failed = total - passed
    rate = round(passed / total * 100, 1) if total > 0 else 0

    lines.append(f'- **合规率**: {rate}%')
    lines.append(f'- **通过/失败**: {passed}/{failed}')
    if not analysis_type:
        lines.append(f'- **高危/中危/低危**: {task.high_count}/{task.mid_count}/{task.low_count}\n')
    else:
        lines.append('')

    lines.append(f'---\n')
    lines.append(f'## 不合规项明细\n')

    if not fails_qs.exists():
        lines.append('所有检查项均合规。\n')
    else:
        for r in fails_qs:
            severity_tag = {'high': '高危', 'mid': '中危', 'low': '低危'}.get(r.severity, '-')
            lines.append(f'### [{severity_tag}] {r.rule_id} - {r.description}\n')
            lines.append(f'- **分类**: {r.category}')
            evidence = _extract_evidence_from_value(r.actual_value)
            if evidence:
                lines.append(f'- **配置证据**:\n```\n{evidence}\n```')
            lines.append(f'- **实际值**: {_strip_evidence(r.actual_value)}')
            lines.append(f'- **期望值**: {r.expected_value}')
            if r.failure_reason:
                lines.append(f'- **风险分析**: {r.failure_reason}')
            lines.append(f'- **整改建议**: {r.suggestion}\n')

    lines.append(f'---\n')
    lines.append(f'*共 {total} 项检查，{passed} 项合规，{failed} 项不合规{type_label}*\n')

    return '\n'.join(lines)


def _extract_evidence_from_value(val: str) -> str:
    sep = '--- 配置证据 ---'
    idx = val.find(sep)
    if idx != -1:
        return val[idx + len(sep):].strip()
    return ''


def _strip_evidence(val: str) -> str:
    sep = '--- 配置证据 ---'
    idx = val.find(sep)
    if idx != -1:
        return val[:idx].strip()
    return val
