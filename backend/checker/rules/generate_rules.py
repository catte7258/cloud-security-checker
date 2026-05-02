"""
从Obsidian安全基线库批量生成Checker规则文件
用法: python generate_rules.py
"""
import os, sys, yaml
from pathlib import Path

OBSIDIAN_DIR = Path(r"D:/git/my_obsidian/安全基线库")
RULES_BASE = Path(__file__).parent
STANDARD = ["等保2.0三级"]

# ============================================================
# 规则生成器
# ============================================================
RULES = []

def rule(device_type, category, severity, idx, desc, condition, remediation, failure_reason=""):
    """生成一条规则"""
    prefix_map = {
        'firewall': 'FW', 'server': 'SRV', 'switch': 'SW', 'vpn': 'VPN',
        'bastion': 'BAS', 'vuln_scanner': 'VS', 'log_audit': 'LA',
        'ddos': 'DD', 'waf': 'WAF', 'load_balancer': 'LB',
        'situational_awareness': 'SA', 'net_gate': 'NG', 'database': 'DB',
        'database_audit': 'DA', 'crypto_device': 'CD'
    }
    prefix = prefix_map.get(device_type, device_type.upper())
    cat_map = {
        '访问控制': 'AC', '身份鉴别': 'IA', '安全审计': 'AU',
        '入侵防范': 'ID', '数据安全': 'DA', '设备安全': 'DS',
        '网络安全': 'NS', '边界安全': 'BC'
    }
    cat_prefix = cat_map.get(category, category)
    rid = f"{prefix}-{cat_prefix}-{idx:02d}"
    RULES.append({
        'id': rid, 'standard': STANDARD, 'category': category,
        'device_type': device_type, 'severity': severity,
        'description': desc, 'condition': condition,
        'remediation': remediation, 'failure_reason': failure_reason
    })

def write_rules():
    """将所有规则写入对应设备类型目录"""
    by_device = {}
    for r in RULES:
        dt = r['device_type']
        by_device.setdefault(dt, []).append(r)

    for dt, rules in sorted(by_device.items()):
        out_dir = RULES_BASE / dt
        out_dir.mkdir(parents=True, exist_ok=True)
        # 清理旧文件
        for old in out_dir.glob("*.yaml"):
            old.unlink()
        for r in rules:
            fpath = out_dir / f"{r['id'].lower()}.yaml"
            content = {
                'id': r['id'],
                'standard': r['standard'],
                'category': r['category'],
                'device_type': r['device_type'],
                'severity': r['severity'],
                'description': r['description'],
            }
            if r.get('failure_reason'):
                content['failure_reason'] = r['failure_reason']
            content['condition'] = r['condition']
            content['remediation'] = r['remediation']
            with open(fpath, 'w', encoding='utf-8') as f:
                f.write(yaml.dump(content, allow_unicode=True, default_flow_style=False, sort_keys=False))
            print(f"  Wrote: {fpath}")
    print(f"\nTotal: {len(RULES)} rules across {len(by_device)} device types")

# ============================================================
# 1. 防火墙 (Firewall)
# ============================================================
def gen_firewall():
    dt = 'firewall'
    # 访问控制
    rule(dt, '访问控制', 'high', 1,
        '应配置三权分立管理员账号，使用12位复杂密码（大小写字母+数字+符号）',
        {'all': [
            {'path': 'account.three_role_separation', 'op': 'eq', 'value': True},
            {'path': 'account.password_length', 'op': 'gte', 'value': 12},
            {'path': 'account.password_complexity', 'op': 'eq', 'value': True}
        ]},
        '1. 系统管理 → 管理员配置\n2. 分别创建系统管理员、安全管理员、审计管理员\n3. 使用密码生成器生成12位复杂密码')
    rule(dt, '访问控制', 'high', 2,
        'WEB控制台仅允许VPN、堡垒机、运维监控室、紧急运维地址访问，禁止全地址访问管理口',
        {'all': [
            {'path': 'web_console.ip_restriction_enabled', 'op': 'eq', 'value': True},
            {'path': 'web_console.default_deny_all', 'op': 'eq', 'value': True}
        ]},
        '1. WEB控制台访问控制 → 添加允许策略（来源：带外管理区管理地址）\n2. 添加拒绝策略（全部区域全部地址）\n3. 三层接口关闭SSH/WEBUI/Telnet')
    rule(dt, '访问控制', 'high', 3,
        '访问控制策略应精细化，精确安全域、源目IP、端口，目的IP禁止any（互联网访问除外）',
        {'all': [
            {'path': 'policy.destination_ip_no_any', 'op': 'eq', 'value': True},
            {'path': 'policy.each_rule_has_description', 'op': 'eq', 'value': True}
        ]},
        '1. 逐条检查安全策略\n2. 每条策略精确到安全域、源IP、目的IP、端口\n3. 互联网访问除外，其余目的IP不得使用any\n4. 每条策略添加作用描述')
    rule(dt, '访问控制', 'mid', 4,
        '应在管理口以外的三层接口上关闭SSH、WEBUI、Telnet功能',
        {'all': [
            {'path': 'interface.l3_ssh_disabled', 'op': 'eq', 'value': True},
            {'path': 'interface.l3_webui_disabled', 'op': 'eq', 'value': True},
            {'path': 'interface.l3_telnet_disabled', 'op': 'eq', 'value': True}
        ]},
        '在深信服每个接口或安全域中逐一关闭SSH/WEBUI/Telnet功能（默认开启），仅在管理口开启远程功能')

    # 身份鉴别
    rule(dt, '身份鉴别', 'high', 1,
        '应配置带外管理口地址及网关，开启WEBUI、SSH、SNMP访问权限',
        {'all': [
            {'path': 'management.oob_ip_configured', 'op': 'eq', 'value': True},
            {'path': 'management.oob_gateway_configured', 'op': 'eq', 'value': True}
        ]},
        '1. 配置带外管理口地址\n2. 配置带外管理口网关\n3. 开启WEBUI、SSH、SNMP访问权限')
    rule(dt, '身份鉴别', 'high', 2,
        '应导入正式授权文件并确保授权有效',
        {'path': 'license.valid', 'op': 'eq', 'value': True},
        '1. 获取网关ID及硬件信息\n2. 发给厂商申请授权\n3. 导入授权文件\n4. 验证授权状态')

    # 安全审计
    rule(dt, '安全审计', 'high', 1,
        '应配置远程日志服务器，外发安全日志、应用控制日志、流量审计日志、用户认证日志、SSL VPN日志',
        {'all': [
            {'path': 'log_server.configured', 'op': 'eq', 'value': True},
            {'path': 'log_server.security_log_enabled', 'op': 'eq', 'value': True},
            {'path': 'log_server.app_control_log_enabled', 'op': 'eq', 'value': True}
        ]},
        '1. 日志配置中勾选日志服务器\n2. 配置日志服务器地址\n3. 勾选外发安全日志、应用控制日志、流量审计日志、用户认证日志、SSL VPN用户日志')
    rule(dt, '安全审计', 'mid', 2,
        '应配置SNMP团体字为Inspurzabbix，限制源IP为带内地址段',
        {'all': [
            {'path': 'snmp.community', 'op': 'eq', 'value': 'Inspurzabbix'},
            {'path': 'snmp.source_ip_restricted', 'op': 'eq', 'value': True}
        ]},
        '配置SNMP团体字为Inspurzabbix，允许访问的源IP限制为带内地址段')

    # 入侵防范
    rule(dt, '入侵防范', 'high', 1,
        '应开启全局IPS和全局AV防护功能',
        {'all': [
            {'path': 'security.ips_enabled', 'op': 'eq', 'value': True},
            {'path': 'security.av_enabled', 'op': 'eq', 'value': True}
        ]},
        '在网络 → 安全防护中开启全局IPS和全局AV')
    rule(dt, '入侵防范', 'high', 2,
        '应配置全局高危端口过滤',
        {'path': 'security.high_risk_port_filter', 'op': 'eq', 'value': True},
        '在安全策略中配置全局高危端口过滤规则')
    rule(dt, '入侵防范', 'mid', 3,
        '应开启外网防DoS功能和本机DOS防护',
        {'all': [
            {'path': 'ddos.external_dos_enabled', 'op': 'eq', 'value': True},
            {'path': 'ddos.local_dos_enabled', 'op': 'eq', 'value': True}
        ]},
        '开启外网防DoS功能，内到外/外到内DDOS检测（仅监测不做动作），开启本机DOS防护')

    # 设备安全
    rule(dt, '设备安全', 'high', 1,
        '应配置HA主备模式，心跳口使用LACP聚合，开启配置同步',
        {'all': [
            {'path': 'ha.mode', 'op': 'eq', 'value': 'active_standby'},
            {'path': 'ha.heartbeat_aggregation', 'op': 'eq', 'value': 'LACP'},
            {'path': 'ha.config_sync_enabled', 'op': 'eq', 'value': True}
        ]},
        '1. 选择前两个业务口做HA心跳口\n2. 配置为LACP聚合口\n3. 配置高可用双机热备\n4. 开启配置同步')
    rule(dt, '设备安全', 'mid', 2,
        '上线前应通过acheck巡检并升级补丁包，设备升级至厂商推荐版本',
        {'all': [
            {'path': 'version.pre_deployment_checked', 'op': 'eq', 'value': True},
            {'path': 'version.is_recommended', 'op': 'eq', 'value': True}
        ]},
        '1. 上线前通过acheck巡检\n2. 根据巡检结果升级补丁包\n3. 升级至厂商推荐版本（深信服: 8.0.75 / 山石: 5.5R6P25-v6）')
    rule(dt, '设备安全', 'mid', 3,
        '应将SYSLOG、NTP、SNMP等管理用途流量指定为管理区网络',
        {'path': 'management.oob_traffic_separation', 'op': 'eq', 'value': True},
        '在带外管理中，将SYSLOG、NTP、SNMP等功能选择网络为管理区')

    # 网络安全
    rule(dt, '网络安全', 'high', 1,
        '应配置NTP时间同步服务',
        {'path': 'ntp.enabled', 'op': 'eq', 'value': True},
        '在系统配置中开启NTP并配置NTP服务器地址')
    rule(dt, '网络安全', 'mid', 2,
        '病毒库版本应保持最新，支持自动更新或手动获取升级包',
        {'any': [
            {'path': 'av.auto_update_enabled', 'op': 'eq', 'value': True},
            {'path': 'av.latest_version', 'op': 'eq', 'value': True}
        ]},
        '1. 若可出外网：开启自动更新\n2. 若不可出外网：咨询厂商获取升级包手动更新')

