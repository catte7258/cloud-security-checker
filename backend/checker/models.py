import uuid
from django.db import models


class CheckTask(models.Model):
    DEVICE_TYPE_CHOICES = [
        ('server', '服务器/操作系统'),
        ('firewall', '防火墙'),
        ('switch', '交换机'),
        ('vpn', 'VPN'),
        ('ddos', 'DDOS'),
        ('waf', 'WAF'),
        ('load_balancer', '负载均衡'),
        ('situational_awareness', '态势感知'),
        ('net_gate', '网闸'),
        ('database', '数据库'),
        ('database_audit', '数据库审计'),
        ('crypto_device', '密码设备'),
        ('vuln_scanner', '漏洞扫描'),
        ('log_audit', '日志审计'),
        ('bastion', '堡垒机'),
    ]
    STANDARD_CHOICES = [
        ('unified', '统一安全基线'),
        ('dengbao_2_3', '等保2.0三级'),
        ('cloud_security', '云计算服务安全评估'),
    ]
    STATUS_CHOICES = [
        ('pending', '待处理'),
        ('running', '检查中'),
        ('completed', '已完成'),
        ('failed', '失败'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device_type = models.CharField(max_length=30, choices=DEVICE_TYPE_CHOICES)
    device_name = models.CharField(max_length=128, blank=True, default='')
    standard = models.CharField(max_length=20, choices=STANDARD_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    compliance_rate = models.FloatField(null=True, blank=True)
    high_count = models.IntegerField(default=0)
    mid_count = models.IntegerField(default=0)
    low_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.get_device_type_display()}] {self.device_name or '未命名'} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"


class CheckResult(models.Model):
    STATUS_CHOICES = [
        ('pass', '合规'),
        ('fail', '不合规'),
        ('na', '不适用'),
    ]
    SEVERITY_CHOICES = [
        ('high', '高危'),
        ('mid', '中危'),
        ('low', '低危'),
    ]
    ANALYSIS_TYPE_CHOICES = [
        ('mechanical', '规则引擎'),
        ('llm', 'LLM深度分析'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = models.ForeignKey(CheckTask, on_delete=models.CASCADE, related_name='results')
    rule_id = models.CharField(max_length=64)
    category = models.CharField(max_length=64)
    status = models.CharField(max_length=5, choices=STATUS_CHOICES)
    severity = models.CharField(max_length=5, choices=SEVERITY_CHOICES)
    analysis_type = models.CharField(max_length=15, choices=ANALYSIS_TYPE_CHOICES, default='mechanical')
    actual_value = models.TextField(blank=True, default='')
    expected_value = models.TextField(blank=True, default='')
    description = models.TextField()
    failure_reason = models.TextField(blank=True, default='')
    suggestion = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['analysis_type', 'severity', 'rule_id']

    def __str__(self):
        return f"[{self.get_analysis_type_display()}] {self.rule_id}: {self.get_status_display()}"


class DeviceConfig(models.Model):
    task = models.OneToOneField(CheckTask, on_delete=models.CASCADE, related_name='device_config')
    raw_config = models.TextField()
    parsed_config = models.JSONField(default=dict)
    device_type = models.CharField(max_length=30)

    def __str__(self):
        return f"Config for {self.task}"
