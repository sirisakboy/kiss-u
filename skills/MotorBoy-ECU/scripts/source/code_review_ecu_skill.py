#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Code Review ECU Skill
ทักษะการตรวจสอบโค้ดสำหรับโปรเจค ECU
"""

import os
import re
from datetime import datetime


class CodeReviewECUSkill:
    """Skill: Code Review for ECU Projects"""
    
    def __init__(self):
        self.review_count = 0
        self.last_review = None
        self.review_protocol = self._load_review_protocol()
    
    def _load_review_protocol(self):
        """Load code review protocol"""
        return {
            "core_principle": "Verify before implementing. Technical correctness over social comfort.",
            "forbidden_responses": [
                "You're absolutely right!",
                "Great point!",
                "Thanks for catching that!"
            ],
            "response_pattern": [
                "READ: Complete feedback without reacting",
                "UNDERSTAND: Restate requirement",
                "VERIFY: Check against codebase",
                "EVALUATE: Technically sound?",
                "RESPOND: Technical acknowledgment or pushback",
                "IMPLEMENT: One item at a time"
            ],
            "yagni_check": "If unused feature suggested → Remove it (YAGNI)",
            "implementation_order": [
                "Blocking issues (breaks, security)",
                "Simple fixes (typos, imports)",
                "Complex fixes (refactoring, logic)"
            ]
        }
    
    def review_code(self, code, review_type="general"):
        """
        Review code
        
        Args:
            code: Code to review
            review_type: Type of review (general, security, performance, style)
        
        Returns:
            dict: Review results
        """
        print(f"🔍 Reviewing code ({review_type})...")
        
        review_types = {
            "general": self._general_review,
            "security": self._security_review,
            "performance": self._performance_review,
            "style": self._style_review
        }
        
        review_func = review_types.get(review_type, self._general_review)
        results = review_func(code)
        
        self.last_review = {
            "timestamp": datetime.now().isoformat(),
            "type": review_type,
            "code_length": len(code),
            "results": results
        }
        
        self.review_count += 1
        
        print(f"✓ Code reviewed")
        print(f"  Issues: {len(results.get('issues', []))}")
        print(f"  Recommendations: {len(results.get('recommendations', []))}")
        
        return results
    
    def _general_review(self, code):
        """General code review"""
        issues = []
        recommendations = []
        passed_checks = []
        
        # Check 1: Syntax errors (basic)
        if code.count('(') != code.count(')'):
            issues.append("Mismatched parentheses")
        else:
            passed_checks.append("Parentheses balanced")
        
        # Check 2: Import statements
        if 'import' in code:
            passed_checks.append("Import statements present")
        else:
            recommendations.append("Consider adding import statements for dependencies")
        
        # Check 3: Error handling
        if 'try:' in code or 'except' in code:
            passed_checks.append("Error handling present")
        else:
            recommendations.append("Add error handling (try/except)")
        
        # Check 4: Comments/Documentation
        if '"""' in code or '#' in code:
            passed_checks.append("Documentation present")
        else:
            recommendations.append("Add docstrings and comments")
        
        # Check 5: Function definitions
        if 'def ' in code:
            passed_checks.append("Functions defined")
        else:
            recommendations.append("Consider breaking code into functions")
        
        return {
            "issues": issues,
            "recommendations": recommendations,
            "passed_checks": passed_checks,
            "score": self._calculate_score(issues, recommendations, passed_checks)
        }
    
    def _security_review(self, code):
        """Security-focused review"""
        issues = []
        recommendations = []
        passed_checks = []
        
        # Check 1: Hardcoded credentials
        if re.search(r'password\s*=\s*["\']', code, re.IGNORECASE):
            issues.append("Hardcoded password detected")
        else:
            passed_checks.append("No hardcoded passwords")
        
        # Check 2: File operations
        if 'open(' in code:
            if 'with open(' in code:
                passed_checks.append("Safe file operations (with statement)")
            else:
                recommendations.append("Use 'with open()' for safe file operations")
        
        # Check 3: Input validation
        if 'if ' in code and 'input' in code:
            passed_checks.append("Input validation present")
        else:
            recommendations.append("Add input validation")
        
        # Check 4: Sensitive data logging
        if 'log(' in code or 'print(' in code:
            recommendations.append("Ensure no sensitive data in logs")
        
        return {
            "issues": issues,
            "recommendations": recommendations,
            "passed_checks": passed_checks,
            "score": self._calculate_score(issues, recommendations, passed_checks)
        }
    
    def _performance_review(self, code):
        """Performance-focused review"""
        issues = []
        recommendations = []
        passed_checks = []
        
        # Check 1: Loop optimization
        if 'for ' in code and 'range(' in code:
            recommendations.append("Consider list comprehensions for better performance")
        
        # Check 2: Database queries
        if 'SELECT' in code or 'INSERT' in code:
            recommendations.append("Ensure database queries are indexed")
        
        # Check 3: Caching
        if 'cache' not in code.lower():
            recommendations.append("Consider adding caching for repeated operations")
        
        # Check 4: Async operations
        if 'time.sleep' in code:
            recommendations.append("Consider async/await for I/O operations")
        else:
            passed_checks.append("No blocking sleep calls")
        
        return {
            "issues": issues,
            "recommendations": recommendations,
            "passed_checks": passed_checks,
            "score": self._calculate_score(issues, recommendations, passed_checks)
        }
    
    def _style_review(self, code):
        """Style-focused review (PEP 8)"""
        issues = []
        recommendations = []
        passed_checks = []
        
        # Check 1: Line length
        lines = code.split('\n')
        long_lines = [i for i, line in enumerate(lines) if len(line) > 100]
        if long_lines:
            issues.append(f"Lines exceed 100 characters (lines: {long_lines[:5]})")
        else:
            passed_checks.append("Line length within limits")
        
        # Check 2: Indentation
        if '    ' in code or '\t' not in code:
            passed_checks.append("Consistent indentation")
        else:
            issues.append("Inconsistent indentation (use 4 spaces)")
        
        # Check 3: Function naming
        if re.search(r'def [a-z_]+', code):
            passed_checks.append("Function naming follows convention")
        else:
            recommendations.append("Use snake_case for function names")
        
        # Check 4: Class naming
        if re.search(r'class [A-Z]', code):
            passed_checks.append("Class naming follows convention")
        
        # Check 5: Blank lines
        if code.count('\n\n') > 0:
            passed_checks.append("Proper spacing between sections")
        
        return {
            "issues": issues,
            "recommendations": recommendations,
            "passed_checks": passed_checks,
            "score": self._calculate_score(issues, recommendations, passed_checks)
        }
    
    def _calculate_score(self, issues, recommendations, passed_checks):
        """Calculate review score"""
        total = len(issues) + len(recommendations) + len(passed_checks)
        if total == 0:
            return 100
        
        passed = len(passed_checks)
        score = (passed / total) * 100
        return min(100, max(0, score))
    
    def review_feedback(self, feedback):
        """
        Review external feedback using protocol
        
        Args:
            feedback: Feedback to review
        
        Returns:
            dict: Response recommendation
        """
        print("📋 Reviewing feedback...")
        
        # Check for forbidden responses
        forbidden_found = []
        for forbidden in self.review_protocol["forbidden_responses"]:
            if forbidden.lower() in feedback.lower():
                forbidden_found.append(forbidden)
        
        # Generate response
        response = {
            "timestamp": datetime.now().isoformat(),
            "feedback_received": feedback[:100] + "..." if len(feedback) > 100 else feedback,
            "forbidden_responses_found": forbidden_found,
            "recommended_action": "none",
            "next_steps": []
        }
        
        # Determine action
        if "fix" in feedback.lower() or "change" in feedback.lower():
            response["recommended_action"] = "implement"
            response["next_steps"] = [
                "1. Clarify anything unclear FIRST",
                "2. Verify against codebase",
                "3. Implement one item at a time",
                "4. Test each fix individually"
            ]
        elif "remove" in feedback.lower() or "delete" in feedback.lower():
            response["recommended_action"] = "yagni_check"
            response["next_steps"] = [
                "1. Grep codebase for actual usage",
                "2. IF unused: Remove it (YAGNI)",
                "3. IF used: Implement properly"
            ]
        elif "bug" in feedback.lower() or "error" in feedback.lower():
            response["recommended_action"] = "fix_blocking"
            response["next_steps"] = [
                "1. Reproduce the bug",
                "2. Identify root cause",
                "3. Fix with tests",
                "4. Verify no regressions"
            ]
        
        print(f"✓ Feedback reviewed")
        print(f"  Recommended action: {response['recommended_action']}")
        
        return response
    
    def review_pull_request(self, pr_description, changed_files):
        """
        Review pull request
        
        Args:
            pr_description: PR description
            changed_files: List of changed files
        
        Returns:
            dict: PR review results
        """
        print(f"🔍 Reviewing PR...")
        print(f"  Description: {pr_description[:50]}...")
        print(f"  Changed files: {len(changed_files)}")
        
        review = {
            "timestamp": datetime.now().isoformat(),
            "pr_description": pr_description,
            "changed_files": changed_files,
            "checks": [],
            "approval": "pending"
        }
        
        # Check 1: PR description
        if len(pr_description) < 20:
            review["checks"].append({
                "name": "PR Description",
                "status": "FAIL",
                "message": "Description too short"
            })
        else:
            review["checks"].append({
                "name": "PR Description",
                "status": "PASS",
                "message": "Adequate description"
            })
        
        # Check 2: Changed files
        for file in changed_files:
            if file.endswith('.py'):
                review["checks"].append({
                    "name": f"Python File: {file}",
                    "status": "REVIEW_NEEDED",
                    "message": "Requires code review"
                })
            elif file.endswith('.md'):
                review["checks"].append({
                    "name": f"Documentation: {file}",
                    "status": "PASS",
                    "message": "Documentation update"
                })
        
        # Check 3: Breaking changes
        if "breaking" in pr_description.lower() or "break" in pr_description.lower():
            review["checks"].append({
                "name": "Breaking Changes",
                "status": "WARNING",
                "message": "Breaking changes detected - verify migration path"
            })
        
        # Determine approval
        failed = sum(1 for c in review["checks"] if c["status"] == "FAIL")
        if failed > 0:
            review["approval"] = "rejected"
        else:
            review["approval"] = "approved"
        
        self.last_review = review
        self.review_count += 1
        
        print(f"✓ PR reviewed")
        print(f"  Approval: {review['approval']}")
        
        return review
    
    def get_statistics(self):
        """Get review statistics"""
        return {
            "review_count": self.review_count,
            "last_review": self.last_review["timestamp"] if self.last_review else None,
            "last_type": self.last_review.get("type", "N/A") if self.last_review else None,
            "protocol_loaded": len(self.review_protocol) > 0
        }
