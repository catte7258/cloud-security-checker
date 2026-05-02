import re
from .base import BaseParser, ParseResult, ConfigItem


# Map raw SSH config keys to abstract security rule paths
KEY_MAP = {
    'PermitRootLogin': 'ssh.permit_root_login',
    'PasswordAuthentication': 'password.enabled',
    'PermitEmptyPasswords': 'password.empty_passwords',
    'Port': 'ports.ssh_port',
    'Protocol': 'ssh.protocol_version',
    'MaxAuthTries': 'login_fail_limit.max_attempts',
    'ClientAliveInterval': 'session.timeout.seconds',
    'ClientAliveCountMax': 'session.timeout.count',
    'LoginGraceTime': 'session.login_grace_time',
    'X11Forwarding': 'services.x11_forwarding',
    'AllowTcpForwarding': 'services.tcp_forwarding',
    'AllowUsers': 'remote_access.allowed_users',
    'AllowGroups': 'remote_access.allowed_groups',
    'ListenAddress': 'remote_access.listen_address',
    'HostKey': 'ssh.host_key',
    'PubkeyAuthentication': 'ssh.pubkey_authentication',
    'UsePAM': 'auth.use_pam',
    'UseDNS': 'ssh.use_dns',
    'MaxSessions': 'session.max_sessions',
    'MaxStartups': 'ssh.max_startups',
    'AuthorizedKeysFile': 'ssh.authorized_keys_file',
    'PermitTunnel': 'ssh.permit_tunnel',
    'Subsystem': 'services.subsystem',
    'AcceptEnv': 'services.accept_env',
    'TCPKeepAlive': 'session.tcp_keepalive',
    'Compression': 'ssh.compression',
    'StrictModes': 'ssh.strict_modes',
    'IgnoreRhosts': 'ssh.ignore_rhosts',
    'RhostsRSAAuthentication': 'ssh.rhosts_rsa_auth',
    'HostbasedAuthentication': 'ssh.hostbased_auth',
    'ChallengeResponseAuthentication': 'auth.challenge_response',
    'KerberosAuthentication': 'auth.kerberos',
    'GSSAPIAuthentication': 'auth.gssapi_auth',
    'PrintMotd': 'session.print_motd',
    'PrintLastLog': 'session.print_last_log',
    'Banner': 'session.banner',
    'PidFile': 'ssh.pid_file',
    'SyslogFacility': 'audit.log_facility',
    'LogLevel': 'audit.log_level',
    'Ciphers': 'encryption.ciphers',
    'MACs': 'encryption.macs',
    'KexAlgorithms': 'encryption.kex_algorithms',
    'DenyUsers': 'remote_access.deny_users',
    'DenyGroups': 'remote_access.deny_groups',
    'Match': 'remote_access.match_rule',
    'GatewayPorts': 'ssh.gateway_ports',
    'PermitOpen': 'ssh.permit_open',
    'ForceCommand': 'ssh.force_command',
    'ChrootDirectory': 'ssh.chroot_directory',
    'VersionAddendum': 'ssh.version_addendum',
}


