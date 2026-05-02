import os, json, logging
from pathlib import Path
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import CheckTask, CheckResult, DeviceConfig
from .serializers import (CheckTaskListSerializer, CheckTaskDetailSerializer,
                          CheckCreateSerializer)
from .parsers import detect_device_type, parse_config, PARSER_MAP
from .engine.engine import run_check
from .engine.loader import load_rules_for_device
from .reporter.reporter import generate_markdown

logger = logging.getLogger(__name__)

LLM_PROMPT = Path(__file__).parent.parent / 'llm_prompt.txt'
LLM_TASK_ID = Path(__file__).parent.parent / 'llm_task_id.txt'
LLM_RESULT = Path(__file__).parent.parent / 'llm_result.json'


class CheckTaskViewSet(viewsets.ModelViewSet):
    http_method_names = ['get', 'post', 'delete', 'head', 'options']
    queryset = CheckTask.objects.all()

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return CheckTaskDetailSerializer
        return CheckTaskListSerializer

    @action(detail=False, methods=['post'])
    def create_check(self, request):
        serializer = CheckCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        device_type = serializer.validated_data['device_type']
        device_name = serializer.validated_data['device_name']
        standard = serializer.validated_data['standard']
        config_text = serializer.validated_data['config_text']

        task = CheckTask.objects.create(
            device_type=device_type, device_name=device_name,
            standard=standard, status='running',
        )

        try:
            parse_result = parse_config(device_type, config_text)
        except ValueError as e:
            task.status = 'failed'; task.save()
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        DeviceConfig.objects.create(
            task=task, raw_config=config_text,
            parsed_config=parse_result.to_dict(), device_type=device_type,
        )

        # Phase 1: Mechanical rule engine (fast, <1s)
        mechanical_results = run_check(standard, device_type, parse_result.to_dict(), config_text)
        self._save_results(task, mechanical_results, standard, device_type, 'mechanical')

        # Phase 2: LLM deep semantic analysis (slow, ~40s)
        from .llm_analyzer import analyze_with_llm
        api_key = os.environ.get('DEEPSEEK_API_KEY', '')
        llm_success = False

        try:
            llm_results = analyze_with_llm(config_text, device_type, standard, api_key=api_key)
            self._save_results(task, llm_results, standard, device_type, 'llm')
            llm_success = True
        except Exception as e:
            logger.error(f'LLM analysis failed: {e}')
            # Save error result so frontend knows LLM failed
            self._save_llm_error(task, str(e))

        task.status = 'completed'
        task.save()

        response_data = CheckTaskDetailSerializer(task).data
        response_data['llm_success'] = llm_success
        return Response(response_data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def apply_llm(self, request, pk=None):
        """Apply LLM analysis results from llm_result.json."""
        task = self.get_object()
        if not LLM_RESULT.exists():
            return Response({'error': 'LLM result file not found'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            llm_results = json.loads(LLM_RESULT.read_text(encoding='utf-8'))
        except (json.JSONDecodeError, FileNotFoundError) as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        # Delete old mechanical results
        task.results.all().delete()

        self._save_results(task, llm_results, task.standard, task.device_type)
        task.standard = task.standard.replace('_llm', '') + '_llm'
        task.status = 'completed'; task.save()

        # Clean up
        LLM_RESULT.unlink(missing_ok=True)
        LLM_PROMPT.unlink(missing_ok=True)

        return Response(CheckTaskDetailSerializer(task).data)

    @action(detail=True, methods=['get'])
    def llm_status(self, request, pk=None):
        """Check if LLM analysis results are available."""
        task = self.get_object()
        has_llm = '_llm' in task.standard
        has_result = LLM_RESULT.exists() and str(task.id) in (LLM_TASK_ID.read_text() if LLM_TASK_ID.exists() else '')
        return Response({
            'llm_applied': has_llm,
            'llm_ready': has_result,
            'task_id': str(task.id),
        })

    def _save_results(self, task, results, standard, device_type, analysis_type):
        """Save check results to database."""
        rule_map = {r['id']: r for r in load_rules_for_device(standard.replace('_llm', ''), device_type)}
        high = mid = low = 0
        for r in results:
            rule_meta = rule_map.get(r['rule_id'], {})
            r.setdefault('category', rule_meta.get('category', ''))
            r.setdefault('severity', rule_meta.get('severity', 'mid'))
            r.setdefault('description', rule_meta.get('description', ''))
            r.setdefault('failure_reason', rule_meta.get('failure_reason', ''))
            if not r.get('suggestion'):
                r['suggestion'] = rule_meta.get('remediation', '')

            actual = r.get('actual_value', '')
            if r.get('evidence'):
                actual = f'{actual}\n\n--- 配置证据 ---\n{r["evidence"]}' if actual else f'--- 配置证据 ---\n{r["evidence"]}'

            CheckResult.objects.create(
                task=task, rule_id=r['rule_id'], category=r['category'],
                status=r['status'], severity=r['severity'],
                analysis_type=analysis_type,
                actual_value=actual, expected_value=r.get('expected_value', ''),
                description=r['description'], suggestion=r.get('suggestion', ''),
                failure_reason=r.get('failure_reason', ''),
            )
            if r['status'] == 'fail':
                if r['severity'] == 'high': high += 1
                elif r['severity'] == 'mid': mid += 1
                else: low += 1

        total = len(results)
        passed = sum(1 for r in results if r['status'] == 'pass')
        rate = round(passed / total * 100, 1) if total > 0 else 0

        # Store per-analysis stats on task (for mechanical by default)
        if analysis_type == 'mechanical':
            task.compliance_rate = rate
            task.high_count = high; task.mid_count = mid; task.low_count = low

    def _save_llm_error(self, task, error_msg):
        """Save a placeholder for failed LLM analysis."""
        CheckResult.objects.create(
            task=task, rule_id='LLM_ERROR', category='系统',
            status='fail', severity='high', analysis_type='llm',
            description='LLM深度分析执行失败',
            actual_value=f'分析过程出错: {error_msg[:500]}',
            expected_value='LLM分析成功完成',
            suggestion='请重试或检查API Key配置',
            failure_reason=f'DeepSeek API调用失败: {error_msg[:300]}',
        )

    def _write_llm_prompt(self, task, device_type, standard, config_text):
        """Write LLM analysis prompt to file."""
        rules = load_rules_for_device(standard, device_type)
        rules_text = ""
        for i, rule in enumerate(rules, 1):
            rules_text += f"\n### {i}: {rule['id']}\n"
            rules_text += f"- 类别: {rule.get('category', '')} | 等级: {rule.get('severity', '')}\n"
            rules_text += f"- 描述: {rule.get('description', '')}\n"
            cond = rule.get('condition', {})
            if cond:
                rules_text += f"- 条件: {json.dumps(cond, ensure_ascii=False)}\n"
            rem = rule.get('remediation', '')
            if rem:
                rules_text += f"- 基线: {rem[:400]}\n"

        lines = config_text.splitlines()
        config_with_lines = "\n".join(f"{i+1:4d}| {line}" for i, line in enumerate(lines))

        prompt = f"""分析以下{task.get_device_type_display()}配置文件，逐条对照{len(rules)}条安全基线规则检查是否合规。

## 规则
{rules_text}

## 配置文件
```
{config_with_lines}
```

## 要求
返回JSON数组，每条规则一个对象：rule_id, status(pass/fail), category, severity(high/mid), description, actual_value(含行号), expected_value, evidence(原文行), failure_reason(风险分析,仅fail时填), suggestion(整改建议)
"""
        LLM_PROMPT.write_text(prompt, encoding='utf-8')
        LLM_TASK_ID.write_text(str(task.id))

    @action(detail=False, methods=['get'])
    def device_types(self, request):
        return Response({code: label for code, label in CheckTask.DEVICE_TYPE_CHOICES})

    @action(detail=False, methods=['get'])
    def standards(self, request):
        return Response({code: label for code, label in CheckTask.STANDARD_CHOICES})

    @action(detail=True, methods=['get'])
    def report(self, request, pk=None):
        task = self.get_object()
        analysis_type = request.query_params.get('type', None)
        md = generate_markdown(task, analysis_type=analysis_type)
        suffix = f'_{analysis_type}' if analysis_type else ''
        return Response({'report': md, 'filename': f'check_report_{task.id}{suffix}.md'})

    @action(detail=False, methods=['post'])
    def detect(self, request):
        config_text = request.data.get('config_text', '')
        if not config_text or len(config_text) < 15:
            return Response({'device_type': None, 'device_name': None})

        # Phase 1: Fast regex matching
        device_type = detect_device_type(config_text)
        detection_method = 'regex'

        # Phase 2: If ambiguous, use LLM
        if not device_type:
            from .parsers.detector import detect_with_llm
            device_type = detect_with_llm(config_text)
            detection_method = 'llm'

        if device_type:
            dev_choices = dict(CheckTask.DEVICE_TYPE_CHOICES)
            return Response({
                'device_type': device_type,
                'device_name': dev_choices.get(device_type, device_type),
                'method': detection_method,
            })
        return Response({'device_type': None, 'device_name': None, 'method': detection_method})

    @action(detail=False, methods=['delete'])
    def delete_all(self, request):
        """Delete all check tasks."""
        count, _ = CheckTask.objects.all().delete()
        return Response({'deleted': count}, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'])
    def compare(self, request, pk=None):
        """Compare mechanical vs LLM analysis results for a task."""
        from .engine.comparator import compare_results
        task = self.get_object()

        mech_results = list(task.results.filter(
            analysis_type='mechanical'
        ).values('rule_id', 'status', 'severity', 'actual_value',
                  'expected_value', 'description', 'failure_reason', 'suggestion'))
        llm_results = list(task.results.filter(
            analysis_type='llm'
        ).values('rule_id', 'status', 'severity', 'actual_value',
                  'expected_value', 'description', 'failure_reason', 'suggestion'))

        comparison = compare_results(mech_results, llm_results)
        comparison['task_id'] = str(task.id)
        comparison['device_type'] = task.device_type
        comparison['device_name'] = task.device_name
        return Response(comparison)

    @action(detail=True, methods=['post'])
    def optimize(self, request, pk=None):
        """Generate LLM-based rule optimization suggestions for this task."""
        from .engine.comparator import compare_results
        from .engine.optimizer import generate_optimization, load_rule_definition

        task = self.get_object()

        mech_results = list(task.results.filter(
            analysis_type='mechanical'
        ).values('rule_id', 'status', 'severity', 'actual_value',
                  'expected_value', 'description', 'failure_reason', 'suggestion'))
        llm_results = list(task.results.filter(
            analysis_type='llm'
        ).values('rule_id', 'status', 'severity', 'actual_value',
                  'expected_value', 'description', 'failure_reason', 'suggestion'))

        comparison = compare_results(mech_results, llm_results)

        # Generate optimization suggestions for discrepancies
        suggestions = []
        for item in comparison['comparisons']:
            if item['result'] not in ('llm_stricter', 'mech_stricter'):
                continue
            rule_def = load_rule_definition(task.device_type, item['rule_id'])
            optimization = generate_optimization(item, rule_def)
            item['optimization'] = optimization
            suggestions.append(item)

        return Response({
            'task_id': str(task.id),
            'summary': comparison['summary'],
            'discrepancy_count': comparison['discrepancy_count'],
            'optimization_count': len(suggestions),
            'suggestions': suggestions,
        })

    @action(detail=False, methods=['post'])
    def update_rule(self, request):
        """Apply LLM optimization suggestion to a rule file (password-protected)."""
        device_type = request.data.get('device_type', '')
        rule_id = request.data.get('rule_id', '')
        password = request.data.get('password', '')
        optimization = request.data.get('optimization', {})
        dry_run = request.data.get('dry_run', False)

        # Auth
        AUTH_PASSWORD = os.environ.get('RULE_UPDATE_PASSWORD', 'XP19')
        if password != AUTH_PASSWORD:
            return Response({'error': '密码错误'}, status=status.HTTP_403_FORBIDDEN)

        if not device_type or not rule_id:
            return Response({'error': '缺少device_type或rule_id'}, status=status.HTTP_400_BAD_REQUEST)

        if not optimization:
            # Generate optimization first if not provided
            return Response({'error': '缺少optimization数据'}, status=status.HTTP_400_BAD_REQUEST)

        from .engine.optimizer import apply_rule_optimization
        result = apply_rule_optimization(device_type, rule_id, optimization, dry_run=dry_run)

        if result.get('success'):
            return Response(result)
        return Response(result, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'])
    def risks(self, request):
        """Get all failed check results across all tasks, grouped by severity."""
        from .serializers import CheckResultSerializer
        analysis_type = request.query_params.get('type', 'mechanical')
        results = CheckResult.objects.filter(
            status='fail', analysis_type=analysis_type
        ).select_related('task').order_by('severity', 'rule_id')
        data = CheckResultSerializer(results, many=True).data
        return Response({
            'total': len(data),
            'high': sum(1 for r in data if r['severity'] == 'high'),
            'mid': sum(1 for r in data if r['severity'] == 'mid'),
            'low': sum(1 for r in data if r['severity'] == 'low'),
            'results': data,
        })
