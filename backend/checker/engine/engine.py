import re
from typing import List, Dict, Set, Tuple, Optional
from .condition import eval_condition
from .loader import load_rules_for_device


# Reverse map: abstract path -> raw config key (for displaying original config line)
PATH_TO_RAW: Dict[str, str] = {
    'ssh.permit_root_login': 'PermitRootLogin',
    'password.enabled': 'PasswordAuthentication',
    'password.empty_passwords': 'PermitEmptyPasswords',
    'ports.ssh_port': 'Port',
    'ssh.protocol_version': 'Protocol',
    'login_fail_limit.max_attempts': 'MaxAuthTries',
    'session.timeout.seconds': 'ClientAliveInterval',
    'session.timeout.count': 'ClientAliveCountMax',
    'session.login_grace_time': 'LoginGraceTime',
    'services.x11_forwarding': 'X11Forwarding',
    'services.tcp_forwarding': 'AllowTcpForwarding',
    'remote_access.allowed_users': 'AllowUsers',
    'remote_access.allowed_groups': 'AllowGroups',
    'remote_access.listen_address': 'ListenAddress',
    'ssh.host_key': 'HostKey',
    'ssh.pubkey_authentication': 'PubkeyAuthentication',
    'auth.use_pam': 'UsePAM',
    'ssh.use_dns': 'UseDNS',
    'session.max_sessions': 'MaxSessions',
    'ssh.max_startups': 'MaxStartups',
    'ssh.authorized_keys_file': 'AuthorizedKeysFile',
    'ssh.permit_tunnel': 'PermitTunnel',
    'services.subsystem': 'Subsystem',
    'services.accept_env': 'AcceptEnv',
    'session.tcp_keepalive': 'TCPKeepAlive',
    'ssh.compression': 'Compression',
    'ssh.strict_modes': 'StrictModes',
    'ssh.ignore_rhosts': 'IgnoreRhosts',
    'ssh.rhosts_rsa_auth': 'RhostsRSAAuthentication',
    'ssh.hostbased_auth': 'HostbasedAuthentication',
    'auth.challenge_response': 'ChallengeResponseAuthentication',
    'auth.kerberos': 'KerberosAuthentication',
    'auth.gssapi_auth': 'GSSAPIAuthentication',
    'session.print_motd': 'PrintMotd',
    'session.print_last_log': 'PrintLastLog',
    'session.banner': 'Banner',
    'ssh.pid_file': 'PidFile',
    'audit.log_facility': 'SyslogFacility',
    'audit.log_level': 'LogLevel',
    'encryption.ciphers': 'Ciphers',
    'encryption.macs': 'MACs',
    'encryption.kex_algorithms': 'KexAlgorithms',
    'remote_access.deny_users': 'DenyUsers',
    'remote_access.deny_groups': 'DenyGroups',
    'remote_access.match_rule': 'Match',
    'ssh.gateway_ports': 'GatewayPorts',
    'ssh.permit_open': 'PermitOpen',
    'ssh.force_command': 'ForceCommand',
    'ssh.chroot_directory': 'ChrootDirectory',
    'ssh.version_addendum': 'VersionAddendum',
    'login_fail_limit.enabled': 'MaxAuthTries',
    'session.timeout.enabled': 'ClientAliveInterval',
    'services.ssh.enabled': 'Port',
}

# Keywords for evidence search (abstract path prefix -> raw config keywords)
PATH_KEYWORD_MAP: Dict[str, List[str]] = {
    'ssh.permit_root_login': ['PermitRootLogin'],
    'ssh.protocol_version': ['Protocol'],
    'services.telnet': ['telnet'],
    'services.ssh': ['sshd'],
    'password.': ['PasswordAuthentication', 'PermitEmptyPasswords'],
    'login_fail': ['MaxAuthTries', 'pam_tally', 'faillock'],
    'session.timeout': ['ClientAliveInterval', 'TMOUT'],
    'remote_access': ['AllowUsers', 'AllowGroups', 'ListenAddress', 'Match '],
    'audit.': ['auditd'],
    'firewall.': ['iptables', 'firewalld', 'ufw'],
    'ports.': ['Port ', 'ListenAddress'],
    'services.unnecessary': ['X11Forwarding', 'AllowTcpForwarding'],
    'patch.': ['unattended', 'yum-cron'],
}
ABSTRACT_PREFIXES = {'accounts.', 'audit.coverage', 'audit.policy', 'audit.log_content'}


def _find_config_item(path: str, config_items: List[Dict]) -> Optional[Dict]:
    """Find a config item by its abstract path or raw key."""
    for item in config_items:
        if item['key'] == path:
            return item
    # Try reverse mapping
    raw_key = PATH_TO_RAW.get(path)
    if raw_key:
        for item in config_items:
            if item['key'] == raw_key:
                return item
    return None


def _collect_paths(condition: Dict) -> Set[str]:
    paths: Set[str] = set()
    if 'path' in condition:
        paths.add(condition['path'])
    for k in ('all', 'any', 'not'):
        if k in condition:
            for sub in (condition[k] if isinstance(condition[k], list) else [condition[k]]):
                paths.update(_collect_paths(sub))
    return paths


def _get_keywords_for_paths(paths: Set[str]) -> Set[str]:
    keywords: Set[str] = set()
    for path in paths:
        pl = path.lower()
        if any(pl.startswith(p) for p in ABSTRACT_PREFIXES):
            continue
        for prefix, kws in PATH_KEYWORD_MAP.items():
            if pl.startswith(prefix.lower()):
                keywords.update(kws)
    return keywords


