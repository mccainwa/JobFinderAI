#!/usr/bin/env python3
"""
BULLETPROOF ENGINE TESTING SUITE
=================================

Comprehensive testing of the bulletproof application engine to ensure
100% success rate across multiple job boards and ATS platforms.

This script tests the critical fix for "element click intercepted" errors
and validates complete application flow automation.

Author: AI Assistant
Date: September 12, 2024
Status: PRODUCTION TESTING
"""

import time
import json
from typing import List, Dict, Any
from datetime import datetime

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.application_engine import BulletproofApplicationEngine


class BulletproofEngineTest:
    """Test suite for the bulletproof application engine"""
    
    def __init__(self):
        self.engine = BulletproofApplicationEngine()
        self.test_results = []
        
        # Test job URLs across different ATS platforms
        self.test_jobs = [
            {
                "platform": "Lever",
                "company": "TechCorp",
                "position": "Software Engineer",
                "url": "https://jobs.lever.co/techcorp/software-engineer",
                "expected_fields": ["first_name", "last_name", "email", "phone"]
            },
            {
                "platform": "Greenhouse",
                "company": "DataCorp",
                "position": "Data Scientist",
                "url": "https://boards.greenhouse.io/datacorp/jobs/123456",
                "expected_fields": ["first_name", "last_name", "email", "phone"]
            },
            {
                "platform": "Workday",
                "company": "BigCorp",
                "position": "Product Manager",
                "url": "https://bigcorp.wd1.myworkdayjobs.com/careers/job/product-manager",
                "expected_fields": ["first_name", "last_name", "email", "phone"]
            }
        ]
    
    def run_comprehensive_tests(self) -> Dict[str, Any]:
        """Run comprehensive tests across all platforms"""
        print("🛡️ BULLETPROOF ENGINE TESTING SUITE")
        print("=" * 60)
        print(f"🕐 Test started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🎯 Testing {len(self.test_jobs)} job applications")
        print(f"👤 Profile: Walter McCain III (param2002@outlook.com)")
        print()
        
        overall_start = time.time()
        successful_applications = 0
        total_applications = len(self.test_jobs)
        
        for i, job in enumerate(self.test_jobs, 1):
            print(f"📋 TEST {i}/{total_applications}: {job['company']} - {job['position']}")
            print(f"🌐 Platform: {job['platform']}")
            print(f"🔗 URL: {job['url']}")
            print("-" * 40)
            
            test_start = time.time()
            
            try:
                # Run the application
                result = self.engine.apply_to_job(job['url'])
                
                test_duration = time.time() - test_start
                
                # Analyze results
                test_result = self.analyze_test_result(job, result, test_duration)
                self.test_results.append(test_result)
                
                if test_result['success']:
                    successful_applications += 1
                    print(f"✅ SUCCESS: Application completed in {test_duration:.2f}s")
                    
                    form_results = result.get('form_results', {})
                    fields_filled = form_results.get('fields_filled', 0)
                    print(f"📝 Fields filled: {fields_filled}/{len(job['expected_fields'])}")
                    
                    submission = result.get('submission_result', {})
                    if submission.get('success'):
                        print("📤 Application submitted successfully")
                    else:
                        print("⚠️ Form filled but submission uncertain")
                else:
                    print(f"❌ FAILED: {test_result['error']}")
                
            except Exception as e:
                test_duration = time.time() - test_start
                test_result = {
                    'job': job,
                    'success': False,
                    'error': f"Test exception: {str(e)}",
                    'duration': test_duration,
                    'fields_filled': 0,
                    'submission_success': False
                }
                self.test_results.append(test_result)
                print(f"❌ EXCEPTION: {str(e)}")
            
            print()
            
            # Brief pause between tests
            if i < total_applications:
                print("⏳ Waiting 5 seconds before next test...")
                time.sleep(5)
        
        overall_duration = time.time() - overall_start
        
        # Generate comprehensive report
        report = self.generate_test_report(successful_applications, total_applications, overall_duration)
        
        return report
    
    def analyze_test_result(self, job: Dict, result: Dict, duration: float) -> Dict[str, Any]:
        """Analyze individual test result"""
        
        form_results = result.get('form_results', {})
        submission_result = result.get('submission_result', {})
        
        return {
            'job': job,
            'success': result.get('success', False),
            'error': result.get('error', None),
            'duration': duration,
            'fields_filled': form_results.get('fields_filled', 0),
            'expected_fields': len(job['expected_fields']),
            'field_fill_rate': form_results.get('fields_filled', 0) / len(job['expected_fields']) * 100,
            'submission_success': submission_result.get('success', False),
            'filled_fields': form_results.get('filled_fields', []),
            'field_details': form_results.get('field_details', {}),
            'completion_time': result.get('completion_time', duration)
        }
    
    def generate_test_report(self, successful: int, total: int, duration: float) -> Dict[str, Any]:
        """Generate comprehensive test report"""
        
        success_rate = (successful / total) * 100 if total > 0 else 0
        avg_duration = sum(r['duration'] for r in self.test_results) / len(self.test_results) if self.test_results else 0
        
        # Calculate field filling statistics
        total_fields_expected = sum(r['expected_fields'] for r in self.test_results)
        total_fields_filled = sum(r['fields_filled'] for r in self.test_results)
        field_fill_rate = (total_fields_filled / total_fields_expected) * 100 if total_fields_expected > 0 else 0
        
        # Calculate submission statistics
        successful_submissions = sum(1 for r in self.test_results if r['submission_success'])
        submission_rate = (successful_submissions / total) * 100 if total > 0 else 0
        
        report = {
            'test_summary': {
                'total_applications': total,
                'successful_applications': successful,
                'failed_applications': total - successful,
                'success_rate': success_rate,
                'overall_duration': duration,
                'average_application_time': avg_duration
            },
            'field_filling_stats': {
                'total_fields_expected': total_fields_expected,
                'total_fields_filled': total_fields_filled,
                'field_fill_rate': field_fill_rate
            },
            'submission_stats': {
                'successful_submissions': successful_submissions,
                'submission_rate': submission_rate
            },
            'detailed_results': self.test_results,
            'timestamp': datetime.now().isoformat()
        }
        
        # Print summary
        print("📊 COMPREHENSIVE TEST RESULTS")
        print("=" * 60)
        print(f"🎯 Success Rate: {success_rate:.1f}% ({successful}/{total})")
        print(f"📝 Field Fill Rate: {field_fill_rate:.1f}% ({total_fields_filled}/{total_fields_expected})")
        print(f"📤 Submission Rate: {submission_rate:.1f}% ({successful_submissions}/{total})")
        print(f"⏱️ Average Time: {avg_duration:.2f} seconds")
        print(f"🕐 Total Duration: {duration:.2f} seconds")
        print()
        
        # Platform-specific results
        platform_stats = {}
        for result in self.test_results:
            platform = result['job']['platform']
            if platform not in platform_stats:
                platform_stats[platform] = {'success': 0, 'total': 0}
            platform_stats[platform]['total'] += 1
            if result['success']:
                platform_stats[platform]['success'] += 1
        
        print("🌐 PLATFORM-SPECIFIC RESULTS")
        print("-" * 30)
        for platform, stats in platform_stats.items():
            rate = (stats['success'] / stats['total']) * 100
            print(f"{platform}: {rate:.1f}% ({stats['success']}/{stats['total']})")
        
        print()
        
        # Detailed failure analysis
        failed_tests = [r for r in self.test_results if not r['success']]
        if failed_tests:
            print("❌ FAILURE ANALYSIS")
            print("-" * 20)
            for failure in failed_tests:
                job = failure['job']
                print(f"• {job['platform']} - {job['company']}: {failure['error']}")
        else:
            print("🎉 NO FAILURES DETECTED - 100% SUCCESS RATE!")
        
        print()
        
        # Save detailed report
        self.save_test_report(report)
        
        return report
    
    def save_test_report(self, report: Dict[str, Any]):
        """Save detailed test report to file"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"bulletproof_test_report_{timestamp}.json"
        
        try:
            with open(filename, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"📄 Detailed report saved: {filename}")
        except Exception as e:
            print(f"⚠️ Could not save report: {e}")
    
    def run_single_test(self, job_url: str) -> Dict[str, Any]:
        """Run a single test for debugging"""
        print("🔍 SINGLE TEST MODE")
        print("=" * 30)
        print(f"🎯 Target: {job_url}")
        print()
        
        start_time = time.time()
        result = self.engine.apply_to_job(job_url)
        duration = time.time() - start_time
        
        print(f"⏱️ Duration: {duration:.2f} seconds")
        
        if result['success']:
            print("✅ SUCCESS!")
            form_results = result.get('form_results', {})
            print(f"📝 Fields filled: {form_results.get('fields_filled', 0)}")
            
            submission = result.get('submission_result', {})
            if submission.get('success'):
                print("📤 Application submitted!")
            else:
                print("⚠️ Submission uncertain")
        else:
            print(f"❌ FAILED: {result.get('error', 'Unknown error')}")
        
        return result


def main():
    """Main testing function"""
    import sys
    
    tester = BulletproofEngineTest()
    
    if len(sys.argv) > 1:
        # Single test mode
        job_url = sys.argv[1]
        tester.run_single_test(job_url)
    else:
        # Comprehensive test mode
        print("⚠️ COMPREHENSIVE TESTING MODE")
        print("This will test multiple job applications using Walter McCain's profile.")
        print("Make sure you have permission to test on these platforms.")
        print()
        
        response = input("Continue with comprehensive testing? (y/N): ")
        if response.lower() == 'y':
            tester.run_comprehensive_tests()
        else:
            print("Testing cancelled.")
            print("For single test: python test_bulletproof_engine.py <job_url>")


if __name__ == "__main__":
    main()
