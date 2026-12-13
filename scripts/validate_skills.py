#!/usr/bin/env python3
"""
Skill Validation Suite — runs in CI to detect bugs in all skill SKILL.md files.

Checks:
  1. YAML frontmatter is valid and contains required keys
  2. All internal file references (references/, scripts/, assets/) exist
  3. Code blocks are balanced (even number of ``` markers)
  4. Version in title matches metadata.version
  5. LICENSE.txt present in every skill
  6. No stray Thai characters in English skills
  7. Markdown table syntax is valid (consistent pipe counts)

Exit code: 0 = all pass, 1 = issues found
"""

import os
import re
import sys
import yaml
from pathlib import Path
from typing import List, Tuple

SKILLS_DIR = Path(__file__).parent.parent / "skills"
ERRORS: List[str] = []
WARNINGS: List[str] = []


def check_skill(skill_dir: Path) -> None:
    """Run all validation checks on a single skill directory."""
    skill_name = skill_dir.name
    skill_md = skill_dir / "SKILL.md"
    license_file = skill_dir / "LICENSE.txt"

    # --- 1. YAML frontmatter validation ---
    if not skill_md.exists():
        ERRORS.append(f"[{skill_name}] SKILL.md not found")
        return

    content = skill_md.read_text(encoding="utf-8")
    lines = content.split("\n")

    # Extract frontmatter
    if lines[0].strip() != "---":
        ERRORS.append(f"[{skill_name}] Missing YAML frontmatter (must start with ---)")
        return

    fm_lines = []
    for i, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            break
        fm_lines.append(line)

    try:
        data = yaml.safe_load("\n".join(fm_lines))
    except yaml.YAMLError as e:
        ERRORS.append(f"[{skill_name}] Invalid YAML frontmatter: {e}")
        return

    if not isinstance(data, dict):
        ERRORS.append(f"[{skill_name}] Frontmatter is not a dict")
        return

    # Check required keys
    for key in ("name", "description"):
        if key not in data:
            ERRORS.append(f"[{skill_name}] Missing required frontmatter key: '{key}'")

    # Check metadata exists
    if "metadata" not in data:
        ERRORS.append(f"[{skill_name}] Missing 'metadata' block in frontmatter")
    else:
        meta = data.get("metadata", {})
        if not isinstance(meta, dict):
            ERRORS.append(f"[{skill_name}] 'metadata' is not a dict")
        elif "version" not in meta:
            ERRORS.append(f"[{skill_name}] Missing 'version' in metadata")

    # --- 2. Internal file references ---
    # Find all relative markdown links
    link_pattern = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
    for match in link_pattern.finditer(content):
        link_text, link_path = match.groups()
        # Skip external URLs
        if link_path.startswith("http"):
            continue
        # Skip email links
        if link_path.startswith("mailto:"):
            continue
        # Skip angle bracket links
        if link_path.startswith("<"):
            continue
        # Check if it's a file path
        if "/" in link_path:
            # Check references/, scripts/, assets/
            resolved = skill_dir / link_path
            if not resolved.exists():
                # Check if it's inside a code block (illustrative example) — skip
                # Find which line this is on
                line_num = content[:match.start()].count("\n") + 1
                # Check if we're inside a code block
                fence_count = content[:match.start()].count("```")
                if fence_count % 2 == 0:
                    ERRORS.append(f"[{skill_name}] Broken link: '{link_path}' (line {line_num}) → {resolved}")

    # Check plain-text references (references/*.md, scripts/*.py, assets/*.md)
    # Skip matches inside markdown link text or inline code (backtick-wrapped)
    ref_pattern = re.compile(r"(?:references|scripts|assets)/[\w._-]+(?:/(?:[\w._-]+))*\.\w+")
    for match in ref_pattern.finditer(content):
        ref = match.group()
        # Check if this match is inside inline code (backtick-wrapped)
        before = content[:match.start()]
        backtick_count = before.count("`")
        if backtick_count % 2 == 1:
            continue  # Inside inline code — it's an illustrative example, skip
        if ref.startswith("scripts/source/"):
            resolved = skill_dir / ref
        else:
            resolved = skill_dir / ref
        if not resolved.exists():
            # Check if inside a code block (triple backticks)
            fence_count = before.count("```")
            if fence_count % 2 == 1:
                continue  # Inside code block — illustrative, skip
            line_num = content[:match.start()].count("\n") + 1
            ERRORS.append(f"[{skill_name}] Missing file: '{ref}' (line {line_num}) → {resolved}")

    # --- 3. Code block balance ---
    fence_count = content.count("```")
    if fence_count % 2 != 0:
        ERRORS.append(f"[{skill_name}] Unbalanced code blocks: {fence_count} backtick markers (odd)")

    # --- 4. Version in title matches metadata ---
    if isinstance(data, dict) and "metadata" in data:
        meta = data.get("metadata", {})
        ver = meta.get("version", "")
        if ver:
            title_ver = re.search(r"v" + re.escape(ver), content)
            if not title_ver:
                WARNINGS.append(f"[{skill_name}] Version '{ver}' in metadata not found in title/body")

    # --- 5. LICENSE.txt present ---
    if not license_file.exists():
        ERRORS.append(f"[{skill_name}] LICENSE.txt not found")

    # --- 6. Thai characters in English skills ---
    # Skills declaring language: th are Thai by design; Thai text is expected.
    meta_block = data.get("metadata", {}) if isinstance(data, dict) else {}
    skill_lang = str(meta_block.get("language", "en")) if isinstance(meta_block, dict) else "en"
    if skill_lang != "th":
        try:
            with open(skill_md, "r", encoding="utf-8") as f:
                raw = f.read()
            thai_chars = sum(1 for c in raw if "\u0e00" <= c <= "\u0e7f")
            if thai_chars > 0:
                WARNINGS.append(f"[{skill_name}] {thai_chars} Thai characters found in SKILL.md")
        except Exception as e:
            WARNINGS.append(f"[{skill_name}] Could not read SKILL.md: {e}")

    # --- 7. Markdown table consistency ---
    # Only check table rows outside of code blocks
    in_codeblock = False
    table_lines = []
    for line in lines:
        if "```" in line:
            in_codeblock = not in_codeblock
            continue
        if in_codeblock:
            continue
        table_lines.append(line)

    for i, line in enumerate(table_lines):
        pipes = line.count("|")
        if pipes < 2:
            continue  # not a table row
        # Check if adjacent lines also have pipes (table context)
        if i + 1 < len(table_lines) and "|" in table_lines[i + 1]:
            next_pipes = table_lines[i + 1].count("|")
            if pipes != next_pipes:
                WARNINGS.append(f"[{skill_name}] Inconsistent table pipe count: line has {pipes}, next has {next_pipes}")

    # --- 8. CLI flag validation (check against scripts) ---
    if skill_name == "MotorBoy-ECU":
        validate_ecu_cli_flags(skill_dir, content)


