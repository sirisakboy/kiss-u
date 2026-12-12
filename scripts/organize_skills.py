import os
import shutil

skills_dir = 'Anthropic-Cybersecurity-Skills/skills'

CATEGORIES = {
    'linux': ['linux', 'ubuntu', 'debian', 'kernel', 'elf', 'audit-logs-for-intrusion', 'shell'],
    'pc': ['windows', 'active-directory', 'dpapi', 'shadow-credentials', 'prefetch', 'registry', 'shellbag', 'amcache', 'lnk', 'gpo', 'powershell', 'sysinternals', 'autoruns', 'bitlocker'],
    'web': ['web', 'xss', 'sqli', 'api', 'browser', 'urlscan', 'http', 'graphql', 'oauth', 'restful', 'cors', 'csrf', 'ssrf', 'jwt', 'html', 'dom'],
    'android': ['android', 'apktool'],
    'ios': ['ios', 'objection', 'ipados', 'apple'],
    'cloud': ['cloud', 'aws', 'azure', 'gcp', 'kubernetes', 's3', 'terraform', 'docker', 'container', 'k8s', 'lambda', 'iam', 'eks', 'aks', 'ecs'],
    'network': ['network', 'dns', 'packet', 'wireshark', 'scapy', 'c2', 'traffic', 'firewall', 'nmap', 'vpn', 'netflow', 'tls', 'ssl', 'snmp', 'routing'],
    'forensics': ['forensics', 'memory', 'disk', 'autopsy', 'volatility', 'dump', 'mft', 'timeline', 'plaso', 'hindsight', 'usb', 'pst', 'slack-space'],
    'malware': ['malware', 'ransomware', 'cobalt-strike', 'ghidra', 'upx', 'packer', 'rootkit', 'botnet', 'trojan', 'payload', 'beacon', 'malleable', 'unpack'],
    'pentest': ['penetration', 'red-team', 'exploit', 'vulnerability', 'fuzzing', 'pentest', 'attack', 'privesc', 'bypass', 'injection', 'brute-force', 'cracking', 'hashcat'],
    'soc-ir': ['soc', 'incident', 'siem', 'splunk', 'misp', 'threat-intel', 'sigma', 'log', 'detection', 'playbook', 'alert', 'triage', 'artifact', 'ioc', 'enrichment']
}

def classify_skill(name):
    name_lower = name.lower()
    for cat, keywords in CATEGORIES.items():
        for kw in keywords:
            if kw in name_lower:
                return cat
    return 'general'

if __name__ == '__main__':
    all_entries = os.listdir(skills_dir)
    skill_folders = []
    for entry in all_entries:
        full_path = os.path.join(skills_dir, entry)
        if os.path.isdir(full_path):
            if entry in CATEGORIES or entry == 'general':
                continue
            skill_md = os.path.join(full_path, 'SKILL.md')
            if os.path.exists(skill_md):
                skill_folders.append(entry)

    print(f"Found {len(skill_folders)} individual skill folders to organize.")

    for sf in skill_folders:
        cat = classify_skill(sf)
        cat_dir = os.path.join(skills_dir, cat)
        os.makedirs(cat_dir, exist_ok=True)
        
        src = os.path.join(skills_dir, sf)
        dst = os.path.join(cat_dir, sf)
        if not os.path.exists(dst):
            shutil.move(src, dst)

    print("Organization complete. All individual skill folders are preserved in their category directories.")
