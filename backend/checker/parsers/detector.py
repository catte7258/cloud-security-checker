"""
Device type auto-detection from configuration text.
Uses weighted signature matching with exclusion rules.
"""
from typing import Optional, Dict

# (device_type, [(pattern, weight, is_strong_exclusion), ...])
# weight: 1-10, higher = stronger signal
# is_strong_exclusion: if matched, this is almost certainly the device type
SIGNATURES = [
    # === Network Devices ===
    ('firewall', [
        (r'access-list\s+\w+', 8, True),         # Cisco-style ACL
        (r'security-level\s+\d+', 9, True),       # ASA-specific
        (r'object-group\s+(network|service)', 8, True),
        (r'zone-pair\s+security', 8, True),
        (r'nat\s+\(', 7, False),
        (r'permit\s+(tcp|udp|ip)\s+any', 6, False),
        (r'global\s+\(', 6, False),
        (r'firewall\s+(transparent|routed)', 7, False),
        (r'nameif\s+\w+', 7, True),              # ASA interface naming
        (r'crypto\s+map\s+\w+', 5, False),
        (r'inspect\s+\w+', 5, False),
    ]),
    ('switch', [
        (r'(switchport|switch-port)\s+mode', 9, True),
        (r'spanning-tree\s+(mode|portfast|vlan)', 8, True),
        (r'vlan\s+\d{2,4}', 7, False),
        (r'mac-address-table', 7, True),
        (r'port-security', 6, False),
        (r'storm-control', 6, False),
        (r'display\s+(current-configuration|device|interface\s+brief)', 8, True),
        (r'lacp\s+system-priority', 6, False),
        (r'stp\s+(instance|region|enable)', 7, False),
        (r'dot1x\s+', 6, False),
    ]),
    ('load_balancer', [
        (r'(负载均衡|链路负载|服务器负载)', 9, True),
        (r'pool\s+\w+\s*\{', 7, True),
        (r'ltm\s+(pool|virtual|node)', 9, True),
        (r'(monitor|health.monitor)\s+\w+\s*\{', 7, False),
        (r'snat\s+(pool|automap)', 7, False),
        (r'persistence\s+(cookie|source_addr)', 8, True),
        (r'irule\s+', 8, True),
        (r'负载模式', 7, False),
        (r'wan属性', 6, False),
        (r'健康检查\s*(http|tcp|icmp)', 6, False),
    ]),

    # === Security Devices ===
    ('vpn', [
        (r'(openvpn|strongswan|libreswan)', 9, True),
        (r'ipsec\s+(proposal|policy|profile)', 8, True),
        (r'ike\s+(proposal|gateway|policy)', 8, True),
        (r'remote\s+\d+\.\d+\.\d+\.\d+\s+\d+', 7, False),
        (r'tls-auth\s+', 8, True),
        (r'virtual\s*_?address.*\d+\.\d+\.\d+\.\d+', 7, False),
        (r'push\s+"route\s+', 8, True),
        (r'proto\s+(udp|tcp)\s*$', 5, False),
        (r'ca\s+.*\.crt', 6, False),
        (r'server\s+\d+\.\d+\.\d+\.\d+\s+\d+', 6, False),
    ]),
    ('waf', [
        (r'(waf|WAF|web\s*防火墙|web\s*应用\s*防火墙)', 9, True),
        (r'虚拟网线', 8, True),
        (r'透明桥', 7, False),
        (r'(xss|跨站|csrf)\s*(防护|过滤|检测)', 7, True),
        (r'sql\s*(注入|injection)\s*(防护|过滤)', 7, True),
        (r'(web攻击|webshell|文件上传)\s*(防护|检测)', 7, True),
        (r'untrust|trust\s*口', 6, False),
        (r'安全防护\s*(策略|模板)', 5, False),
        (r'web防护', 6, False),
    ]),
    ('ddos', [
        (r'(ddos|DDoS|流量清洗|抗D)', 9, True),
        (r'(防御模式|清洗模式|牵引模式)', 8, True),
        (r'防护\s*(主机|参数|阈值)', 7, False),
        (r'(geoip|geo.?ip|地理位置)', 8, True),
        (r'流量控制模式', 7, False),
        (r'禁止国外', 8, True),
        (r'黑洞路由', 8, True),
        (r'attack.?detect', 6, False),
        (r'防护带宽', 6, False),
    ]),
    ('net_gate', [
        (r'(网闸|安全隔离|隔离网闸)', 9, True),
        (r'aliasip\s+add', 9, True),
        (r'hactl\s+add', 9, True),
        (r'(冗余模式|双机热备).*(抢占|非抢占)', 8, True),
        (r'(内网端|外网端).*https?://', 7, False),
        (r'alias_id\s+\d+', 7, False),
        (r'(内外网|内网机|外网机)', 7, False),
        (r'interior\s+add', 6, False),
        (r'安全传输\s*(服务|通道)', 6, False),
    ]),

    # === Servers ===
    ('server', [
        (r'sshd_config', 9, True),
        (r'PermitRootLogin\s+(yes|no)', 8, True),
        (r'PasswordAuthentication\s+(yes|no)', 7, False),
        (r'pam_(tally2|faillock|pwquality)', 8, True),
        (r'/etc/(passwd|shadow|group|pam\.d)', 8, True),
        (r'selinux\s*=', 6, False),
        (r'sysctl\s+-w', 6, False),
        (r'systemctl\s+(start|stop|enable)', 4, False),
        (r'export\s+TMOUT=', 7, False),
        (r'chmod\s+0[0-7]{3}\s+/etc', 7, False),
    ]),

    # === Platform/Infrastructure ===
    ('database', [
        (r'mariadb|mariadb-server', 9, True),
        (r'(postgresql|pg_cluster|stolon)', 9, True),
        (r'(mysql|mysqld)\s*(\.conf|_config)', 8, True),
        (r'wsrep_', 9, True),
        (r'innodb_', 7, False),
        (r'max_connections\s*=\s*\d+', 7, False),
        (r'ingress\s+(controller|nginx)', 6, False),
        (r'kubectl\s+get\s+(svc|pod)', 6, False),
    ]),
    ('database_audit', [
        (r'DAS_Plugin', 10, True),
        (r'das_engine_(ip|port|reserve)', 9, True),
        (r'plugin\.conf', 9, True),
        (r'(数据库审计|数据库监控审计)', 9, True),
        (r'local_cid\s*=', 9, True),
        (r'audit\.bin', 9, True),
        (r'export-lin64', 8, True),
        (r'capture_filter', 7, False),
        (r'(审计策略|审计源)', 7, False),
    ]),
    ('situational_awareness', [
        (r'(态势感知|安全态势|态势平台)', 9, True),
        (r'monitor\s+session\s+\d+', 9, True),
        (r'switchport\s+monitor', 9, True),
        (r'destination\s+interface\s+.*\n', 6, False),
        (r'(探针|probe).*(配置|接入|管理)', 8, True),
        (r'source\s+interface\s+port-channel\d+\s+both', 8, True),
        (r'内网\s*IP\s*(组|范围)', 7, False),
        (r'业务服务器\s*(配置|定义)', 6, False),
    ]),
    ('crypto_device', [
        (r'(密码设备|密码机|加密机|签名验签)', 9, True),
        (r'USBKey\s*(默认|PIN|口令)', 9, True),
        (r'(RSA密钥|ECC密钥|对称密钥)\s*(生成|管理)', 8, True),
        (r'(管理员KEY|操作员KEY)', 9, True),
        (r'密钥索引\s*(范围|值)', 7, False),
        (r'rsa_key|ecc_key|symmetric_key', 7, False),
    ]),

    # === Management & Monitoring ===
    ('vuln_scanner', [
        (r'(Nessus|OpenVAS|绿盟|漏洞扫描)', 9, True),
        (r'<ReportItem\b', 9, True),
        (r'pluginID\s*=', 8, True),
        (r'cve_id|cvss_score', 7, True),
        (r'扫描\s*(策略|任务|目标|端口)', 7, True),
        (r'漏洞库\s*(更新|版本)', 7, False),
        (r'<scan>|<policy>', 6, False),
    ]),
    ('log_audit', [
        (r'(日志审计|审计平台|日志管理平台)', 9, True),
        (r'syslog-ng|rsyslog', 8, True),
        (r'facility\s+(local|auth|kern|user)\.', 7, False),
        (r'log_source\s+|log_collector', 7, True),
        (r'日志源\s*(管理|配置|采集)', 7, False),
        (r'license.*管理', 6, False),
        (r'被动采集', 7, True),
    ]),
    ('bastion', [
        (r'(堡垒机|运维安全网关|跳板机)', 9, True),
        (r'(天玥|齐治|帕拉迪|启明)', 8, True),
        (r'access_policy|asset_group|command_filter', 7, True),
        (r'session_audit|session_record', 7, True),
        (r'应用发布\s*(服务器|程序)', 8, True),
        (r'AAA\s*(认证|配置)', 7, False),
        (r'资源\s*(管理|分组|授权|权限)', 6, False),
        (r'三权分立', 7, False),
        (r'交维\s*(人员|工作表)', 7, False),
    ]),
]


