#!/usr/bin/env python3
"""
Project Cleanup Script

This script removes test files, temporary documentation, and other non-essential
files from the Autograph.ai project to maintain a clean, production-ready codebase.

Requirements: 1.1, 2.1, 3.1, 4.1, 5.1
"""

import os
import glob
import re
from pathlib import Path
from typing import List, Set, Dict, Tuple
from dataclasses import dataclass
from datetime import datetime


@dataclass
class FileRecord:
    """Record of a file to be removed"""
    path: str
    category: str
    reason: str
    size: int
    removed: bool = False


class CleanupConfig:
    """Configuration for cleanup patterns and protected files"""
    
    # File patterns to remove
    BACKEND_TEST_PATTERN = "backend/test_*.py"
    FRONTEND_TEST_PATTERN = "frontend/test-*.html"
    
    # Temporary document patterns
    TEMP_DOC_PATTERNS = [
        "*COMPLETION*.md",
        "*SUMMARY*.md",
        "*REPORT*.md",
        "*FIX*.md",
        "*PROGRESS*.md",
        "*CHECKPOINT*.md",
        "*-implementation-*.md",
        "*-debug-*.md",
        "*-verification*.md",
        "*-cleanup-*.md",
        "*-test-*.md"
    ]
    
    # Protected files that must never be removed
    PROTECTED_FILES = {
        "requirements.md",
        "design.md",
        "tasks.md",
        "README.md",
        "research-findings.md",
        "feasibility-report.md",
        "compliance-checklist.md"
    }
    
    # Protected directories (test files in these should be preserved)
    PROTECTED_DIRS = {
        "frontend/tests",
        "backend/tests",
        "tests"
    }
    
    # Directories to scan for temporary docs
    SPEC_DIR = ".kiro/specs"
    DOCS_DIR = "docs"
    
    @classmethod
    def is_protected_file(cls, filepath: str) -> bool:
        """
        Check if a file is protected and should not be removed.
        
        Args:
            filepath: Path to the file to check
            
        Returns:
            True if the file is protected, False otherwise
        """
        filename = os.path.basename(filepath)
        
        # Check if filename is in protected list
        if filename in cls.PROTECTED_FILES:
            return True
        
        # Check if file is in a protected directory
        for protected_dir in cls.PROTECTED_DIRS:
            if filepath.startswith(protected_dir):
                return True
        
        return False
    
    @classmethod
    def matches_temp_pattern(cls, filename: str) -> bool:
        """
        Check if a filename matches any temporary document pattern.
        
        Args:
            filename: Name of the file to check
            
        Returns:
            True if the filename matches a temporary pattern, False otherwise
        """
        for pattern in cls.TEMP_DOC_PATTERNS:
            # Convert glob pattern to regex
            regex_pattern = pattern.replace("*", ".*")
            if re.match(regex_pattern, filename, re.IGNORECASE):
                return True
        return False


class FilePatternMatcher:
    """Utility for matching files against patterns"""
    
    @staticmethod
    def find_files_by_pattern(pattern: str, root_dir: str = ".") -> List[str]:
        """
        Find all files matching a glob pattern.
        
        Args:
            pattern: Glob pattern to match
            root_dir: Root directory to search from
            
        Returns:
            List of file paths matching the pattern
        """
        original_dir = os.getcwd()
        try:
            os.chdir(root_dir)
            matches = glob.glob(pattern, recursive=False)
            return [os.path.normpath(os.path.join(root_dir, m)) for m in matches]
        finally:
            os.chdir(original_dir)
    
    @staticmethod
    def find_files_recursive(directory: str, pattern_func) -> List[str]:
        """
        Recursively find files in a directory matching a pattern function.
        
        Args:
            directory: Directory to search
            pattern_func: Function that takes a filename and returns True if it matches
            
        Returns:
            List of file paths matching the pattern
        """
        matches = []
        if not os.path.exists(directory):
            return matches
        
        for root, dirs, files in os.walk(directory):
            for filename in files:
                if pattern_func(filename):
                    filepath = os.path.join(root, filename)
                    matches.append(os.path.normpath(filepath))
        
        return matches