# ============================================================
# 2. 服务器/操作系统 (Server)
# ============================================================
def gen_server():
    dt = 'server'
    # 访问控制
    rule(dt, '访问控制', 'high', 1,
        'Windows: 密码复杂度应至少包含大写字母、小写字母、数字、字符中三类',
        {'path': 'password.complexity_enabled', 'op': 'eq', 'value': True},
        '控制面板 → 管理工具 → 本地安全策略 → 账户策略 → 密码策略 → 密码必须符合复杂性要求 → 启用')
    rule(dt, '访问控制', 'high', 2,
        'Linux: 密码长度最小8位，至少包含大小写字母、数字、特殊字符中3类',
        {'all': [
            {'path': 'password.min_length', 'op': 'gte', 'value': 8},
            {'path': 'password.min_class', 'op': 'gte', 'value': 3}
        ]},
        '编辑 /etc/security/pwquality.conf: minlen=8, minclass=3\nUbuntu: /etc/pam.d/common-password 添加 minclass=3 minlen=8')
    rule(dt, '访问控制', 'high', 3,
        '应删除或停用多余/过期账户，禁止共享账户，修改默认口令',
        {'all': [
            {'path': 'accounts.no_extra_accounts', 'op': 'eq', 'value': True},
            {'path': 'accounts.default_password_changed', 'op': 'eq', 'value': True}
        ]},
        'Windows: Administrator口令不为空，控制面板检查多余账户\nLinux: 检查UID=0用户，passwd -l锁定多余用户')
    rule(dt, '访问控制', 'high', 4,
        '应配置账户锁定策略：登录失败10次锁定30分钟',
        {'all': [
            {'path': 'account_lockout.threshold', 'op': 'lte', 'value': 10},
            {'path': 'account_lockout.duration', 'op': 'gte', 'value': 30}
        ]},
        'Windows: 本地安全策略 → 账户锁定策略，设置阈值10次，锁定时间30分钟\nLinux: pam_faillock.so deny=10 unlock_time=1800')
    rule(dt, '访问控制', 'mid', 5,
        '应禁止使用最近5次使用过的密码',
        {'path': 'password.remember_count', 'op': 'gte', 'value': 5},
        'Windows: 强制密码历史设置为5\nLinux: /etc/pam.d/system-auth 添加 remember=5')

    # 身份鉴别
    rule(dt, '身份鉴别', 'high', 1,
        '应禁止root/Administrator以外的UID=0用户存在',
        {'path': 'accounts.no_extra_uid_zero', 'op': 'eq', 'value': True},
        'Linux: awk -F: \'$3==0{print $1}\' /etc/passwd | grep -v root\nWindows: 检查Administrators组成员')
    rule(dt, '身份鉴别', 'high', 2,
        '应禁止空密码账户存在，禁止空密码SSH登录',
        {'all': [
            {'path': 'accounts.no_empty_passwords', 'op': 'eq', 'value': True},
            {'path': 'ssh.permit_empty_passwords', 'op': 'eq', 'value': 'no'}
        ]},
        'Linux: awk -F: \'length($2)==0{print $1}\' /etc/shadow\n/etc/ssh/sshd_config: PermitEmptyPasswords no')
    rule(dt, '身份鉴别', 'mid', 3,
        '应设置密码到期前7天提醒',
        {'path': 'password.warn_age', 'op': 'eq', 'value': 7},
        '编辑 /etc/login.defs: PASS_WARN_AGE 7')
    rule(dt, '身份鉴别', 'mid', 4,
        '应设置登录超时600秒，不显示上次登录用户名',
        {'all': [
            {'path': 'session.timeout', 'op': 'gte', 'value': 600},
            {'path': 'session.hide_last_user', 'op': 'eq', 'value': True}
        ]},
        'Linux: /etc/profile 添加 export TMOUT=600\nWindows: 交互式登录:不显示最后的用户名 → 启用')
    rule(dt, '身份鉴别', 'high', 5,
        'SSH远程桌面空闲会话15分钟后应锁定（Windows）',
        {'path': 'rdp.idle_session_lock', 'op': 'eq', 'value': True},
        'gpedit.msc → 远程桌面服务 → 会话时间限制 → 设置活动但空闲的远程桌面服务会话的时间限制 → 15分钟')

    # 安全审计
    rule(dt, '安全审计', 'high', 1,
        '应开启auditd审计服务和rsyslog日志服务',
        {'all': [
            {'path': 'audit.auditd_enabled', 'op': 'eq', 'value': True},
            {'path': 'audit.rsyslog_enabled', 'op': 'eq', 'value': True}
        ]},
        'Linux: systemctl start auditd && systemctl start rsyslog\nWindows: 审核策略全部设置为成功或成功/失败')
    rule(dt, '安全审计', 'high', 2,
        '应配置SSH日志级别为INFO，记录登录和注销活动',
        {'path': 'ssh.log_level', 'op': 'eq', 'value': 'INFO'},
        '/etc/ssh/sshd_config: LogLevel INFO')
    rule(dt, '安全审计', 'mid', 3,
        'Windows: 应审计策略更改、登录事件、对象访问、进程跟踪、系统事件等',
        {'all': [
            {'path': 'audit.policy_change', 'op': 'eq', 'value': 'success'},
            {'path': 'audit.logon_events', 'op': 'eq', 'value': 'success,failure'}
        ]},
        '本地安全策略 → 审核策略 → 全部开启审核（成功/成功+失败）')

    # 入侵防范
    rule(dt, '入侵防范', 'high', 1,
        '应关闭高危端口（Windows: 135/139/445，Linux: 25等）',
        {'path': 'ports.high_risk_closed', 'op': 'eq', 'value': True},
        'Windows: netstat -an 检查135/139/445\nLinux: ss -tnl 检查，iptables关闭高危端口')
    rule(dt, '入侵防范', 'high', 2,
        '应开启操作系统防火墙',
        {'path': 'firewall.enabled', 'op': 'eq', 'value': True},
        'Windows: 控制面板 → Windows防火墙 → 启用\nLinux: systemctl start firewalld / ufw enable')
    rule(dt, '入侵防范', 'mid', 3,
        '应关闭非必要的系统服务（Alerter/Computer Browser/Messenger/remote Registry等）',
        {'path': 'services.unnecessary_closed', 'op': 'eq', 'value': True},
        'Windows: 服务管理器检查\nLinux: chkconfig --list 检查并关闭isdn/portmap/sendmail/netfs/ftp/telnet/rlogin')
    rule(dt, '入侵防范', 'mid', 4,
        '应修改SSH默认端口为非常用端口',
        {'path': 'ssh.port', 'op': 'neq', 'value': 22},
        '编辑 /etc/ssh/sshd_config 修改Port值为非常用端口')
    rule(dt, '入侵防范', 'low', 5,
        '应设置屏幕保护自动锁定（Windows: 10分钟）',
        {'path': 'screen_lock.enabled', 'op': 'eq', 'value': True},
        '控制面板 → 外观 → 显示 → 屏幕保护程序，等待10分钟，恢复时使用密码保护')

    # 数据安全
    rule(dt, '数据安全', 'mid', 1,
        '用户配置文件权限正确：passwd/shadow/group/gshadow权限',
        {'all': [
            {'path': 'file_perms.passwd', 'op': 'eq', 'value': '0644'},
            {'path': 'file_perms.shadow', 'op': 'eq', 'value': '0400'}
        ]},
        'chmod 0644 /etc/passwd /etc/group\nchmod 0400 /etc/shadow /etc/gshadow\nchown root:root /etc/passwd /etc/shadow /etc/group /etc/gshadow')
    rule(dt, '数据安全', 'low', 2,
        'Windows应关机时清除虚拟内存页面文件',
        {'path': 'security.clear_virtual_memory', 'op': 'eq', 'value': True},
        '本地安全策略 → 安全选项 → 关机:清除虚拟内存页面文件 → 已启用')

