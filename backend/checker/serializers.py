from rest_framework import serializers
from .models import CheckTask, CheckResult, DeviceConfig


class CheckResultSerializer(serializers.ModelSerializer):
    severity_display = serializers.CharField(source='get_severity_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = CheckResult
        fields = '__all__'


class CheckTaskListSerializer(serializers.ModelSerializer):
    device_type_display = serializers.CharField(source='get_device_type_display', read_only=True)
    standard_display = serializers.CharField(source='get_standard_display', read_only=True)

    class Meta:
        model = CheckTask
        fields = ['id', 'device_type', 'device_type_display', 'device_name',
                  'standard', 'standard_display', 'status', 'compliance_rate',
                  'high_count', 'mid_count', 'low_count', 'created_at']


class CheckTaskDetailSerializer(serializers.ModelSerializer):
    results = CheckResultSerializer(many=True, read_only=True)
    device_type_display = serializers.CharField(source='get_device_type_display', read_only=True)
    standard_display = serializers.CharField(source='get_standard_display', read_only=True)

    class Meta:
        model = CheckTask
        fields = '__all__'


class CheckCreateSerializer(serializers.Serializer):
    device_type = serializers.ChoiceField(choices=CheckTask.DEVICE_TYPE_CHOICES)
    device_name = serializers.CharField(max_length=128, required=False, default='', allow_blank=True)
    standard = serializers.ChoiceField(choices=CheckTask.STANDARD_CHOICES)
    config_text = serializers.CharField()
