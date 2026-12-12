import os
import yaml

skills_root = 'Anthropic-Cybersecurity-Skills/skills'

CATEGORY_META = {
    'pc': {
        'name': 'cybersecurity-pc-bundle',
        'subdomain': 'endpoint-security',
        'title': 'PC & Windows Endpoint Security Skill Package',
        'description': 'Comprehensive Windows endpoint security, Active Directory analysis, DPAPI decryption, registry forensics, PowerShell auditing, and system hardening.'
    },
    'linux': {
        'name': 'cybersecurity-linux-bundle',
        'subdomain': 'endpoint-security',
        'title': 'Linux System & Kernel Security Skill Package',
        'description': 'Comprehensive Linux system artifacts, audit logs, kernel rootkits, ELF malware analysis, and persistence detection.'
    },
    'web': {
        'name': 'cybersecurity-web-bundle',
        'subdomain': 'web-application-security',
        'title': 'Web Application & API Security Skill Package',
        'description': 'Comprehensive web application and API security skill package covering XSS, SQLi, CSRF, SSRF, JWT, OAuth, WebSocket vulnerabilities, and browser forensics.'
    },
    'android': {
        'name': 'cybersecurity-android-bundle',
        'subdomain': 'mobile-security',
        'title': 'Android Mobile Security Skill Package',
        'description': 'Comprehensive Android malware analysis, APK decompilation, intent testing, and mobile API security.'
    },
    'ios': {
        'name': 'cybersecurity-ios-bundle',
        'subdomain': 'mobile-security',
        'title': 'iOS Mobile Security Skill Package',
        'description': 'Comprehensive iOS app security assessment with objection, runtime analysis, and Apple platform threat assessment.'
    },
    'cloud': {
        'name': 'cybersecurity-cloud-bundle',
        'subdomain': 'cloud-security',
        'title': 'Cloud & Infrastructure Security Skill Package',
        'description': 'Comprehensive AWS, Azure, GCP auditing, Kubernetes RBAC & cluster security, container security, and Terraform infrastructure analysis.'
    },
    'network': {
        'name': 'cybersecurity-network-bundle',
        'subdomain': 'network-security',
        'title': 'Network & C2 Communication Security Skill Package',
        'description': 'Comprehensive network packet analysis, C2 traffic detection, DNS exfiltration, and firewall/VPN assessment.'
    },
    'forensics': {
        'name': 'cybersecurity-forensics-bundle',
        'subdomain': 'digital-forensics',
        'title': 'Digital Forensics & Incident Timeline Skill Package',
        'description': 'Comprehensive memory forensics, disk imaging, MFT parsing, timeline generation, and artifact analysis.'
    },
    'malware': {
        'name': 'cybersecurity-malware-bundle',
        'subdomain': 'malware-analysis',
        'title': 'Malware Analysis & Reverse Engineering Skill Package',
        'description': 'Comprehensive ransomware analysis, Cobalt Strike beacon parsing, Ghidra reverse engineering, unpackers, and rootkits.'
    },
    'pentest': {
        'name': 'cybersecurity-pentest-bundle',
        'subdomain': 'penetration-testing',
        'title': 'Penetration Testing & Red Teaming Skill Package',
        'description': 'Comprehensive full-scope red teaming, exploit development, fuzzing, privilege escalation, hash cracking, and vulnerability assessment.'
    },
    'soc-ir': {
        'name': 'cybersecurity-soc-ir-bundle',
        'subdomain': 'incident-response',
        'title': 'SOC Operations & Incident Response Skill Package',
        'description': 'Comprehensive SIEM log analysis, Sigma rule detection, threat intelligence, incident triage, and playbooks.'
    },
    'general': {
        'name': 'cybersecurity-general-bundle',
        'subdomain': 'threat-intelligence',
        'title': 'General Cybersecurity & Governance Skill Package',
        'description': 'Comprehensive threat actor profiling, GRC compliance, risk assessment, and security automation.'
    }
}

if __name__ == '__main__':
    for cat, meta in CATEGORY_META.items():
        cat_dir = os.path.join(skills_root, cat)
        if not os.path.exists(cat_dir):
            continue

        # Find all subskill directories inside cat_dir
        subskills = sorted([d for d in os.listdir(cat_dir) if os.path.isdir(os.path.join(cat_dir, d))])

        content = f"""---
name: {meta['name']}
description: >-
  {meta['description']}
domain: cybersecurity
subdomain: {meta['subdomain']}
tags:
  - cybersecurity
  - {cat}
  - bundle
version: "1.1.0"
author: security-team
license: Apache-2.0
---

# {meta['title']}

This skill package provides comprehensive procedures and workflows for {cat} security operations.

---

## Included Skills ({len(subskills)} total)

"""
        for sd in subskills:
            content += f"- `{sd}`\n"

        content += """
---

## Execution Guidelines
1. Select the specific skill from the list above.
2. Follow tactical procedures and validate against security standards.
"""

        skill_md_path = os.path.join(cat_dir, 'SKILL.md')
        with open(skill_md_path, 'w', encoding='utf-8') as f:
            f.write(content)

        print(f"Created top-level SKILL.md for {cat} at {skill_md_path} with {len(subskills)} listed skills (sub-folders untouched).")
