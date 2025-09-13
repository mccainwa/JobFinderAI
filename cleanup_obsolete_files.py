#!/usr/bin/env python3
"""
Cleanup script to remove obsolete files from the personal-ats project.
This script identifies and removes files that are no longer needed.
"""

import os
import shutil
from pathlib import Path

# Files to keep (production-ready)
KEEP_FILES = {
    # Core application files (now in core/)
    'main.py',
    'requirements.txt',
    'config.yaml',
    'README.md',
    
    # Core modules (moved to core/)
    'core/application_engine.py',
    'core/click_handler.py', 
    'core/database.py',
    'core/models.py',
    'core/utils.py',
    'core/__init__.py',
    
    # Test modules (moved to tests/)
    'tests/test_application.py',
    'tests/test_bulletproof_engine.py',
    'tests/__init__.py',
    
    # Documentation (moved to docs/)
    'docs/USER_GUIDE.md',
    'docs/CRITICAL_FIX_SUMMARY.md',
    
    # Configuration (moved to config/)
    'config/default_config.yaml',
    
    # Essential directories and their contents
    'scrape/',
    'generate/',
    'match/',
    'integrations/',
    'apply/',
    'data/',
    
    # Cleanup files
    'CLEANUP_PLAN.md',
    'cleanup_obsolete_files.py'
}

# Files to remove (obsolete/duplicate)
REMOVE_FILES = [
    # Duplicate application engines
    'autonomous_application_engine.py',
    'bulletproof_application_engine.py',  # Moved to core/
    'bulletproof_engine.py',
    'complete_application_engine.py',
    'enhanced_automation_engine.py',
    'final_production_solution.py',
    'final_solution.py',
    'final_working_engine.py',
    'greenhouse_flow_solution.py',
    'iframe_form_solution.py',
    'lightning_fast_engine.py',
    'robust_click_handler.py',  # Moved to core/
    'speed_optimizer.py',
    'targeted_field_solution.py',
    'ultra_efficient_engine.py',
    'universal_application_engine.py',
    
    # Old test files
    'apply_with_fix.py',  # Renamed to main.py
    'quick_fix_test.py',  # Moved to tests/
    'test_bulletproof_engine.py',  # Moved to tests/
    'comprehensive_job_board_test.py',
    'comprehensive_test_framework.py',
    'comprehensive_test_suite.py',
    'demo_bulletproof_fix.py',
    'demo_comprehensive_tests.py',
    'demo_lever_fix.py',
    'final_speed_demo.py',
    'performance_test.py',
    'production_ready_test.py',
    'production_test_suite.py',
    'real_application_test.py',
    'test_enhanced_system.py',
    'test_final_submission.py',
    'test_lever_fix.py',
    'test_quick_validation.py',
    'test_real_submission.py',
    'test_single_enhanced_application.py',
    'test_speed_optimization.py',
    'test_walter_real_application.py',
    'ultra_fast_test.py',
    
    # Debug and experimental files
    'debug_analysis.py',
    'debug_job_pages.py',
    'debug_screenshot_Anthropic_-_AI_Infrastructure_Accounting_Lead.png',
    'error_diagnostics.py',
    'form_inspector.py',
    'advanced_field_detector.py',
    'greenhouse_specialist.py',
    'lever_field_detection_fix.py',
    
    # Performance and monitoring (keep only essential)
    'performance_benchmark.py',
    'performance_dashboard.py',
    'performance_metrics.db',
    'performance_monitor.py',
    'performance_optimizer.py',
    'platform_optimizations.py',
    'robustness_testing.py',
    
    # Multiple status reports (keep only critical fix summary)
    'ALL_ERRORS_FIXED_TESTED.md',
    'AUTONOMOUS_SYSTEM_READY.md',
    'BUG_FIXED_SUMMARY.md',
    'CONSOLIDATED_FIXES_COMPLETE.md',
    'ENHANCED_APPLICATION_SYSTEM.md',
    'FINAL_COMPREHENSIVE_STATUS_REPORT.md',
    'FINAL_STATUS_REPORT.md',
    'FINAL_SUMMARY.md',
    'IMPORT_FIXED_AUTOFILL_READY.md',
    'LEVER_FIELD_DETECTION_FIX.md',
    'PRODUCTION_READY.md',
    'PRODUCTION_READY_SUMMARY.md',
    'RELEASE_READY.md',
    'ULTRA_FAST_SUMMARY.md',
    
    # Duplicate core files (originals moved to core/)
    'db.py',
    'models.py',
    'utils.py',
    
    # Production deployment files (consolidated)
    'launch_production_system.py',
    'production_deployment.py',
    'production_improvements.py',
    'run_comprehensive_tests.py',
    
    # Miscellaneous
    'error_handler.py',
    'form_validator.py',
    'retry_logic.py',
    'universal_application_template.py',
    'enhanced_application_ai.py',
    'demographic_handler.py',
    'job_board_analysis.json',
    'job_board_analyzer.py',
    'production_report.json',
    'all_application_questions.txt',
    'comprehensive_application_template.json',
    'application_log.log'
]

def remove_obsolete_files():
    """Remove obsolete files from the project"""
    removed_count = 0
    
    print("🧹 CLEANING UP OBSOLETE FILES")
    print("=" * 50)
    
    for file_path in REMOVE_FILES:
        if os.path.exists(file_path):
            try:
                if os.path.isfile(file_path):
                    os.remove(file_path)
                    print(f"✅ Removed file: {file_path}")
                    removed_count += 1
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)
                    print(f"✅ Removed directory: {file_path}")
                    removed_count += 1
            except Exception as e:
                print(f"❌ Failed to remove {file_path}: {e}")
        else:
            print(f"⚠️ File not found: {file_path}")
    
    # Clean up __pycache__ directories
    for root, dirs, files in os.walk('.'):
        if '__pycache__' in dirs:
            pycache_path = os.path.join(root, '__pycache__')
            try:
                shutil.rmtree(pycache_path)
                print(f"✅ Removed __pycache__: {pycache_path}")
                removed_count += 1
            except Exception as e:
                print(f"❌ Failed to remove {pycache_path}: {e}")
    
    print(f"\n📊 CLEANUP SUMMARY")
    print(f"Removed {removed_count} obsolete files/directories")
    print("✅ Project cleanup completed!")

def show_current_structure():
    """Show the current project structure after cleanup"""
    print("\n📁 CURRENT PROJECT STRUCTURE")
    print("=" * 40)
    
    for root, dirs, files in os.walk('.'):
        # Skip hidden directories and __pycache__
        dirs[:] = [d for d in dirs if not d.startswith('.') and d != '__pycache__']
        
        level = root.replace('.', '').count(os.sep)
        indent = ' ' * 2 * level
        print(f"{indent}{os.path.basename(root)}/")
        
        subindent = ' ' * 2 * (level + 1)
        for file in files:
            if not file.startswith('.') and not file.endswith('.pyc'):
                print(f"{subindent}{file}")

if __name__ == "__main__":
    print("🛡️ AUTO JOB-FINDER PROJECT CLEANUP")
    print("=" * 60)
    print("This script will remove obsolete files and organize the project structure.")
    print()
    
    response = input("Continue with cleanup? (y/N): ")
    if response.lower() == 'y':
        remove_obsolete_files()
        show_current_structure()
    else:
        print("Cleanup cancelled.")