# ============================================================
# 3. 交换机 (Switch)
# ============================================================
def gen_switch():
    dt = 'switch'
    rule(dt, '访问控制', 'high', 1,
        '外网链路应双线双路由接入，交换机设备间互联使用标准链路（华三2×10G+1×1G/浪思2×40G+1×10G）',
        {'path': 'topology.dual_line_dual_route', 'op': 'eq', 'value': True},
        '1. 分线交换机配置双线接入\n2. 配置双路由\n3. 华三: 2条10G+1条1G互联 / 浪思: 2条40G+1条10G互联')
    rule(dt, '访问控制', 'high', 2,
        '交换机端口从前往后用，聚合组号与端口号相对应',
        {'all': [
            {'path': 'port.planning_front_to_back', 'op': 'eq', 'value': True},
            {'path': 'port.aggregation_group_matches_port', 'op': 'eq', 'value': True}
        ]},
        '1. 外网链路交换机端口从前往后用\n2. 聚合组号与端口号保持一致\n3. 服务器连接端口从前往后用')
    rule(dt, '访问控制', 'mid', 3,
        '同一设备下行链路应按设备分组聚合（同设备2条一组）',
        {'path': 'aggregation.per_device_grouping', 'op': 'eq', 'value': True},
        '连接同一台设备的链路组成一组链路聚合，不可跨设备混聚')
    rule(dt, '访问控制', 'mid', 4,
        '上下联端口监控应已配置',
        {'path': 'monitoring.uplink_downlink_configured', 'op': 'eq', 'value': True},
        '在网管系统中添加上下联端口监控，设置告警阈值')

    rule(dt, '身份鉴别', 'high', 1,
        '应配置交换机管理口IP和默认网关',
        {'all': [
            {'path': 'management.ip_configured', 'op': 'eq', 'value': True},
            {'path': 'management.gateway_configured', 'op': 'eq', 'value': True}
        ]},
        '配置管理口IP地址和默认网关，确保带外管理可达')
    rule(dt, '身份鉴别', 'high', 2,
        '应关闭不必要的管理服务（Telnet等），仅开启SSH管理',
        {'all': [
            {'path': 'services.telnet_disabled', 'op': 'eq', 'value': True},
            {'path': 'services.ssh_enabled', 'op': 'eq', 'value': True}
        ]},
        '关闭Telnet服务，仅保留SSH作为远程管理方式')
    rule(dt, '身份鉴别', 'mid', 3,
        '应配置AAA认证或本地强密码认证',
        {'path': 'auth.aaa_or_strong_password', 'op': 'eq', 'value': True},
        '配置AAA认证服务器或本地至少12位强密码')

    rule(dt, '安全审计', 'high', 1,
        '应配置SNMP监控并限制访问源IP',
        {'all': [
            {'path': 'snmp.configured', 'op': 'eq', 'value': True},
            {'path': 'snmp.source_ip_restricted', 'op': 'eq', 'value': True}
        ]},
        '配置SNMPv3或SNMPv2c+访问控制列表，限制允许查询的源IP')

# ============================================================
# 4. VPN
# ============================================================
def gen_vpn():
    dt = 'vpn'
    rule(dt, '访问控制', 'high', 1,
        'VPN用户密码应符合复杂度要求，使用统一命名规则vpn_XX',
        {'all': [
            {'path': 'user.password_complexity', 'op': 'eq', 'value': True},
            {'path': 'user.naming_rule', 'op': 'eq', 'value': 'vpn_XX'}
        ]},
        '1. 导入交维人员名单\n2. 统一命名vpn_XX\n3. 设置复杂且唯一的密码')
    rule(dt, '访问控制', 'high', 2,
        '资源管理仅添加必要的堡垒机地址，对用户分配资源进行角色授权',
        {'all': [
            {'path': 'resources.limited_to_bastion', 'op': 'eq', 'value': True},
            {'path': 'resources.role_authorized', 'op': 'eq', 'value': True}
        ]},
        '1. 仅添加两个区堡垒机地址\n2. 对导入的用户分配资源\n3. 配置角色授权')
    rule(dt, '访问控制', 'mid', 3,
        '应配置虚拟地址池，以虚拟IP为源地址访问资源（组建集群前操作）',
        {'path': 'virtual_ip.pool_configured', 'op': 'eq', 'value': True},
        '1. 配置虚拟地址池\n2. 核心交换机添加到虚拟路由网段的路由，下一跳指向VPN互联地址\n3. 组建集群前操作')
    rule(dt, '设备安全', 'high', 1,
        '应配置集群模式（分发器+选举），新版国密VPN需密码卡激活',
        {'path': 'cluster.configured', 'op': 'eq', 'value': True},
        '1. 一台作为分发器，一台通过优先级选举\n2. 国密VPN需密码卡激活（保护口令12345678）\n3. 密码卡需长期插在设备上')
    rule(dt, '设备安全', 'mid', 2,
        'VPN互联地址配在LAN口，管理地址配置在DMZ口，有万兆光口时交换eth1和eth7',
        {'all': [
            {'path': 'deployment.lan_for_interconnect', 'op': 'eq', 'value': True},
            {'path': 'deployment.dmz_for_management', 'op': 'eq', 'value': True}
        ]},
        '1. VPN互联地址配在LAN口\n2. 管理地址配置在DMZ口\n3. 如有万兆光口：通过工具交换eth1和eth7')
    rule(dt, '安全审计', 'high', 1,
        '应配置SNMP团体字为Inspurzabbix，限制源IP为带内地址段',
        {'all': [
            {'path': 'snmp.community', 'op': 'eq', 'value': 'Inspurzabbix'},
            {'path': 'snmp.source_ip_restricted', 'op': 'eq', 'value': True}
        ]},
        '配置SNMP团体字为Inspurzabbix，源IP限制为带内地址段')
    rule(dt, '设备安全', 'mid', 3,
        '设备应升级至厂商推荐版本：7.6.8R2+acheck打补丁',
        {'path': 'version.is_recommended', 'op': 'eq', 'value': True},
        '联系厂商升级至7.6.8R2+acheck打补丁')

