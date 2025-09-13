#!/usr/bin/env python3
"""
Auto Job-Finder Pro - Main Application Launcher
Launches the full Streamlit web application for comprehensive job automation
"""

import os
import sys
import subprocess
import platform
from pathlib import Path


def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        print(f"Current version: {sys.version}")
        return False
    return True


def check_dependencies():
    """Check if required dependencies are installed"""
    missing_deps = []
    
    try:
        import streamlit
    except ImportError:
        missing_deps.append("streamlit")

    try:
        import sqlmodel
    except ImportError:
        missing_deps.append("sqlmodel")

    try:
        import plotly
    except ImportError:
        missing_deps.append("plotly")

    try:
        import pandas
    except ImportError:
        missing_deps.append("pandas")

    return missing_deps


def install_dependencies(missing_deps):
    """Install missing dependencies"""
    print(f"📦 Installing missing dependencies: {', '.join(missing_deps)}")
    
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install"] + missing_deps)
        print("✅ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError:
        print("❌ Failed to install dependencies")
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


def launch_streamlit_app():
    """Launch the Streamlit application"""
    print("🚀 Launching Auto Job-Finder Pro...")
    print("Opening in your default browser...")
    print("=" * 60)
    print("🌐 Application will be available at: http://localhost:8501")
    print("📖 User Guide: See docs/USER_GUIDE.md for detailed instructions")
    print("⚙️ Settings: Configure your profile and preferences in the app")
    print("=" * 60)

    try:
        # Run the Streamlit application
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "app_redesigned.py",
            "--server.headless", "false",
            "--server.port", "8501",
            "--browser.gatherUsageStats", "false"
        ])
    except KeyboardInterrupt:
        print("\n👋 Auto Job-Finder Pro stopped")
        print("Thank you for using Auto Job-Finder Pro!")
    except Exception as e:
        print(f"❌ Error running application: {e}")
        print("Try running: streamlit run app_redesigned.py")


def main():
    """Main application launcher"""
    print("🎯 Auto Job-Finder Pro - AI-Powered Job Application Automation")
    print("=" * 70)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Create data directories
    create_data_directories()
    
    # Check dependencies
    missing_deps = check_dependencies()
    if missing_deps:
        if not install_dependencies(missing_deps):
            sys.exit(1)
    else:
        print("✅ All dependencies are installed")
    
    # Check configuration
    config_path = Path("config.yaml")
    if not config_path.exists():
        print("⚠️ config.yaml not found - using defaults")
    else:
        print("✅ Configuration file found")
    
    print("\n" + "=" * 70)
    print("🎉 All checks passed! Starting Auto Job-Finder Pro...")
    print("=" * 70)
    
    # Launch the Streamlit application
    launch_streamlit_app()


if __name__ == "__main__":
    main()
