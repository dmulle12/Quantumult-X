#!/usr/bin/env python3
"""Validate the importable profile's structure, remote rules, and safe defaults."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "Quantumult-X.conf"
text = CONFIG.read_text(encoding="utf-8")
errors: list[str] = []
sections: dict[str, list[str]] = {}
current = None
for number, raw in enumerate(text.splitlines(), 1):
    line = raw.strip()
    if not line or line.startswith((";", "#", "//")):
        continue
    match = re.fullmatch(r"\[([^]]+)\]", line)
    if match:
        current = match.group(1).lower()
        if current in sections:
            errors.append(f"line {number}: duplicate section [{current}]")
        sections.setdefault(current, [])
        continue
    if current is None:
        errors.append(f"line {number}: content before first section")
    else:
        sections[current].append(line)

required = {"general", "dns", "policy", "server_remote", "server_local", "filter_remote", "rewrite_remote", "filter_local", "rewrite_local", "task_local", "mitm"}
missing = sorted(required - sections.keys())
if missing:
    errors.append("missing sections: " + ", ".join(f"[{name}]" for name in missing))

expected_options = {
    "general": [
        "network_check_url=http://wifi.vivo.com.cn/generate_204",
        "server_check_url=http://cp.cloudflare.com/generate_204",
        "fallback_udp_policy=reject",
        "geo_location_checker=http://ip-api.com/json/?fields=11024,https://github.com/dmulle12/rules/raw/main/js/qx-loc.js",
        "resource_parser_url = https://cdn.jsdelivr.net/gh/KOP-XIAO/QuantumultX@master/Scripts/resource-parser.js",
        "dns_exclusion_list=*.cmpassport.com, *.jegotrip.com.cn, *.icitymobile.mobi, id6.me, *.cmbchina.com",
        "dns_reject_domain_behavior=nxdomain",
        "excluded_routes=192.168.0.0/16, 172.16.0.0/12, 100.64.0.0/10, 10.0.0.0/8",
    ],
    "dns": [
        "no-system",
        "no-ipv6",
        "server=8.8.8.8",
        "server=8.8.4.4",
        "doh-server=https://dns.google/dns-query",
    ],
}
for section_name, options in expected_options.items():
    actual = sections.get(section_name, [])
    for option in options:
        if option not in actual:
            errors.append(f"[{section_name}] is missing selected option: {option}")
if ";prefer-doh3" not in text.splitlines():
    errors.append("the selected profile must keep prefer-doh3 commented out")
if "# resource_parser_url=https://github.com/dmulle12/rules/raw/main/js/qx-extract.js" not in text.splitlines():
    errors.append("the qx-extract.js parser reference must remain inactive as a comment")

expected_remote = [
    (
        "https://raw.githubusercontent.com/dmulle12/Quantumult-X/main/rulesets/lan.list",
        "Project-LAN",
        "direct",
    ),
    (
        "https://raw.githubusercontent.com/dmulle12/Quantumult-X/main/rulesets/cn-media.list",
        "Project-CN-Media",
        "proxy",
    ),
    (
        "https://raw.githubusercontent.com/dmulle12/Quantumult-X/main/rulesets/school.list",
        "Project-School",
        "proxy",
    ),
    (
        "https://raw.githubusercontent.com/dmulle12/Quantumult-X/main/rulesets/proxy-services.list",
        "Project-Proxy",
        "proxy",
    ),
    (
        "https://raw.githubusercontent.com/dmulle12/Quantumult-X/main/rulesets/direct-cn.list",
        "Project-Direct-CN",
        "direct",
    ),
]
remote = sections.get("filter_remote", [])
if len(remote) != len(expected_remote):
    errors.append(f"[filter_remote] must contain exactly {len(expected_remote)} first-party resources")
else:
    resource_pattern = re.compile(
        r"^(https://raw\.githubusercontent\.com/dmulle12/Quantumult-X/main/rulesets/[^,]+), "
        r"tag=([^,]+), force-policy=([^,]+), update-interval=(\d+), enabled=(true|false)$"
    )
    for index, (line, expected) in enumerate(zip(remote, expected_remote), 1):
        match = resource_pattern.fullmatch(line)
        if not match:
            errors.append(f"[filter_remote] line {index}: invalid first-party remote resource")
            continue
        url, tag, policy, interval, enabled = match.groups()
        if (url, tag, policy) != expected:
            errors.append(f"[filter_remote] line {index}: expected {expected[0]} with tag={expected[1]} and force-policy={expected[2]}")
        if int(interval) < 3600:
            errors.append(f"[filter_remote] line {index}: update interval must be at least one hour")
        if enabled != "true":
            errors.append(f"[filter_remote] line {index}: first-party rule resource must be enabled")

if sections.get("policy"):
    errors.append("[policy] must stay empty: no custom policy groups are defined (the BackCN group was removed)")
if "backcn" in text.lower():
    errors.append("BackCN reference found; the BackCN policy group was removed and must not be reintroduced")
if sections.get("rewrite_remote"):
    errors.append("[rewrite_remote] must be empty; no external rewrite feeds are allowed by default")
if sections.get("server_remote"):
    errors.append("[server_remote] must not contain a provider subscription in the template")
if sections.get("server_local"):
    errors.append("[server_local] must not contain a node in the template; Quantumult X requires the section to exist even when empty")
if sections.get("task_local"):
    errors.append("[task_local] must not contain a scheduled task in the template")
local = sections.get("filter_local", [])
expected_local = [
    "ip-cidr, 10.0.0.0/8, direct",
    "ip-cidr, 172.16.0.0/12, direct",
    "ip-cidr, 192.168.0.0/16, direct",
    "ip-cidr, 100.64.0.0/10, direct",
    "ip-cidr, 169.254.0.0/16, direct",
    "ip-cidr, 127.0.0.0/8, direct",
    "ip6-cidr, fc00::/7, direct",
    "ip6-cidr, fe80::/10, direct",
    "ip6-cidr, ::1/128, direct",
    "final, proxy",
]
if local != expected_local:
    errors.append("[filter_local] must contain only the explicit LAN CIDR ranges (mirroring lan.list) and the final proxy fallback, in that order")
if any(line.lower().startswith("geoip, lan") for line in local):
    errors.append("Quantumult X GeoIP uses country codes and has no 'lan' code; LAN must be matched with explicit CIDR rules")
if any(line.lower() == "geoip, cn, direct" for line in local):
    errors.append("China GeoIP direct fallback must remain remote so it does not shadow remote host rules")
if re.search(r"(?i)(passphrase\s*=\s*\S|p12\s*=\s*\S|https?://[^\s,]+(?:token|secret|password)=)", text):
    errors.append("possible credential or private certificate value found")

if errors:
    print("Configuration validation FAILED:")
    for error in errors:
        print(f"- {error}")
    sys.exit(1)
print("Configuration validation passed.")
print(f"Sections checked: {len(sections)}; first-party remote filter resources: {len(remote)}; remote rewrite resources: 0")