# ============================================================
# 5. 堡垒机 (Bastion)
# ============================================================
def gen_bastion():
    dt = 'bastion'
    rule(dt, '访问控制', 'high', 1,
        '应配置账户IP限制，仅允许VPN、堡垒机、监控室运维主机、紧急内部管理地址访问',
        {'path': 'access_control.ip_restriction_enabled', 'op': 'eq', 'value': True},
        '堡垒机管理界面 → 访问控制 → 限制登录IP为VPN、堡垒机、监控室运维主机、紧急内部管理地址')
    rule(dt, '访问控制', 'high', 2,
        '应根据交维工作表添加组织结构及人员账号，密码使用AAA认证',
        {'all': [
            {'path': 'user.organizational_structure_created', 'op': 'eq', 'value': True},
            {'path': 'user.aaa_authentication', 'op': 'eq', 'value': True}
        ]},
        '1. 根据交维工作表添加二线及一线组织结构\n2. 添加人员账号（可批量导入）\n3. 密码使用AAA认证')
    rule(dt, '访问控制', 'high', 3,
        '应配置资源权限：添加资源分组、资源账户，按队列登录权限分配资源',
        {'all': [
            {'path': 'resource.group_created', 'op': 'eq', 'value': True},
            {'path': 'resource.account_added', 'op': 'eq', 'value': True},
            {'path': 'resource.permission_assigned', 'op': 'eq', 'value': True}
        ]},
        '1. 添加资源分组并添加资源\n2. 网络设备SSH管理账户，安全设备WEB管理账户\n3. 按Hardware表权限分配\n4. 绑定用户及资源')
    rule(dt, '访问控制', 'mid', 4,
        '应配置AAA认证：互联网配置SDWAN地址，政务外配置网闸地址',
        {'path': 'aaa.sdwan_and_netgate_configured', 'op': 'eq', 'value': True},
        '新增AAA认证配置：互联网配置SDWAN地址，政务外配置网闸地址')
    rule(dt, '身份鉴别', 'high', 1,
        '应完成系统初始化和授权导入，修改默认密码',
        {'all': [
            {'path': 'system.initialized', 'op': 'eq', 'value': True},
            {'path': 'license.imported', 'op': 'eq', 'value': True},
            {'path': 'account.default_password_changed', 'op': 'eq', 'value': True}
        ]},
        '1. 完成System Initialization\n2. 下载授权申请文件发给启明工程师获取正式授权\n3. 修改sysadmin默认密码')
    rule(dt, '设备安全', 'high', 1,
        '应部署应用发布服务器并完成注册（Windows Server 2016）',
        {'all': [
            {'path': 'app_publishing.server_deployed', 'op': 'eq', 'value': True},
            {'path': 'app_publishing.registered', 'op': 'eq', 'value': True}
        ]},
        '1. 部署Windows Server 2016\n2. 添加远程桌面服务、会话主机、授权角色\n3. 安装应用发布程序\n4. 组件管理 → 组件注册')
    rule(dt, '安全审计', 'high', 1,
        '应配置NTP时间同步、Syslog日志外发、SNMP监控',
        {'all': [
            {'path': 'ntp.enabled', 'op': 'eq', 'value': True},
            {'path': 'syslog.enabled', 'op': 'eq', 'value': True},
            {'path': 'snmp.enabled', 'op': 'eq', 'value': True}
        ]},
        '1. 系统管理 → 时间管理配置NTP\n2. 日志配置中配置Syslog外发\n3. 配置SNMP')

# ============================================================
# 6. 漏洞扫描 (Vulnerability Scanner)
# ============================================================
def gen_vuln_scanner():
    dt = 'vuln_scanner'
    rule(dt, '设备安全', 'high', 1,
        '应导入正式授权证书（完全付款情况），记录序列号发给绿盟厂家申请',
        {'all': [
            {'path': 'license.imported', 'op': 'eq', 'value': True},
            {'path': 'license.is_official', 'op': 'eq', 'value': True}
        ]},
        '1. 记录漏洞扫描盒子序列号\n2. 邮寄绿盟厂家王远(18660193108)申请授权\n3. 确认为正式证书（完全付款情况）后导入')
    rule(dt, '访问控制', 'high', 1,
        '应限制登录地址仅允许VPN、堡垒机、监控室运维主机、紧急内部管理地址',
        {'path': 'access_control.login_ip_restricted', 'op': 'eq', 'value': True},
        '在系统管理 → 访问控制中配置允许登录的IP地址白名单')
    rule(dt, '访问控制', 'high', 2,
        '应修改管理账户为强密码（大小写+特殊符号）',
        {'path': 'account.strong_password', 'op': 'eq', 'value': True},
        '修改admin账户密码为强密码，如: Tzx193++skct')
    rule(dt, '设备安全', 'high', 2,
        '应配置自动更新并更新到最新病毒库及版本',
        {'all': [
            {'path': 'update.auto_update_enabled', 'op': 'eq', 'value': True},
            {'path': 'update.latest_signature', 'op': 'eq', 'value': True}
        ]},
        '在安全策略中配置自动更新，更新至最新病毒库及版本')
    rule(dt, '安全审计', 'high', 1,
        '应配置NTP时间同步',
        {'path': 'ntp.enabled', 'op': 'eq', 'value': True},
        '系统管理 → 时间设置 → 配置NTP服务器')

