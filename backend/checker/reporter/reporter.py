from typing import List, Dict
from checker.models import CheckTask, CheckResult


def generate_markdown(task: CheckTask) -> str:
    lines = []
    lines.append(f'# 安全检查报告\n')
    lines.append(f'- **设备**: {task.get_device_type_display()} ({task.device_name})')
    lines.append(f'- **检查规范**: {task.get_standard_display()}')
    lines.append(f'- **检查时间**: {task.created_at.strftime("%Y-%m-%d %H:%M:%S")}')
    lines.append(f'- **合规率**: {task.compliance_rate}%')
    lines.append(f'- **高危/中危/低危**: {task.high_count}/{task.mid_count}/{task.low_count}\n')

    lines.append(f'---\n')
    lines.append(f'## 不合规项明细\n')

    results = task.results.filter(status='fail').order_by('severity', 'rule_id')
    if not results.exists():
        lines.append('所有检查项均合规。\n')
    else:
        for r in results:
            severity_tag = {'high': '🔴', 'mid': '🟡', 'low': '🟢'}.get(r.severity, '⚪')
            lines.append(f'### {severity_tag} [{r.get_severity_display()}] {r.rule_id} - {r.description}\n')
            lines.append(f'- **分类**: {r.category}')
            # Extract evidence from actual_value if present
            evidence = _extract_evidence_from_value(r.actual_value)
            if evidence:
                lines.append(f'- **配置证据**:\n```\n{evidence}\n```')
            lines.append(f'- **实际值**: {_strip_evidence(r.actual_value)}')
            lines.append(f'- **期望值**: {r.expected_value}')
            lines.append(f'- **整改建议**: {r.suggestion}\n')

    results_pass = task.results.filter(status='pass').count()
    results_total = task.results.count()
    lines.append(f'---\n')
    lines.append(f'*共 {results_total} 项检查，{results_pass} 项合规，{results_total - results_pass} 项不合规*\n')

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