class ServerParser(BaseParser):
    def parse(self, text: str) -> ParseResult:
        items = []
        found_abstract = set()  # track which abstract keys have values
        for i, line in enumerate(self._lines(text), 1):
            stripped = line.strip()
            if not stripped or stripped.startswith('#') or stripped.startswith(';'):
                continue
            if '=' in stripped:
                key, _, val = stripped.partition('=')
                key, val = key.strip(), val.strip()
            elif re.match(r'^\w+\s+\S', stripped):
                parts = stripped.split(None, 1)
                if len(parts) == 2:
                    key, val = parts[0], parts[1]
                else:
                    continue
            else:
                continue

            # Add raw key
            items.append(ConfigItem(key, val, i))

            # Add mapped abstract key if applicable
            if key in KEY_MAP:
                mapped = KEY_MAP[key]
                items.append(ConfigItem(mapped, val, i))
                found_abstract.add(mapped)

                # Derive .enabled flags from concrete values
                self._add_derived(items, found_abstract, mapped, val)

        # After parsing all lines, add inferred defaults for missing paths
        self._add_defaults(items, found_abstract)
        return ParseResult('server', items)

    def _add_derived(self, items, found, mapped, val):
        """Add derived flags when a related config key is present."""
        if mapped == 'login_fail_limit.max_attempts':
            items.append(ConfigItem('login_fail_limit.enabled', 'true', 0))
            found.add('login_fail_limit.enabled')
        if mapped in ('session.timeout.seconds', 'session.login_grace_time'):
            if 'session.timeout.enabled' not in found:
                items.append(ConfigItem('session.timeout.enabled', 'true', 0))
                found.add('session.timeout.enabled')
        if mapped == 'password.enabled':
            found.add('password.enabled')
        if mapped in ('ports.ssh_port', 'ssh.protocol_version'):
            if 'services.ssh.enabled' not in found:
                items.append(ConfigItem('services.ssh.enabled', 'true', 0))
                found.add('services.ssh.enabled')

    def _add_defaults(self, items, found):
        """Infer default values for paths not found in config.
        Absence of certain config keys IS meaningful information."""
        # services.telnet: not in SSH config = disabled
        if 'services.telnet.enabled' not in found:
            items.append(ConfigItem('services.telnet.enabled', 'false', 0))
        # services.unnecessary_disabled: SSH config exists = some services are managed
        if 'services.unnecessary_disabled' not in found:
            if 'services.ssh.enabled' in found:
                items.append(ConfigItem('services.unnecessary_disabled', 'partial', 0))
        # remote_access.whitelist_enabled: if no AllowUsers/AllowGroups, not enabled
        if 'remote_access.whitelist_enabled' not in found:
            items.append(ConfigItem('remote_access.whitelist_enabled', 'false', 0))
        # accounts.*: abstract checks, mark as needing manual inspection
        for acc_path in ['accounts.default_removed', 'accounts.guest_disabled',
                          'accounts.default_password_changed', 'accounts.default_password_accounts',
                          'accounts.unique_identifier', 'accounts.duplicate_uids']:
            if acc_path not in found:
                items.append(ConfigItem(acc_path, '需手动检查', 0))
        # audit.* paths: not in SSH config
        for aud_path in ['audit.policy_enabled', 'audit.log_login_events', 'audit.log_privilege_use',
                          'audit.logging_enabled', 'audit.log_content_complete',
                          'audit.coverage_all_users', 'audit.coverage_all_events']:
            if aud_path not in found:
                items.append(ConfigItem(aud_path, '此配置文件不包含审计配置', 0))
        # firewall.*
        for fw_path in ['firewall.enabled', 'firewall.default_policy']:
            if fw_path not in found:
                items.append(ConfigItem(fw_path, '此配置文件不包含防火墙配置', 0))
        # patch.*
        for pt_path in ['patch.auto_update_enabled', 'patch.critical_missing']:
            if pt_path not in found:
                items.append(ConfigItem(pt_path, '此配置文件不包含补丁配置', 0))
        # ports.unnecessary_closed
        if 'ports.unnecessary_closed' not in found:
            items.append(ConfigItem('ports.unnecessary_closed', 'partial', 0))
        # CLOUD rule paths: cloud management platform checks, not in SSH config
        for cpath in [
            'access_control.account_management.enabled', 'access_control.least_privilege.enforced',
            'access_control.shared_accounts.disabled', 'access_control.mfa.enabled',
            'access_control.password_policy.min_length', 'access_control.password_policy.complexity_enabled',
            'business_continuity.backup.enabled', 'business_continuity.backup.frequency_hours',
            'business_continuity.backup.recovery_testing.passed',
            'data_security.transmission.tls_enabled', 'data_security.transmission.tls_version',
            'data_security.transmission.weak_ciphers_disabled', 'data_security.classification.enabled',
            'data_security.classification.sensitive_data_identified', 'data_security.data_masking.enabled',
            'intrusion_prevention.antimalware.enabled', 'intrusion_prevention.antimalware.realtime_scanning',
            'intrusion_prevention.antimalware.signature_updated',
            'vulnerability_management.scanning.enabled', 'vulnerability_management.scanning.frequency_days',
            'vulnerability_management.patching.high_risk_fixed',
            'network_security.access_control.firewall_rules.enabled',
            'network_security.access_control.least_access_principle',
            'network_security.access_control.network_segmentation.enabled',
            'network_security.border_protection.firewall_deployed',
            'network_security.border_protection.ids_ips.enabled',
            'network_security.border_protection.ddos_protection.enabled',
            'audit.logging.enabled', 'audit.log_retention_days', 'audit.audit_scope.user_activities',
        ]:
            if cpath not in found:
                items.append(ConfigItem(cpath, '云平台管理配置，非SSH配置项', 0))
        # password policy: needs PAM config, not SSH
        for pp in ['password.min_length', 'password.complexity', 'password.complexity_enabled']:
            if pp not in found:
                items.append(ConfigItem(pp, '此配置文件为SSH配置，不包含系统密码策略(PAM)', 0))
        # remote_access
        if 'remote_access.allowed_ips' not in found:
            items.append(ConfigItem('remote_access.allowed_ips', '未配置IP白名单', 0))