# ============================================================
# 7. 日志审计 (Log Audit)
# ============================================================
def gen_log_audit():
    dt = 'log_audit'
    rule(dt, '设备安全', 'high', 1,
        '应完成授权激活（H3C License管理平台申请并导入激活文件）',
        {'path': 'license.activated', 'op': 'eq', 'value': True},
        '1. 下载主机信息文件\n2. H3C License管理平台 → License激活申请\n3. 上传License文件\n4. 确认激活成功')
    rule(dt, '访问控制', 'high', 1,
        '三权分立账户密码应符合规则：第1位大写+第2-3位小写+第4-6位数字+第7-8位特殊字符+第9-12位小写',
        {'path': 'account.password_complies_rule', 'op': 'eq', 'value': True},
        '将系统自带三权分立账户密码改为符合规则的强密码')
    rule(dt, '访问控制', 'high', 2,
        '应配置登录地址限制仅允许VPN、堡垒机、监控室运维主机、紧急内部管理地址',
        {'path': 'access_control.login_ip_restricted', 'op': 'eq', 'value': True},
        '三权分立账户分别配置登录地址白名单')
    rule(dt, '安全审计', 'high', 1,
        '应添加全部网络及安全设备为日志源（被动采集），验证日志收集正常',
        {'all': [
            {'path': 'log_sources.all_devices_added', 'op': 'eq', 'value': True},
            {'path': 'log_sources.collection_verified', 'op': 'eq', 'value': True}
        ]},
        '1. 配置 → 数据来源 → 被动采集\n2. 逐个新增或批量导入日志源\n3. 产生测试日志验证收集')
    rule(dt, '设备安全', 'high', 2,
        '应升级至厂商推荐版本：SecCenterCSAP-SA-V-E1803',
        {'path': 'version.is_recommended', 'op': 'eq', 'value': True},
        '配置 → 系统升级 → 上传升级包 → 一键升级至E1803')
    rule(dt, '网络安全', 'high', 1,
        '应配置NTP同步，复用平台NTP服务器',
        {'path': 'ntp.enabled', 'op': 'eq', 'value': True},
        '配置 → 系统管理 → 全局设置 → 时间管理 → 开启NTP同步')
    rule(dt, '身份鉴别', 'high', 1,
        '首次登录后应立即修改默认密码或创建新管理员账号并删除默认账号',
        {'path': 'account.default_password_changed', 'op': 'eq', 'value': True},
        '登录 https://IP → 修改admin默认密码（secCsap@12345）→ 创建新管理员并删除默认账号')

# ============================================================
# 8. DDOS
# ============================================================
def gen_ddos():
    dt = 'ddos'
    rule(dt, '设备安全', 'high', 1,
        '应联系厂商导入正式授权（中新金盾/绿盟/H3C）',
        {'path': 'license.imported', 'op': 'eq', 'value': True},
        '1. 联系厂商索要授权\n2. 在WEB界面导入授权\n3. 绿盟双主模式: DDOS01为Master, DDOS02为Slave')
    rule(dt, '设备安全', 'high', 2,
        '应配置集群/双主模式及心跳口同步',
        {'all': [
            {'path': 'cluster.configured', 'op': 'eq', 'value': True},
            {'path': 'cluster.sync_enabled', 'op': 'eq', 'value': True}
        ]},
        '1. 选择一个非通道口作为心跳口\n2. 配置集群同步地址\n3. 绿盟: 配置Active-Active，开启实时状态同步600秒\n4. H3C: 主管理添加节点，等待60秒激活')
    rule(dt, '访问控制', 'high', 1,
        '应配置三元账号（分别在三个用户组创建）',
        {'path': 'account.three_role_separation', 'op': 'eq', 'value': True},
        '1. 在三个用户组分别创建三元账号\n2. 密码使用复杂密码')
    rule(dt, '访问控制', 'high', 2,
        '应配置登录IP限制，仅允许堡垒机和应用发布服务器地址登录',
        {'path': 'access_control.login_ip_restricted', 'op': 'eq', 'value': True},
        '创建账号时配置允许登录的IP地址，包含堡垒机和应用发布服务器地址')
    rule(dt, '入侵防范', 'high', 1,
        '应配置防御模式为流量控制模式，将云中心公网地址全部添加为防护主机',
        {'all': [
            {'path': 'defense.mode', 'op': 'eq', 'value': 'flow_control'},
            {'path': 'defense.all_public_ips_added', 'op': 'eq', 'value': True}
        ]},
        '1. 选择流量控制模式\n2. 将云中心公网地址全部添加为防护主机')
    rule(dt, '入侵防范', 'high', 2,
        '应配置依据带宽的防护参数（100M/500M/1G/1G以上）',
        {'path': 'defense.bandwidth_params_configured', 'op': 'eq', 'value': True},
        '配置系统防护参数及按带宽级别的主机防护参数')
    rule(dt, '入侵防范', 'high', 3,
        '应配置禁止国外IP访问（GeoIP规则）',
        {'path': 'defense.geoip_block_enabled', 'op': 'eq', 'value': True},
        '1. 中新金盾: 主机状态配置公网IP后禁止国外IP\n2. 绿盟: 配置GeoIP规则，源地区中国取反，目标0.0.0.0/0丢弃\n3. H3C: 除中国地址外其他拒绝')
    rule(dt, '安全审计', 'high', 1,
        '应配置SNMP监控（SNMPv1/v2c/v3）',
        {'path': 'snmp.configured', 'op': 'eq', 'value': True},
        '配置SNMP视图、用户、团体名称、访问源地址和访问权限')
    rule(dt, '网络安全', 'high', 1,
        '应配置NTP时间同步和日志服务器',
        {'all': [
            {'path': 'ntp.enabled', 'op': 'eq', 'value': True},
            {'path': 'log_server.enabled', 'op': 'eq', 'value': True}
        ]},
        '1. 配置NTP服务器\n2. 配置日志服务器地址')

# ============================================================
# 9. WAF
# ============================================================
def gen_waf():
    dt = 'waf'
    rule(dt, '设备安全', 'high', 1,
        '应导入授权（深信服: 网关ID申请序列号 / 启明星辰: 申请授权码）',
        {'path': 'license.imported', 'op': 'eq', 'value': True},
        '1. 深信服: 获取网关ID → 发厂商 → 申请授权序列号 → WEB填写\n2. 启明星辰: 联系厂商申请授权码 → WEB填写')
    rule(dt, '设备安全', 'high', 2,
        '应配置HA主主模式，心跳口配置为HA不同步（地址加-HA后缀）',
        {'all': [
            {'path': 'ha.mode', 'op': 'eq', 'value': 'active_active'},
            {'path': 'ha.heartbeat_no_sync', 'op': 'eq', 'value': True}
        ]},
        '1. 选择前两个业务口做HA心跳口\n2. 地址加-HA后缀防止同步\n3. 配置对端互联地址\n4. 开启配置同步')
    rule(dt, '访问控制', 'high', 1,
        '业务接口应配置为虚拟网线/透明桥模式，开启端口联动',
        {'all': [
            {'path': 'interface.mode', 'op': 'in', 'value': ['virtual_wire', 'transparent_bridge']},
            {'path': 'interface.port_linkage_enabled', 'op': 'eq', 'value': True}
        ]},
        '1. 深信服: 第一个万兆口为untrust(上联防火墙)，第二个为trust(下联核心)，配置虚拟网线\n2. 启明星辰: 前两个万兆口配置透明桥\n3. 开启端口联动组')
    rule(dt, '访问控制', 'high', 2,
        'WAF配置全放通策略，通过防火墙明细路由和核心策略路由控制流量，过WAF流量全部防护',
        {'path': 'policy.pass_through_with_protection', 'op': 'eq', 'value': True},
        '1. 配置全放通策略\n2. 通过防火墙/核心路由控制哪些流量过WAF\n3. 过WAF流量全部进行安全防护')
    rule(dt, '入侵防范', 'high', 1,
        '应开启外到内、内到外双向安全防护',
        {'all': [
            {'path': 'security.external_to_internal', 'op': 'eq', 'value': True},
            {'path': 'security.internal_to_external', 'op': 'eq', 'value': True}
        ]},
        '1. 深信服: 在安全防护中开启外到内和内到外\n2. 启明星辰: 基于业务配置防护模板，填写业务信息和防护模板')
    rule(dt, '访问控制', 'mid', 3,
        'WEB控制台仅允许VPN、堡垒机、应用发布、运维监控室、紧急运维地址访问，三层接口关闭SSH/WEBUI/Telnet',
        {'all': [
            {'path': 'web_console.white_list_enabled', 'op': 'eq', 'value': True},
            {'path': 'interface.remote_disabled_on_l3', 'op': 'eq', 'value': True}
        ]},
        '1. 配置WEB控制台白名单\n2. 在每个接口或安全域中关闭SSH/WEBUI/Telnet（默认开启）')
    rule(dt, '身份鉴别', 'high', 1,
        '应配置三权分立管理员账号，12位复杂密码（密码生成器）',
        {'all': [
            {'path': 'account.three_role_separation', 'op': 'eq', 'value': True},
            {'path': 'account.password_length', 'op': 'gte', 'value': 12}
        ]},
        '1. 创建系统管理员/安全管理员/审计管理员\n2. 使用密码生成器生成12位复杂密码')
    rule(dt, '安全审计', 'high', 1,
        '应配置SNMP（Inspurzabbix）、NTP、日志服务器',
        {'all': [
            {'path': 'snmp.community', 'op': 'eq', 'value': 'Inspurzabbix'},
            {'path': 'ntp.enabled', 'op': 'eq', 'value': True},
            {'path': 'log_server.enabled', 'op': 'eq', 'value': True}
        ]},
        '1. 配置SNMP团体字Inspurzabbix，源IP限制带内地址段\n2. 配置NTP（WEB服务会重启）\n3. 配置日志服务器')
    rule(dt, '设备安全', 'mid', 3,
        '上线前通过acheck巡检并升级至推荐版本，有IPv6业务时开启双栈',
        {'all': [
            {'path': 'version.pre_deployment_checked', 'op': 'eq', 'value': True},
            {'path': 'version.is_recommended', 'op': 'eq', 'value': True}
        ]},
        '1. acheck巡检并升级补丁\n2. 升级至推荐版本（深信服: 8.0.23 / 启明星辰: V7081）\n3. 如有IPv6业务，开启IPv4/IPv6双栈')