DEVICE_TYPE_MAP = {k: k for k, _ in SIGNATURES}


def detect_device_type(text: str) -> Optional[str]:
    """Detect device type: fast regex first, LLM for ambiguous cases."""
    import re
    text_lower = text.lower()
    scores: Dict[str, float] = {}
    strong_matches: Dict[str, int] = {}

    for device_type, patterns in SIGNATURES:
        score = 0
        strong_count = 0
        for pattern, weight, is_strong in patterns:
            if re.search(pattern, text_lower, re.IGNORECASE):
                score += weight
                if is_strong:
                    strong_count += 1
        if score > 0:
            scores[device_type] = score
            strong_matches[device_type] = strong_count

    if not scores:
        return None

    ranked = sorted(scores.items(),
                    key=lambda x: (strong_matches.get(x[0], 0), x[1]),
                    reverse=True)
    best_type, best_score = ranked[0]
    best_strong = strong_matches.get(best_type, 0)

    # Confident: many strong matches
    if best_strong >= 3:
        return best_type

    # Confident: 2+ strong matches AND clear score lead
    if best_strong >= 2 and (len(ranked) == 1 or best_score >= ranked[1][1] * 1.8):
        return best_type

    # Minimum threshold
    if best_strong == 0 and best_score < 14:
        return None

    # Ambiguous: fall back to LLM
    return None  # caller can use detect_with_llm() for precise classification