class ProtectedFileValidator:
    """Validator for ensuring protected files are not removed"""
    
    def __init__(self, config: CleanupConfig):
        self.config = config
        self.validation_log: List[Tuple[str, bool, str]] = []
    
    def validate_file(self, filepath: str) -> Tuple[bool, str]:
        """
        Validate if a file can be safely removed.
        
        Args:
            filepath: Path to the file to validate
            
        Returns:
            Tuple of (can_remove, reason)
        """
        # Check if file is protected
        if self.config.is_protected_file(filepath):
            reason = f"Protected file: {os.path.basename(filepath)}"
            self.validation_log.append((filepath, False, reason))
            return False, reason
        
        # Check if file exists
        if not os.path.exists(filepath):
            reason = "File does not exist"
            self.validation_log.append((filepath, False, reason))
            return False, reason
        
        # File can be removed
        reason = "Safe to remove"
        self.validation_log.append((filepath, True, reason))
        return True, reason
    
    def get_validation_summary(self) -> Dict[str, int]:
        """
        Get summary of validation results.
        
        Returns:
            Dictionary with counts of validated and protected files
        """
        safe_count = sum(1 for _, safe, _ in self.validation_log if safe)
        protected_count = len(self.validation_log) - safe_count
        
        return {
            "total_validated": len(self.validation_log),
            "safe_to_remove": safe_count,
            "protected": protected_count
        }