# ============================================================
# 10. 负载均衡 (Load Balancer)
# ============================================================
def gen_load_balancer():
    dt = 'load_balancer'
    rule(dt, '设备安全', 'high', 1,
        '设备应升级至厂商推荐版本7.0.8R7并通过acheck巡检',
        {'all': [
            {'path': 'version.is_recommended', 'op': 'eq', 'value': True},
            {'path': 'version.pre_deployment_checked', 'op': 'eq', 'value': True}
        ]},
        '1. 升级至7.0.8R7\n2. 上线前通过acheck（纪元平台）巡检打包')
    rule(dt, '设备安全', 'high', 2,
        '若出厂链路授权不足应联系厂商扩容至20条链路',
        {'path': 'license.link_count', 'op': 'gte', 'value': 20},
        '联系厂商进行链路扩容，扩到20条')
    rule(dt, '设备安全', 'high', 3,
        '应配置HA主备模式，开启链路故障检测和MAC地址同步',
        {'all': [
            {'path': 'ha.mode', 'op': 'eq', 'value': 'active_standby'},
            {'path': 'ha.link_fault_detection', 'op': 'eq', 'value': True},
            {'path': 'ha.mac_sync', 'op': 'eq', 'value': True}
        ]},
        '1. 配置HA主备模式\n2. 切换条件只添加主用运营商和防火墙互联检测\n3. 开启链路故障检测\n4. 开启MAC地址同步（全部地址加入）')
    rule(dt, '访问控制', 'high', 1,
        '应配置聚合端口（LACP动态模式），创建与运营商和防火墙互联的VLAN子接口',
        {'all': [
            {'path': 'aggregation.mode', 'op': 'eq', 'value': 'LACP'},
            {'path': 'aggregation.vlan_subinterfaces_created', 'op': 'eq', 'value': True}
        ]},
        '1. 两个万兆口配置LACP动态聚合\n2. 创建运营商/防火墙互联VLAN子接口\n3. 配置聚合端口描述')
    rule(dt, '访问控制', 'mid', 2,
        '公网IP逐个配置到接口且配置WAN属性，每条链路开启健康检查',
        {'all': [
            {'path': 'interface.wan_property_set', 'op': 'eq', 'value': True},
            {'path': 'interface.health_check_enabled', 'op': 'eq', 'value': True}
        ]},
        '1. 公网IP逐个配置到接口\n2. 配置WAN属性\n3. 每条链路开启健康检查\n4. 配置详细接口描述')
    rule(dt, '网络安全', 'high', 1,
        '应配置到内部网段的路由，根据业务出网策略配置智能路由',
        {'all': [
            {'path': 'routing.internal_routes_configured', 'op': 'eq', 'value': True},
            {'path': 'routing.smart_routing_configured', 'op': 'eq', 'value': True}
        ]},
        '1. 配置到内部网段路由，无需访问公网的网段不添加\n2. 根据出网策略配置智能路由\n3. 存在一条默认路由包含全部WAN链路')
    rule(dt, '访问控制', 'high', 3,
        '应限制登录地址仅允许堡垒机、应用发布服务器',
        {'path': 'access_control.login_restricted_to_bastion', 'op': 'eq', 'value': True},
        '在用户配置中限制允许管理设备的IP地址（仅堡垒机和应用发布服务器）')
    rule(dt, '身份鉴别', 'high', 1,
        '应添加三元账号',
        {'path': 'account.three_role_separation', 'op': 'eq', 'value': True},
        '在用户管理中添加三元账号（系统管理员/安全管理员/审计管理员）')
    rule(dt, '安全审计', 'high', 1,
        '应配置SNMP（Inspurzabbix）、NTP、Syslog日志',
        {'all': [
            {'path': 'snmp.community', 'op': 'eq', 'value': 'Inspurzabbix'},
            {'path': 'ntp.enabled', 'op': 'eq', 'value': True},
            {'path': 'syslog.enabled', 'op': 'eq', 'value': True}
        ]},
        '1. 配置SNMP团体字Inspurzabbix，源IP限制带内地址段\n2. 配置NTP\n3. 配置Syslog并设置日志等级')

# ============================================================
# 11. 态势感知 (Situational Awareness)
# ============================================================
def gen_situational_awareness():
    dt = 'situational_awareness'
    rule(dt, '设备安全', 'high', 1,
        '探针应配置平台地址，平台应配置探针接入',
        {'all': [
            {'path': 'probe.platform_address_configured', 'op': 'eq', 'value': True},
            {'path': 'platform.probe_access_configured', 'op': 'eq', 'value': True}
        ]},
        '1. 探针中配置指向平台的地址\n2. 平台上配置探针接入')
    rule(dt, '设备安全', 'high', 2,
        '应配置受监控内网IP组，完整定义内网服务器和终端IP范围，禁止使用0.0.0.0-255.255.255.255',
        {'all': [
            {'path': 'monitoring.internal_ip_configured', 'op': 'eq', 'value': True},
            {'path': 'monitoring.no_catch_all_range', 'op': 'eq', 'value': True}
        ]},
        '1. 定义内网服务器IP范围和终端IP范围\n2. 将内网IP范围配置完整\n3. 不能配置0.0.0.0-255.255.255.255')
    rule(dt, '设备安全', 'high', 3,
        '应配置业务服务器（业务名称、重要级别、关联服务器）',
        {'all': [
            {'path': 'business.server_name_configured', 'op': 'eq', 'value': True},
            {'path': 'business.severity_configured', 'op': 'eq', 'value': True}
        ]},
        '1. 配置业务名称\n2. 定义业务重要级别\n3. 从已知服务器中添加关联')
    rule(dt, '设备安全', 'high', 4,
        '核心交换机应配置端口镜像：源为防火墙聚合口流量，目的为探针互联接口',
        {'all': [
            {'path': 'switch.mirror_configured', 'op': 'eq', 'value': True},
            {'path': 'switch.mirror_source_is_firewall', 'op': 'eq', 'value': True}
        ]},
        '浪思: monitor session 1, source port-channel1/2 both, dest Ethernet1/11\n华三: 参考标准端口镜像配置')
    rule(dt, '访问控制', 'high', 1,
        '管理账户应为强密码（大小写+特殊符号），限制登录地址',
        {'all': [
            {'path': 'account.strong_password', 'op': 'eq', 'value': True},
            {'path': 'account.login_ip_restricted', 'op': 'eq', 'value': True}
        ]},
        '1. 修改管理账户为强密码\n2. 限制登录地址')
    rule(dt, '安全审计', 'high', 1,
        '探针应配置SNMP外发（Inspurzabbix），平台告警限制带内地址访问',
        {'all': [
            {'path': 'snmp.probe_export_enabled', 'op': 'eq', 'value': True},
            {'path': 'snmp.platform_alarm_restricted', 'op': 'eq', 'value': True}
        ]},
        '1. 探针配置SNMP外发，团体字Inspurzabbix\n2. 平台告警限制带内地址访问\n3. 平台管理仅限互联地址访问')
    rule(dt, '安全审计', 'mid', 2,
        '态势感知平台应配置Syslog外发',
        {'path': 'syslog.platform_export_enabled', 'op': 'eq', 'value': True},
        '态势感知平台 → 响应工具 → 开放共享 → 配置Syslog外发')
    rule(dt, '设备安全', 'mid', 5,
        '应升级至推荐版本：平台3.0.62+acheck / 探针3.0.36+acheck',
        {'all': [
            {'path': 'version.platform', 'op': 'eq', 'value': '3.0.62'},
            {'path': 'version.probe', 'op': 'eq', 'value': '3.0.36'}
        ]},
        '1. 态势感知平台升级至3.0.62+acheck打补丁\n2. 态势感知探针升级至3.0.36+acheck打补丁')

