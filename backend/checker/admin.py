from django.contrib import admin
from .models import CheckTask, CheckResult, DeviceConfig


@admin.register(CheckTask)
class CheckTaskAdmin(admin.ModelAdmin):
    list_display = ('device_type', 'device_name', 'standard', 'status', 'compliance_rate', 'created_at')
    list_filter = ('device_type', 'standard', 'status')


@admin.register(CheckResult)
class CheckResultAdmin(admin.ModelAdmin):
    list_display = ('rule_id', 'task', 'status', 'severity', 'category')
    list_filter = ('status', 'severity', 'category')


@admin.register(DeviceConfig)
class DeviceConfigAdmin(admin.ModelAdmin):
    list_display = ('task', 'device_type')
    list_filter = ('device_type',)
