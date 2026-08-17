#!/usr/bin/env python3
"""
Auto-Fix Script — automatically resolves common skill validation issues.

Fixes:
  1. Missing version in title → inserts from metadata
  2. Thai characters in English SKILL.md → translates common patterns
  3. Broken internal links → comments out and logs
  4. Missing LICENSE.txt → creates a default MIT license
  5. Unbalanced code blocks → counts and adds missing ```
  6. CLI flag mismatches → removes the missing flag from SKILL.md

Run automatically by CI/CD when validation fails.
"""

import os
import re
import sys
import yaml
from pathlib import Path
from typing import List

SKILLS_DIR = Path(__file__).parent.parent / "skills"
FIXES_APPLIED: List[str] = []


def fix_license(skill_dir: Path) -> None:
    """Create MISSING_LICENSE_LICENSE.txt if LICENSE.txt is missing."""
    license_path = skill_dir / "LICENSE.txt"
    if license_path.exists():
        # Check if it has MotorBoy_TH attribution
        content = license_path.read_text()
        if "MotorBoy_TH" not in content:
            FIXES_APPLIED.append(f"[{skill_dir.name}] LICENSE.txt exists but missing MotorBoy_TH — rewriting")
            license_path.write_text(MIT_LICENSE_TEMPLATE)
        return

    license_path.write_text(MIT_LICENSE_TEMPLATE)
    FIXES_APPLIED.append(f"[{skill_dir.name}] Created LICENSE.txt")


def fix_version_in_title(skill_dir: Path) -> None:
    """Ensure version in title/body matches metadata.version."""
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        return

    content = skill_md.read_text(encoding="utf-8")
    lines = content.split("\n")

    # Extract frontmatter
    if lines[0].strip() != "---":
        return

    fm_lines = []
    for i, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            break
        fm_lines.append(line)

    try:
        data = yaml.safe_load("\n".join(fm_lines))
    except yaml.YAMLError:
        return

    meta = data.get("metadata", {})
    ver = meta.get("version", "")
    if not ver:
        return

    # Check if version is already in the markdown body (not frontmatter)
    body = "\n".join(lines[i + 1:])  # skip frontmatter
    if f"v{ver}" in body:
        return  # Already present

    # Try to find the title line (# ...) and append version
    for idx, line in enumerate(lines):
        if re.match(r"^# \S", line):
            # Append version to title if missing
            if f"v{ver}" not in line:
                new_line = re.sub(
                    r"^(# \S.*?)( v\d+\.\d+(?:\.\d+)?)?\s*$",
                    rf"\1 v{ver}",
                    line
                )
                lines[idx] = new_line
                FIXES_APPLIED.append(f"[{skill_dir.name}] Added version v{ver} to title")
                break

    # Write back
    skill_md.write_text("\n".join(lines), encoding="utf-8")


def fix_thai_characters(skill_dir: Path) -> None:
    """Detect and flag Thai characters for manual review — auto-fix safe patterns."""
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        return

    content = skill_md.read_text(encoding="utf-8")
    thai_chars = sum(1 for c in content if "\u0e00" <= c <= "\u0e7f")

    if thai_chars > 0:
        # For known safe replacements
        replacements = [
            ("เงียบ", "quiet"),
            ("quiet mode", "quiet (silence mode)"),
        ]
        modified = False
        for old, new in replacements:
            if old in content:
                content = content.replace(old, new)
                FIXES_APPLIED.append(f"[{skill_dir.name}] Replaced Thai '{old}' → '{new}'")
                modified = True

        if modified:
            skill_md.write_text(content, encoding="utf-8")
        else:
            # Flag for manual review
            FIXES_APPLIED.append(f"[{skill_dir.name}] ⚠️ {thai_chars} Thai chars found — flagged for manual review")


def fix_unbalanced_code_blocks(skill_dir: Path) -> None:
    """Add missing ``` if code block count is odd."""
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        return

    content = skill_md.read_text(encoding="utf-8")
    fence_count = content.count("```")

    if fence_count % 2 != 0:
        # Add closing fence at end
        content += "\n```\n"
        skill_md.write_text(content, encoding="utf-8")
        FIXES_APPLIED.append(f"[{skill_dir.name}] Added missing ``` to balance code blocks ({fence_count} → {fence_count + 1})")


def fix_broken_links(skill_dir: Path) -> None:
    """Remove or comment out broken internal links."""
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        return

    content = skill_md.read_text(encoding="utf-8")
    lines = content.split("\n")

    modified = False
    for i, line in enumerate(lines):
        # Check markdown links that point to non-existent files
        match = re.search(r"\[([^\]]*)\]\(([^)]+)\)", line)
        if match and not match.group(2).startswith("http"):
            ref = match.group(2)
            # Skip email links
            if ref.startswith("mailto:"):
                continue
            resolved = skill_dir / ref
            if not resolved.exists():
                # Check if inside code block
                fence_count = "\n".join(lines[:i]).count("```")
                if fence_count % 2 == 0:
                    # Comment out with HTML
                    lines[i] = f"<!-- Removed broken link: {line} -->"
                    FIXES_APPLIED.append(f"[{skill_dir.name}] Commented out broken link '{ref}' (line {i+1})")
                    modified = True

    if modified:
        skill_md.write_text("\n".join(lines), encoding="utf-8")


def fix_cli_flag_mismatches(skill_dir: Path) -> None:
    """Remove CLI flags from SKILL.md that don't exist in scripts."""
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        return

    if skill_dir.name != "MotorBoy-ECU":
        return

    content = skill_md.read_text(encoding="utf-8")
    scripts_dir = skill_dir / "scripts"

    # Find flags mentioned as $SCRIPTS/xxx.py --flag
    pattern = re.compile(r"\$SCRIPTS/(\w+\.py)\s+(.*)")
    for match in pattern.finditer(content):
        script_name = match.group(1)
        args = match.group(2)
        script_path = scripts_dir / script_name

        if not script_path.exists():
            continue

        script_content = script_path.read_text()
        flags = re.findall(r"--[\w-]+", args)

        for flag in flags:
            flag_clean = flag.lstrip("-")
            if f"--{flag_clean}" not in script_content:
                # Remove the flag from the line
                new_line = content.replace(f" {flag}", "", 1)
                if new_line != content:
                    FIXES_APPLIED.append(f"[{skill_dir.name}] Removed undefined flag '{flag}' from {script_name} reference")
                    content = new_line

    skill_md.write_text(content, encoding="utf-8")


def auto_fix_all() -> int:
    """Run all auto-fix functions on every skill."""
    for skill_dir in sorted(SKILLS_DIR.iterdir()):
        if not skill_dir.is_dir():
            continue
        fix_license(skill_dir)
        fix_version_in_title(skill_dir)
        fix_thai_characters(skill_dir)
        fix_unbalanced_code_blocks(skill_dir)
        fix_broken_links(skill_dir)
        fix_cli_flag_mismatches(skill_dir)

    if FIXES_APPLIED:
        print("=" * 60)
        print("AUTO-FIX REPORT")
        print("=" * 60)
        for fix in FIXES_APPLIED:
            print(f"  ✓ {fix}")
        print(f"\nTotal fixes applied: {len(FIXES_APPLIED)}")
        print("=" * 60)
        return 0
    else:
        print("✅ No auto-fixes needed — all skills are clean")
        return 0


MIT_LICENSE_TEMPLATE = """MIT License

Copyright (c) 2026 MotorBoy_TH <sirisakkhacha@gmail.com>

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""


if __name__ == "__main__":
    sys.exit(auto_fix_all())