# ============================================================
# 12. 网闸 (Network Gate/Gap)
# ============================================================
def gen_net_gate():
    dt = 'net_gate'
    rule(dt, '设备安全', 'high', 1,
        '应联系厂商获取最新授权和升级包，导入后重启网闸',
        {'all': [
            {'path': 'license.imported', 'op': 'eq', 'value': True},
            {'path': 'system.upgraded_and_rebooted', 'op': 'eq', 'value': True}
        ]},
        '1. 联系厂家获取最新授权和升级包\n2. 导入后重启网闸\n3. 网御星云默认: 内网 https://10.0.0.1:8889 外网 https://10.0.0.2:8889')
    rule(dt, '设备安全', 'high', 2,
        '应配置HA一主一备，工作模式两台保持一致（都抢占或都不抢占），ARP更新改为1s',
        {'all': [
            {'path': 'ha.roles', 'op': 'eq', 'value': 'master_backup'},
            {'path': 'ha.mode_consistent', 'op': 'eq', 'value': True},
            {'path': 'ha.arp_update', 'op': 'lte', 'value': 1}
        ]},
        '1. 一主一备，工作模式两台一致\n2. HA端口四个地方(主内/主外/备内/备外)一致\n3. ARP更新时间从默认30s改为1s\n4. 两侧都配完才能协商成功')
    rule(dt, '设备安全', 'high', 3,
        '应配置链路聚合（802.3ad/冗余模式），配置别名接口和虚拟地址',
        {'all': [
            {'path': 'interface.aggregation_configured', 'op': 'eq', 'value': True},
            {'path': 'interface.alias_and_virtual_ip_configured', 'op': 'eq', 'value': True}
        ]},
        '1. 物理口改为冗余模式，高级设置802.3ad\n2. 配置eth0管理地址接入带外管理\n3. 业务网段别名接口+虚拟地址（可使用脚本批量刷入）')
    rule(dt, '访问控制', 'high', 1,
        '应配置三权分立密码（12位强口令），限制登录IP（仅堡垒机、应用发布服务器、应急地址）',
        {'all': [
            {'path': 'account.three_role_separation', 'op': 'eq', 'value': True},
            {'path': 'account.password_strong', 'op': 'eq', 'value': True},
            {'path': 'access_control.login_restricted', 'op': 'eq', 'value': True}
        ]},
        '1. 默认四个权限账号改为12位强口令\n2. 限制登录IP为堡垒机/应用发布服务器/应急地址\n3. 中网云安: 默认管理口10.0.0.3/24, https://IP:8181')
    rule(dt, '设备安全', 'mid', 4,
        '网御星云低端网闸默认通道200应放开至400',
        {'path': 'system.channel_limit', 'op': 'gte', 'value': 400},
        '联系厂商工程师将通道数从200放开到400')
    rule(dt, '安全审计', 'high', 1,
        '应配置SNMP、NTP、日志服务器',
        {'all': [
            {'path': 'snmp.configured', 'op': 'eq', 'value': True},
            {'path': 'ntp.enabled', 'op': 'eq', 'value': True},
            {'path': 'log_server.enabled', 'op': 'eq', 'value': True}
        ]},
        '1. 集中管理主机IP中填写SNMP主机\n2. 配置NTP\n3. 配置日志服务器')
    rule(dt, '设备安全', 'mid', 5,
        '网御星云应安装全部补丁包：052/028/082/087/103/124/145/088等',
        {'path': 'version.all_patches_installed', 'op': 'eq', 'value': True},
        '按顺序安装: 052系统更新 → 028更新(第四次) → 082更新(第五次) → 087安全传输 → 103资源冲突 → 124密码加固 → 145系统更新 → 088双机同步(按需)')
    rule(dt, '访问控制', 'mid', 2,
        '内外网业务路由应单独配置',
        {'path': 'routing.internal_external_separated', 'op': 'eq', 'value': True},
        '内外网分别配置业务路由')

# ============================================================
# 13. 数据库 (Database)
# ============================================================
def gen_database():
    dt = 'database'
    rule(dt, '身份鉴别', 'high', 1,
        '数据库密码应至少包含大小写字母、数字、特殊字符中三类，长度≥8位',
        {'all': [
            {'path': 'password.complexity_class', 'op': 'gte', 'value': 3},
            {'path': 'password.min_length', 'op': 'gte', 'value': 8}
        ]},
        'MariaDB/PostgreSQL: 产品预置密码复杂度策略，使用弱密码登录测试验证')
    rule(dt, '数据安全', 'high', 1,
        '所有密码应采用哈希加密存放，不以明文形式在界面显示',
        {'path': 'password.hash_encrypted', 'op': 'eq', 'value': True},
        'MariaDB: select * from mysql.user验证密码非明文\nPostgreSQL: 检查密码存储方式')
    rule(dt, '设备安全', 'high', 1,
        '应集群部署防止单点故障，主节点故障后秒级切换',
        {'path': 'ha.cluster_deployed', 'op': 'eq', 'value': True},
        'MariaDB: 删除mariadb-server的pod验证自恢复\nPostgreSQL: 删除stolon-keeper的pod验证自恢复')
    rule(dt, '边界安全', 'high', 1,
        '数据库最大并发连接数应限制为8192，角色连接数限制为150',
        {'all': [
            {'path': 'connection.max_connections', 'op': 'lte', 'value': 8192},
            {'path': 'connection.role_max_connections', 'op': 'lte', 'value': 150}
        ]},
        '1. 模拟并发用户连接测试8192限制\n2. 模拟单一用户连接测试150限制')
    rule(dt, '边界安全', 'high', 2,
        'MariaDB应通过ingress方式仅暴露一个统一连接地址，防止多主写入冲突',
        {'path': 'network.unified_ingress_address', 'op': 'eq', 'value': True},
        '查看svc endpoint是否为ingress pod ip')
    rule(dt, '数据安全', 'high', 2,
        'MariaDB应关闭外键检查（防止并行回放数据不一致），PostgreSQL从节点开启只读',
        {'any': [
            {'path': 'mariadb.fk_checks_disabled', 'op': 'eq', 'value': True},
            {'path': 'postgresql.slave_read_only', 'op': 'eq', 'value': True}
        ]},
        'MariaDB: select variables like "wsrep_slave_FK_checks"\nPostgreSQL: 登录从节点模拟数据写入验证只读')
    rule(dt, '边界安全', 'high', 3,
        'K8S Service应关闭NodePort，防止内部通信端口暴露到外网',
        {'path': 'network.nodeport_disabled', 'op': 'eq', 'value': True},
        'kubectl get svc -n common | grep -i nodeport（应无结果）')

