from rest_framework import serializers
from .models import CheckTask, CheckResult, DeviceConfig


class CheckResultSerializer(serializers.ModelSerializer):
    severity_display = serializers.CharField(source='get_severity_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    analysis_type_display = serializers.CharField(source='get_analysis_type_display', read_only=True)
    failure_reason = serializers.CharField(read_only=True, default='')
    task_device = serializers.SerializerMethodField()

    def get_task_device(self, obj):
        return f'{obj.task.get_device_type_display()} {obj.task.device_name}'.strip()

    class Meta:
        model = CheckResult
        fields = '__all__'


class CheckTaskListSerializer(serializers.ModelSerializer):
    device_type_display = serializers.CharField(source='get_device_type_display', read_only=True)
    standard_display = serializers.CharField(source='get_standard_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    llm_pending = serializers.SerializerMethodField()

    def get_llm_pending(self, obj):
        # Task needs LLM analysis if status is 'running' (not yet completed)
        return obj.status == 'running'

    class Meta:
        model = CheckTask
        fields = ['id', 'device_type', 'device_type_display', 'device_name',
                  'standard', 'standard_display', 'status', 'status_display',
                  'compliance_rate', 'high_count', 'mid_count', 'low_count',
                  'created_at', 'llm_pending']


class CheckTaskDetailSerializer(serializers.ModelSerializer):
    mechanical_results = serializers.SerializerMethodField()
    llm_results = serializers.SerializerMethodField()
    device_type_display = serializers.CharField(source='get_device_type_display', read_only=True)
    standard_display = serializers.CharField(source='get_standard_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    llm_pending = serializers.SerializerMethodField()
    mechanical_rate = serializers.SerializerMethodField()
    llm_rate = serializers.SerializerMethodField()

    def get_mechanical_results(self, obj):
        return CheckResultSerializer(
            obj.results.filter(analysis_type='mechanical'), many=True
        ).data

    def get_llm_results(self, obj):
        return CheckResultSerializer(
            obj.results.filter(analysis_type='llm'), many=True
        ).data

    def get_llm_pending(self, obj):
        return obj.status == 'running'

    def get_mechanical_rate(self, obj):
        results = obj.results.filter(analysis_type='mechanical')
        total = results.count()
        if total == 0:
            return None
        passed = results.filter(status='pass').count()
        return round(passed / total * 100, 1)

    def get_llm_rate(self, obj):
        results = obj.results.filter(analysis_type='llm')
        total = results.count()
        if total == 0:
            return None
        passed = results.filter(status='pass').count()
        return round(passed / total * 100, 1)

    class Meta:
        model = CheckTask
        fields = '__all__'


class CheckCreateSerializer(serializers.Serializer):
    device_type = serializers.ChoiceField(choices=CheckTask.DEVICE_TYPE_CHOICES)
    device_name = serializers.CharField(max_length=128, required=False, default='', allow_blank=True)
    standard = serializers.ChoiceField(choices=CheckTask.STANDARD_CHOICES, required=False, default='unified')
    config_text = serializers.CharField()
