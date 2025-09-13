#!/usr/bin/env python3
"""
Job-Finder Pro Startup Script
Launches the redesigned AI-powered job application automation system
"""

import os
import sys
import subprocess
import platform
from pathlib import Path


def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 11):
        print("❌ Python 3.11 or higher is required")
        print(f"Current version: {sys.version}")
        return False
    return True


def check_virtual_environment():
    """Check if running in virtual environment"""
    return hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix)


def install_dependencies():
    """Install required dependencies"""
    print("📦 Installing dependencies...")
    
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError:
        print("❌ Failed to install dependencies")
        return False


def install_playwright():
    """Install Playwright browsers"""
    print("🎭 Installing Playwright browsers...")
    
    try:
        subprocess.check_call([sys.executable, "-m", "playwright", "install"])
        print("✅ Playwright browsers installed successfully")
        return True
    except subprocess.CalledProcessError:
        print("❌ Failed to install Playwright browsers")
        return False


def check_config_file():
    """Check if config file exists and is properly configured"""
    config_path = Path("config.yaml")
    
    if not config_path.exists():
        print("❌ config.yaml not found")
        print("Please copy config.yaml.example to config.yaml and configure it")
        return False
    
    print("✅ Configuration file found")
    return True


def check_resume_file():
    """Check if resume file exists"""
    # Common resume paths
    resume_paths = [
        "data/resume/current.pdf",
        "data/resume/WMIII_Resume.pdf",
        "data/resume/resume.pdf"
    ]
    
    for path in resume_paths:
        if Path(path).exists():
            print(f"✅ Resume found: {path}")
            return True
    
    print("⚠️ Resume file not found")
    print("Please place your resume at: data/resume/current.pdf")
    print("Or update the path in config.yaml")
    return False


def create_data_directories():
    """Create necessary data directories"""
    directories = [
        "data",
        "data/resume",
        "data/docs",
        "data/state",
        "data/logs"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
    
    print("✅ Data directories created")


def run_application():
    """Launch the Streamlit application"""
    print("🚀 Launching Job-Finder Pro...")
    print("Opening in your default browser...")
    print("=" * 60)
    print("🌐 Application will be available at: http://localhost:8501")
    print("📖 User Guide: See USER_GUIDE.md for detailed instructions")
    print("⚙️ Settings: Configure your profile and preferences in the app")
    print("=" * 60)

    try:
        # Run the redesigned application
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "app_redesigned.py",
            "--server.headless", "false",
            "--server.port", "8501",
            "--browser.gatherUsageStats", "false"
        ])
    except KeyboardInterrupt:
        print("\n👋 Job-Finder Pro stopped")
        print("Thank you for using Job-Finder Pro!")
    except Exception as e:
        print(f"❌ Error running application: {e}")
        print("Try running: streamlit run app_redesigned.py")


def main():
    """Main startup function"""
    print("🎯 Job-Finder Pro - AI-Powered Job Application Automation")
    print("=" * 60)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Check virtual environment
    if not check_virtual_environment():
        print("⚠️ Not running in a virtual environment")
        print("It's recommended to use a virtual environment")
        response = input("Continue anyway? (y/N): ")
        if response.lower() != 'y':
            print("Please create and activate a virtual environment first:")
            print("  python -m venv .venv")
            if platform.system() == "Windows":
                print("  .venv\\Scripts\\activate")
            else:
                print("  source .venv/bin/activate")
            sys.exit(1)
    
    # Create data directories
    create_data_directories()
    
    # Check if dependencies are installed
    missing_deps = []
    try:
        import streamlit
    except ImportError:
        missing_deps.append("streamlit")

    try:
        import playwright
    except ImportError:
        missing_deps.append("playwright")

    try:
        import plotly
    except ImportError:
        missing_deps.append("plotly")

    try:
        import pandas
    except ImportError:
        missing_deps.append("pandas")

    if missing_deps:
        print(f"📦 Installing missing dependencies: {', '.join(missing_deps)}")
        if not install_dependencies():
            sys.exit(1)

        # Install Playwright browsers
        if not install_playwright():
            sys.exit(1)
    else:
        print("✅ All dependencies are installed")
    
    # Check configuration
    if not check_config_file():
        sys.exit(1)
    
    # Check resume file (warning only)
    check_resume_file()
    
    print("\n" + "=" * 60)
    print("🎉 All checks passed! Starting Job-Finder Pro...")
    print("=" * 60)
    
    # Run the application
    run_application()


if __name__ == "__main__":
    main()