# ============================================================
# 14. 数据库审计 (Database Audit)
# ============================================================
def gen_database_audit():
    dt = 'database_audit'
    rule(dt, '设备安全', 'high', 1,
        '应完成安装部署：数据盘挂载/data、audit.bin MD5校验、执行install.sh',
        {'all': [
            {'path': 'deployment.disk_mounted', 'op': 'eq', 'value': True},
            {'path': 'deployment.md5_verified', 'op': 'eq', 'value': True},
            {'path': 'deployment.install_completed', 'op': 'eq', 'value': True}
        ]},
        '1. 创建/data目录挂载/dev/vdb并配置fstab\n2. 上传audit.bin到/data，MD5比对fee36610f045b3ab6651a1a05438a5ab\n3. 关闭所有SSH连接后执行./install.sh')
    rule(dt, '设备安全', 'high', 2,
        '应向网域工程师申请功能授权和虚拟设备授权并导入',
        {'all': [
            {'path': 'license.function_license_imported', 'op': 'eq', 'value': True},
            {'path': 'license.virtual_device_license_imported', 'op': 'eq', 'value': True}
        ]},
        '1. 将产品序号、授权中心ID及设备ID发给网域工程师申请\n2. 导入授权\n3. 注意：试用授权仅4个/90天')
    rule(dt, '设备安全', 'high', 3,
        '应在数据库服务器上部署引流插件（export-lin64.zip），配置plugin.conf并启动',
        {'all': [
            {'path': 'agent.plugin_deployed', 'op': 'eq', 'value': True},
            {'path': 'agent.plugin_running', 'op': 'eq', 'value': True}
        ]},
        '1. 上传解压export-lin64.zip\n2. ./start_up.sh生成Local_CID\n3. 编辑plugin.conf（引擎IP/端口/网卡/CID/授权码）\n4. ./start_up.sh启动\n5. ps -ef | grep DAS_Plugin_x64验证进程')
    rule(dt, '设备安全', 'high', 4,
        '应配置审计策略：新增IP地址对象、新增应用系统、配置推荐审计策略（入库+告警）',
        {'all': [
            {'path': 'audit.ip_objects_added', 'op': 'eq', 'value': True},
            {'path': 'audit.policy_configured', 'op': 'eq', 'value': True}
        ]},
        '1. 策略配置 → 策略对象 → 新增IP地址\n2. 策略配置 → 审计策略 → 新增应用系统\n3. 选择数据库 → 推荐审计策略，响应方式入库+告警')
    rule(dt, '访问控制', 'high', 1,
        '三个默认管理账户应修改为强密码并限制登录地址',
        {'all': [
            {'path': 'account.all_default_passwords_changed', 'op': 'eq', 'value': True},
            {'path': 'account.login_ip_restricted', 'op': 'eq', 'value': True}
        ]},
        '1. 修改admin/audit/config三个账户为强密码\n2. 限制登录地址仅允许VPN、堡垒机、监控室、紧急地址')
    rule(dt, '安全审计', 'high', 1,
        '应配置NTP时间同步、Syslog日志、SNMP',
        {'all': [
            {'path': 'ntp.enabled', 'op': 'eq', 'value': True},
            {'path': 'syslog.enabled', 'op': 'eq', 'value': True},
            {'path': 'snmp.enabled', 'op': 'eq', 'value': True}
        ]},
        '1. 系统管理配置NTP\n2. 配置Syslog日志外发\n3. 配置SNMP')
    rule(dt, '设备安全', 'mid', 5,
        '应验证引流插件运行正确性：ping引擎、流量统计正常',
        {'all': [
            {'path': 'agent.engine_ping_ok', 'op': 'eq', 'value': True},
            {'path': 'agent.traffic_stats_normal', 'op': 'eq', 'value': True}
        ]},
        '1. 从服务器ping引擎业务口\n2. ./DAS_Check -n统计流量\n3. 查看/usr/local/plugin/log.d/plugin.log')

# ============================================================
# 15. 密码设备 (Crypto Device)
# ============================================================
def gen_crypto_device():
    dt = 'crypto_device'
    rule(dt, '设备安全', 'high', 1,
        '应完成初始化（清空所有密钥及管理信息），绑定3个管理员USBKey和1个操作员USBKey',
        {'all': [
            {'path': 'init.completed', 'op': 'eq', 'value': True},
            {'path': 'admin.key_count', 'op': 'eq', 'value': 3},
            {'path': 'operator.key_count', 'op': 'eq', 'value': 1}
        ]},
        '1. 初始化密码机及销毁密钥\n2. 依次插入3枚管理员USBKey（默认PIN: 12345678）\n3. 插入1枚操作员USBKey\n4. 操作员KEY需长期插在设备上')
    rule(dt, '设备安全', 'high', 2,
        '应生成RSA密钥对、ECC密钥对和对称密钥',
        {'all': [
            {'path': 'keys.rsa_generated', 'op': 'eq', 'value': True},
            {'path': 'keys.ecc_generated', 'op': 'eq', 'value': True},
            {'path': 'keys.symmetric_generated', 'op': 'eq', 'value': True}
        ]},
        '1. 输入密钥索引+用途+模长 → 生成RSA密钥对\n2. 生成ECC密钥对\n3. 生成对称密钥')
    rule(dt, '设备安全', 'high', 3,
        '应修改默认管理密码为复杂密码，配置网络IP后重启生效',
        {'all': [
            {'path': 'network.ip_configured', 'op': 'eq', 'value': True},
            {'path': 'account.default_password_changed', 'op': 'eq', 'value': True}
        ]},
        '1. 登录 https://192.168.1.2 (Admin/Admin1234)\n2. 修改网络设定 → 保存 → 重启\n3. 第一时间修改密码为复杂密码')
    rule(dt, '安全审计', 'high', 1,
        '应配置NTP时间同步、SNMP监控、Syslog日志外发',
        {'all': [
            {'path': 'ntp.enabled', 'op': 'eq', 'value': True},
            {'path': 'snmp.configured', 'op': 'eq', 'value': True},
            {'path': 'syslog.enabled', 'op': 'eq', 'value': True}
        ]},
        '1. 配置外部NTP服务器\n2. 设定SNMP管理IP和共同体名称\n3. 配置Syslog上送第三方日志系统')
    rule(dt, '设备安全', 'mid', 4,
        '密码设备应接入带内管理交换机，电0和电1默认绑定聚合模式(mode=1)',
        {'all': [
            {'path': 'network.connected_to_mgmt_switch', 'op': 'eq', 'value': True},
            {'path': 'network.port_bonding', 'op': 'eq', 'value': 'mode1'}
        ]},
        '1. 密码设备接入带内管理交换机\n2. 电0+电1双千兆电口默认绑定聚合，任一插入即可联通')


# ============================================================
# MAIN
# ============================================================
if __name__ == '__main__':
    print("Generating rules from Obsidian baseline library...")
    # 清空现有规则
    gen_firewall()
    gen_server()
    gen_switch()
    gen_vpn()
    gen_bastion()
    gen_vuln_scanner()
    gen_log_audit()
    gen_ddos()
    gen_waf()
    gen_load_balancer()
    gen_situational_awareness()
    gen_net_gate()
    gen_database()
    gen_database_audit()
    gen_crypto_device()
    write_rules()