def validate_ecu_cli_flags(skill_dir: Path, content: str) -> None:
    """Validate that CLI flags mentioned in SKILL.md exist in the actual scripts."""
    # Extract script mentions like $SCRIPTS/ecu_analyzer.py --flag
    script_mentions = re.findall(r"\$SCRIPTS/(\w+\.py)\s+(.*)", content)
    script_name_to_flags = {}
    for script_name, args in script_mentions:
        flags = re.findall(r"--[\w-]+", args)
        for flag in flags:
            if flag not in script_name_to_flags:
                script_name_to_flags[flag] = []
            script_name_to_flags[flag].append(script_name)

    # Check each flag against the actual script
    scripts_dir = skill_dir / "scripts"
    for flag, scripts in script_name_to_flags.items():
        for script_name in scripts:
            script_path = scripts_dir / script_name
            if script_path.exists():
                script_content = script_path.read_text()
                flag_clean = flag.lstrip("-")
                if f"--{flag_clean}" not in script_content:
                    ERRORS.append(f"[MotorBoy-ECU] Flag '{flag}' mentioned in SKILL.md for {script_name} but not defined in script")


def main() -> int:
    if not SKILLS_DIR.exists():
        ERRORS.append(f"Skills directory not found: {SKILLS_DIR}")

    skills = sorted([d for d in SKILLS_DIR.iterdir() if d.is_dir()])
    if not skills:
        ERRORS.append("No skill directories found")

    for skill_dir in skills:
        check_skill(skill_dir)

    print("=" * 60)
    print("SKILL VALIDATION REPORT")
    print("=" * 60)

    if ERRORS:
        print(f"\n❌ ERRORS ({len(ERRORS)}):")
        for e in ERRORS:
            print(f"  ✗ {e}")

    if WARNINGS:
        print(f"\n⚠️  WARNINGS ({len(WARNINGS)}):")
        for w in WARNINGS:
            print(f"  ⚠ {w}")

    if not ERRORS and not WARNINGS:
        print("\n✅ All skills passed validation — 0 errors, 0 warnings")

    print(f"\nTotal: {len(ERRORS)} errors, {len(WARNINGS)} warnings")
    print("=" * 60)

    return 1 if ERRORS else 0


if __name__ == "__main__":
    sys.exit(main())