class ProjectCleanup:
    """Main cleanup orchestrator"""
    
    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run
        self.config = CleanupConfig()
        self.matcher = FilePatternMatcher()
        self.validator = ProtectedFileValidator(self.config)
        self.file_records: List[FileRecord] = []
    
    def scan_backend_tests(self) -> List[str]:
        """Scan for backend test files"""
        return self.matcher.find_files_by_pattern(self.config.BACKEND_TEST_PATTERN)
    
    def scan_frontend_tests(self) -> List[str]:
        """Scan for frontend test files"""
        return self.matcher.find_files_by_pattern(self.config.FRONTEND_TEST_PATTERN)
    
    def scan_root_temp_docs(self) -> List[str]:
        """Scan for temporary documents in project root"""
        matches = []
        for pattern in self.config.TEMP_DOC_PATTERNS:
            files = self.matcher.find_files_by_pattern(pattern)
            matches.extend(files)
        return matches
    
    def scan_spec_temp_docs(self) -> List[str]:
        """Scan for temporary documents in spec directories"""
        return self.matcher.find_files_recursive(
            self.config.SPEC_DIR,
            self.config.matches_temp_pattern
        )
    
    def scan_docs_temp_docs(self) -> List[str]:
        """Scan for temporary documents in docs directory"""
        return self.matcher.find_files_recursive(
            self.config.DOCS_DIR,
            self.config.matches_temp_pattern
        )
    
    def add_file_record(self, filepath: str, category: str, reason: str):
        """Add a file to the removal list"""
        can_remove, validation_reason = self.validator.validate_file(filepath)
        
        if not can_remove:
            print(f"  [SKIP] {filepath}: {validation_reason}")
            return
        
        try:
            size = os.path.getsize(filepath) if os.path.exists(filepath) else 0
        except OSError:
            size = 0
        
        record = FileRecord(
            path=filepath,
            category=category,
            reason=reason,
            size=size
        )
        self.file_records.append(record)
        print(f"  [FOUND] {filepath}")
    
    def remove_files(self):
        """Remove all identified files"""
        for record in self.file_records:
            try:
                if self.dry_run:
                    print(f"  [DRY RUN] Would remove: {record.path}")
                    record.removed = True
                else:
                    os.remove(record.path)
                    record.removed = True
                    print(f"  [REMOVED] {record.path}")
            except OSError as e:
                print(f"  [ERROR] Failed to remove {record.path}: {e}")
                record.removed = False
    
    def generate_report(self) -> str:
        """Generate cleanup report"""
        report_lines = []
        report_lines.append("# Project Cleanup Report")
        report_lines.append("")
        report_lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append(f"Mode: {'DRY RUN' if self.dry_run else 'ACTUAL CLEANUP'}")
        report_lines.append("")
        
        # Summary
        total_files = len(self.file_records)
        removed_files = sum(1 for r in self.file_records if r.removed)
        total_size = sum(r.size for r in self.file_records if r.removed)
        
        report_lines.append("## Summary")
        report_lines.append(f"- Total files identified: {total_files}")
        report_lines.append(f"- Files removed: {removed_files}")
        report_lines.append(f"- Total space freed: {total_size / 1024:.2f} KB")
        report_lines.append("")
        
        # Validation summary
        validation_summary = self.validator.get_validation_summary()
        report_lines.append("## Validation Summary")
        report_lines.append(f"- Total files validated: {validation_summary['total_validated']}")
        report_lines.append(f"- Safe to remove: {validation_summary['safe_to_remove']}")
        report_lines.append(f"- Protected files: {validation_summary['protected']}")
        report_lines.append("")
        
        # Files by category
        categories = {}
        for record in self.file_records:
            if record.category not in categories:
                categories[record.category] = []
            categories[record.category].append(record)
        
        report_lines.append("## Files Removed by Category")
        report_lines.append("")
        
        for category, records in sorted(categories.items()):
            removed_in_category = [r for r in records if r.removed]
            report_lines.append(f"### {category} ({len(removed_in_category)} files)")
            report_lines.append("")
            for record in removed_in_category:
                report_lines.append(f"- {record.path}")
            report_lines.append("")
        
        return "\n".join(report_lines)
    
    def run(self):
        """Execute the cleanup process"""
        print("=" * 70)
        print("PROJECT CLEANUP")
        print("=" * 70)
        print()
        
        if self.dry_run:
            print("Running in DRY RUN mode - no files will be deleted")
            print()
        
        # Scan and identify files
        print("Scanning for files to remove...")
        print()
        
        print("Backend test files:")
        for filepath in self.scan_backend_tests():
            self.add_file_record(filepath, "Backend Test Files", "Test file in backend root")
        
        print("\nFrontend test files:")
        for filepath in self.scan_frontend_tests():
            self.add_file_record(filepath, "Frontend Test Files", "Test HTML file in frontend root")
        
        print("\nRoot temporary documents:")
        for filepath in self.scan_root_temp_docs():
            self.add_file_record(filepath, "Root Temporary Documents", "Temporary documentation in project root")
        
        print("\nSpec temporary documents:")
        for filepath in self.scan_spec_temp_docs():
            self.add_file_record(filepath, "Spec Temporary Documents", "Temporary documentation in spec directory")
        
        print("\nDocs temporary documents:")
        for filepath in self.scan_docs_temp_docs():
            self.add_file_record(filepath, "Docs Temporary Documents", "Temporary documentation in docs directory")
        
        print()
        print(f"Total files identified: {len(self.file_records)}")
        print()
        
        # Remove files
        if self.file_records:
            print("Removing files...")
            self.remove_files()
            print()
        
        # Generate report
        print("Generating report...")
        report = self.generate_report()
        
        report_filename = "PROJECT_CLEANUP_REPORT.md"
        with open(report_filename, "w", encoding="utf-8") as f:
            f.write(report)
        
        print(f"Report saved to: {report_filename}")
        print()
        print("Cleanup complete!")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Clean up Autograph.ai project files")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run in dry-run mode (no files will be deleted)"
    )
    
    args = parser.parse_args()
    
    cleanup = ProjectCleanup(dry_run=args.dry_run)
    cleanup.run()


if __name__ == "__main__":
    main()
