# 🎯 Job-Finder Pro

**AI-Powered Job Application Automation System**

Streamline your job search with intelligent automation that finds, analyzes, and applies to relevant opportunities while you focus on what matters most.

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io)

## ✨ Features

### 🤖 **AI-Powered Intelligence**
- **Smart Job Discovery**: Automatically finds relevant jobs from 15+ ATS platforms
- **Resume Analysis**: AI analyzes your resume to suggest optimal job titles and keywords
- **Intelligent Matching**: Advanced scoring algorithm ranks opportunities by relevance
- **Personalized Applications**: Generates custom cover letters and responses

### ⚡ **Automation & Efficiency**
- **Batch Processing**: Apply to 5-20 jobs simultaneously
- **Multi-Source Search**: Greenhouse, Lever, Workday, and company career pages
- **Real-time Progress**: Live updates during job search and application processes
- **Error Recovery**: Robust error handling with detailed diagnostics

### 📊 **Comprehensive Management**
- **Status Tracking**: Organized view of Completed/Pending/Failed applications
- **Analytics Dashboard**: Success rates, performance metrics, and insights
- **Resume Management**: Upload, preview, and AI analysis of your resume
- **Settings Control**: Extensive customization options

## 🚀 Quick Start

### 1. **Installation**
```bash
# Clone the repository
git clone https://github.com/yourusername/job-finder-pro.git
cd job-finder-pro

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install
```

### 2. **Configuration**
```bash
# Launch the application
python run_redesigned.py

# Configure in the web interface:
# 1. Upload your resume (Settings → Resume)
# 2. Set job preferences (Settings → Job Preferences)
# 3. Configure AI settings (Settings → AI Configuration)
```

### 3. **Start Job Searching**
```bash
# Access the web interface at http://localhost:8501
# 1. Go to "Enhanced Job Search"
# 2. Try "Demo Search" to see how it works
# 3. Use "AI-Powered Search" for real job discovery
# 4. Monitor progress in "Job Status" dashboard
```

## 🎯 **How It Works**

### **Search Strategies**
1. **Direct ATS Search**: Queries Greenhouse, Lever, Workday APIs directly
2. **Company Career Pages**: Searches major tech company job boards
3. **Job Board Integration**: Extracts opportunities from startup job boards
4. **Google Custom Search**: Optional enhanced search with Google CSE

### **AI Processing**
1. **Resume Analysis**: Extracts skills, experience, and suggests job titles
2. **Job Matching**: Scores opportunities based on your profile
3. **Content Generation**: Creates personalized application materials
4. **Continuous Learning**: Improves recommendations based on your feedback

## 📋 **Requirements**

### **System Requirements**
- **Python**: 3.8 or higher
- **Operating System**: Windows, macOS, or Linux
- **Memory**: 4GB RAM minimum, 8GB recommended
- **Storage**: 2GB free space

### **AI Requirements (Choose One)**
- **Ollama** (Recommended): Free, local AI processing
  - Install: [ollama.ai](https://ollama.ai)
  - Models: `llama3:latest`, `qwen2.5-coder:latest`, or `deepseek-coder:latest`
- **OpenAI API**: Cloud-based AI (requires API key)

### **Optional Enhancements**
- **Google Custom Search API**: Enhanced job discovery
- **Gmail API**: Job alert processing

## 🛠️ **Project Structure**

```
job-finder-pro/
├── 📱 app_redesigned.py          # Main Streamlit application
├── 🚀 run_redesigned.py          # Application launcher
├── 🤖 ai_job_search.py           # AI-powered job discovery
├── 🔍 job_search_engine.py       # Multi-strategy search engine
├── 🎨 ui_components.py           # User interface components
├── ⚙️ settings_page.py           # Configuration management
├── 📊 reports_dashboard.py       # Analytics and reporting
├── 🔧 batch_application.py       # Automated application processing
├── 📄 requirements.txt           # Python dependencies
├── 📖 USER_GUIDE.md             # Detailed usage instructions
├── 🗃️ data/                     # Application data
│   ├── resume/                  # Resume storage
│   ├── db.sqlite               # Application database
│   └── logs/                   # Application logs
├── 🔧 scrape/                   # Web scraping modules
├── 🤖 apply/                    # Application automation
├── 📝 generate/                 # Content generation
└── 🔗 integrations/             # External API integrations
```

## 📚 **Documentation**

- **[📖 User Guide](USER_GUIDE.md)**: Complete setup and usage instructions
- **[⚙️ Configuration Guide](config.yaml)**: All available settings and options

## 🤝 **Contributing**

We welcome contributions! Here's how to get started:

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Make your changes** and add tests
4. **Commit your changes**: `git commit -m 'Add amazing feature'`
5. **Push to the branch**: `git push origin feature/amazing-feature`
6. **Open a Pull Request**

### **Development Setup**
```bash
# Install development dependencies
pip install -r requirements.txt

# Run the application
python run_redesigned.py

# Access at http://localhost:8501
```

## 📄 **License**

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 **Acknowledgments**

- **Streamlit** for the amazing web framework
- **Playwright** for reliable web automation
- **SQLModel** for elegant database operations
- **OpenAI/Ollama** for AI capabilities
- **The open-source community** for inspiration and tools

## 📞 **Support**

- **Issues**: [GitHub Issues](https://github.com/yourusername/job-finder-pro/issues)
- **Documentation**: [User Guide](USER_GUIDE.md)

---

**⭐ If this project helps you land your dream job, please give it a star!**