def detect_with_llm(text: str) -> Optional[str]:
    """Use LLM semantic analysis for precise device type detection."""
    from openai import OpenAI

    import os
    api_key = os.environ.get('DEEPSEEK_API_KEY', '')

    device_list = "\n".join([
        "- firewall: 防火墙/安全网关 (access-list, security-level, nameif, object-group)",
        "- switch: 交换机 (switchport, vlan, spanning-tree, port-channel)",
        "- vpn: VPN/加密隧道 (openvpn, ipsec, ike, remote X.X.X.X)",
        "- ddos: DDoS清洗设备 (ddos, 流量清洗, geoip, 黑洞路由)",
        "- waf: Web应用防火墙 (waf, 虚拟网线, 透明桥, xss, sql注入)",
        "- load_balancer: 负载均衡 (ltm pool, 负载均衡, health monitor, snat)",
        "- server: 服务器/操作系统 (PermitRootLogin, sshd_config, pam, /etc/)",
        "- bastion: 堡垒机/运维安全网关 (堡垒机, 天玥, 应用发布, AAA认证)",
        "- net_gate: 网闸/安全隔离 (网闸, aliasip, hactl, 冗余模式)",
        "- situational_awareness: 态势感知 (态势感知, monitor session, switchport monitor, 探针)",
        "- database: 数据库 (mariadb, postgresql, mysql, wsrep, innodb)",
        "- database_audit: 数据库审计 (DAS_Plugin, plugin.conf, audit.bin, 审计策略)",
        "- crypto_device: 密码设备 (密码机, USBKey, RSA密钥, ECC密钥)",
        "- vuln_scanner: 漏洞扫描 (Nessus, OpenVAS, 扫描策略, cve_id)",
        "- log_audit: 日志审计 (syslog-ng, rsyslog, 日志源, 被动采集)",
    ])

    prompt = f"""分析以下配置文件内容，判断它属于哪种设备类型。

可选设备类型:
{device_list}

配置文件内容:
```
{text[:3000]}
```

请只返回设备类型标识符（如 firewall, switch, vpn 等），不要返回其他内容。如果不确定，返回 unknown。"""

    try:
        client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com/v1")
        response = client.chat.completions.create(
            model="deepseek-chat",
            max_tokens=32,
            temperature=0,
            messages=[{"role": "user", "content": prompt}],
        )
        result = response.choices[0].message.content.strip().lower()

        # Validate result against known types
        valid_types = {k for k, _ in SIGNATURES}
        if result in valid_types:
            return result

        # Try to extract from response (in case LLM added extra text)
        for vt in valid_types:
            if vt in result:
                return vt
    except Exception:
        pass

    return None
