from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import CheckTask, CheckResult, DeviceConfig
from .serializers import (CheckTaskListSerializer, CheckTaskDetailSerializer,
                          CheckCreateSerializer)
from .parsers import detect_device_type, parse_config, PARSER_MAP
from .engine.engine import run_check
from .reporter.reporter import generate_markdown


class CheckTaskViewSet(viewsets.ReadOnlyModelViewSet):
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

        # Create task
        task = CheckTask.objects.create(
            device_type=device_type,
            device_name=device_name,
            standard=standard,
            status='running',
        )

        # Parse config
        try:
            parse_result = parse_config(device_type, config_text)
        except ValueError as e:
            task.status = 'failed'
            task.save()
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        # Save device config
        DeviceConfig.objects.create(
            task=task,
            raw_config=config_text,
            parsed_config=parse_result.to_dict(),
            device_type=device_type,
        )

        # Run checks
        results = run_check(standard, device_type, parse_result.to_dict(), raw_config=config_text)

        # Save results
        check_results = []
        high = mid = low = 0
        for r in results:
            actual = r['actual_value']
            if r.get('evidence'):
                if actual and actual != '未配置':
                    actual += '\n\n--- 配置证据 ---\n' + r['evidence']
                else:
                    actual = '--- 配置证据 ---\n' + r['evidence']
            cr = CheckResult(
                task=task,
                rule_id=r['rule_id'],
                category=r['category'],
                status=r['status'],
                severity=r['severity'],
                actual_value=actual,
                expected_value=r['expected_value'],
                description=r['description'],
                suggestion=r['suggestion'],
            )
            cr.save()
            check_results.append(cr)
            if r['status'] == 'fail':
                if r['severity'] == 'high':
                    high += 1
                elif r['severity'] == 'mid':
                    mid += 1
                else:
                    low += 1

        total = len(results)
        passed = sum(1 for r in results if r['status'] == 'pass')
        task.compliance_rate = round(passed / total * 100, 1) if total > 0 else 0
        task.high_count = high
        task.mid_count = mid
        task.low_count = low
        task.status = 'completed'
        task.save()

        response_serializer = CheckTaskDetailSerializer(task)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def device_types(self, request):
        return Response({
            code: label
            for code, label in CheckTask.DEVICE_TYPE_CHOICES
        })

    @action(detail=False, methods=['get'])
    def standards(self, request):
        return Response({
            code: label
            for code, label in CheckTask.STANDARD_CHOICES
        })

    @action(detail=True, methods=['get'])
    def report(self, request, pk=None):
        task = self.get_object()
        md = generate_markdown(task)
        return Response({'report': md, 'filename': f'check_report_{task.id}.md'})

    @action(detail=False, methods=['post'])
    def detect(self, request):
        config_text = request.data.get('config_text', '')
        device_type = detect_device_type(config_text)
        if device_type:
            dev_choices = dict(CheckTask.DEVICE_TYPE_CHOICES)
            return Response({'device_type': device_type, 'device_name': dev_choices.get(device_type, device_type)})
        return Response({'device_type': None, 'device_name': None})
