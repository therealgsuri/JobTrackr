#!/usr/bin/env python3
"""
PM Job Monitor Scheduler

This script runs the automated job monitoring system with:
- Hourly checks: 7am-10pm EST (16 checks per day)  
- Daily summaries: 7am EST every day

Run with: python scheduler.py
"""

from main import run_scheduler

if __name__ == '__main__':
    print("🚀 Starting PM Job Monitor Scheduler...")
    print("📋 Schedule: Hourly checks 7am-10pm EST, Daily summaries at 7am EST")
    print("⏹️  Press Ctrl+C to stop the scheduler")
    print()
    
    try:
        run_scheduler()
    except KeyboardInterrupt:
        print("\n⏹️  Scheduler stopped by user")
    except Exception as e:
        print(f"\n💥 Scheduler error: {e}")