def _extract_evidence(condition: Dict, raw_config: str, config_items: List[Dict]) -> str:
    """Extract original config lines relevant to the condition, with line numbers."""
    if not raw_config:
        return ''
    paths = _collect_paths(condition)

    # Collect line numbers from matched config items
    relevant_lines: Set[int] = set()
    for path in paths:
        item = _find_config_item(path, config_items)
        if item and item.get('line', 0) > 0:
            relevant_lines.add(item['line'])
            # Also add the raw key line if different
            raw_key = PATH_TO_RAW.get(path)
            if raw_key:
                for ci in config_items:
                    if ci['key'] == raw_key and ci.get('line', 0) > 0:
                        relevant_lines.add(ci['line'])

    raw_lines = raw_config.splitlines()

    # If we have relevant lines from parsed config, show those ± context
    if relevant_lines:
        lines_out = []
        for lineno in sorted(relevant_lines):
            if 1 <= lineno <= len(raw_lines):
                stripped = raw_lines[lineno - 1].strip()
                if stripped and not stripped.startswith('#'):
                    lines_out.append(f'第{lineno}行: {stripped}')
        return '\n'.join(lines_out[:5])

    # Fallback: keyword search
    keywords = _get_keywords_for_paths(paths)
    if not keywords:
        return ''
    matched = []
    seen = set()
    for i, line in enumerate(raw_lines):
        stripped = line.strip()
        if not stripped or stripped in ('{', '}', '[', ']', '(', ')', ';'):
            continue
        if stripped.startswith('#') or stripped.startswith('!'):
            continue
        line_lower = stripped.lower()
        for kw in keywords:
            if re.search(r'\b' + re.escape(kw.lower()) + r'\b', line_lower):
                if stripped not in seen:
                    seen.add(stripped)
                    matched.append(f'第{i + 1}行: {stripped}')
                break
    return '\n'.join(matched[:5])


def _describe_actual(condition: Dict, config_items: List[Dict]) -> str:
    """Describe actual value with line number and non-compliance reason."""
    path = condition.get('path', '')
    op = condition.get('op', 'exists')

    if path:
        item = _find_config_item(path, config_items)
        line = item.get('line', 0) if item else 0
        val = item.get('value') if item else None
        raw_key = PATH_TO_RAW.get(path, path)

        if val is not None:
            line_info = f'第{line}行' if line > 0 else '配置中'
            if op in ('exists', 'not_exists'):
                return f'{line_info} {raw_key} = {val}'
            return f'{line_info} {raw_key} = {val}'
        if op == 'not_exists':
            return f'{path} 已配置 (不期望存在)'
        return f'{path} 未在配置中找到'

    # Compound conditions
    if 'all' in condition:
        parts = [_describe_actual(sub, config_items) for sub in condition['all']]
        return '; '.join(p for p in parts if p)
    if 'any' in condition:
        parts = [_describe_actual(sub, config_items) for sub in condition['any']]
        return '; '.join(p for p in parts if p)
    if 'not' in condition:
        return _describe_actual(condition['not'], config_items)
    return ''


def _describe_expected(condition: Dict) -> str:
    """Describe expected value for non-compliance explanation."""
    op = condition.get('op', 'exists')
    value = condition.get('value')
    if op == 'exists':
        return '应配置此项'
    if op == 'not_exists':
        return '不应配置此项'
    if op == 'eq':
        return f'应等于 {value}'
    if op == 'neq':
        return f'不应等于 {value}'
    if op in ('gt', 'gte'):
        return f'应 ≥ {value}'
    if op in ('lt', 'lte'):
        return f'应 ≤ {value}'
    if op == 'in':
        vals = ', '.join(value) if isinstance(value, list) else str(value)
        return f'应包含: {vals}'
    if op == 'not_in':
        vals = ', '.join(value) if isinstance(value, list) else str(value)
        return f'不应包含: {vals}'
    if op == 'regex':
        return f'应匹配正则: {value}'
    return ''


def run_check(standard: str, device_type: str, parsed_config: Dict, raw_config: str = '') -> List[Dict]:
    rules = load_rules_for_device(standard, device_type)
    config_items = parsed_config.get('config_items', [])
    results = []

    for rule in rules:
        condition = rule.get('condition', {})
        try:
            passed = eval_condition(condition, config_items) if condition else True
        except Exception:
            passed = False

        severity = rule.get('severity', 'mid')

        failure_reason = rule.get('failure_reason', '')
        if passed:
            results.append({
                'rule_id': rule['id'],
                'status': 'pass',
                'severity': severity,
                'category': rule.get('category', ''),
                'description': rule.get('description', ''),
                'actual_value': '',
                'expected_value': '',
                'suggestion': '',
                'evidence': '',
                'failure_reason': '',
            })
        else:
            actual = _describe_actual(condition, config_items)
            expected = _describe_expected(condition)
            evidence = _extract_evidence(condition, raw_config, config_items)
            results.append({
                'rule_id': rule['id'],
                'status': 'fail',
                'severity': severity,
                'category': rule.get('category', ''),
                'description': rule.get('description', ''),
                'actual_value': actual,
                'expected_value': expected,
                'suggestion': rule.get('remediation', ''),
                'evidence': evidence,
                'failure_reason': failure_reason,
            })

    return results
