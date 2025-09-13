# 📖 Job-Finder Pro User Guide

Welcome to Job-Finder Pro, your AI-powered job application automation system! This guide will help you get the most out of the redesigned interface and powerful automation features.

## 🚀 Getting Started

### First Launch
1. Run the application: `python run_redesigned.py`
2. The application will open in your browser at `http://localhost:8501`
3. You'll see the welcome screen with feature highlights

### Initial Setup
1. **Configure Profile** (Settings > Profile)
   - Enter your personal information
   - Add professional links (LinkedIn, GitHub, etc.)
   - Set EEO information (stored locally only)

2. **Set Job Preferences** (Settings > Job Preferences)
   - Define target job titles and roles
   - Set required and nice-to-have keywords
   - Configure work modes and locations
   - Set auto-apply threshold

3. **AI Configuration** (Settings > AI Configuration)
   - Choose between Ollama (local) or OpenAI
   - Test your AI connection
   - Configure AI features

## 🎯 Main Features

### 1. Smart Job Search
**Location:** Dashboard > Smart Search or Job Search page

**AI-Suggested Jobs:**
- AI analyzes your resume automatically
- Suggests relevant job titles and keywords
- Finds jobs from multiple sources
- Ranks jobs based on your profile

**Custom Search:**
- Define specific job titles and keywords
- Control search parameters manually
- Good for targeting specific roles

**Bulk URL Import:**
- Paste job application URLs (one per line)
- AI processes and analyzes each job
- Automatically ranks and categorizes

### 2. Job Status Management
**Location:** Job Status page

**Three organized sections:**
- **✅ Completed:** Successfully submitted applications
- **⏳ Pending/Queued:** Jobs ready for application
- **❌ Failed:** Applications that encountered errors

**Features:**
- View detailed job information
- Retry failed applications
- Process pending applications in bulk

### 3. Batch Application System
**Location:** Batch Apply page

**Configuration Options:**
- Set maximum applications per batch
- Enable/disable pause between applications
- Toggle auto-submit vs manual review
- Generate personalized cover letters
- Use AI for application prompts

**Process:**
1. Select jobs from the queue
2. Configure batch settings
3. Start processing
4. Monitor real-time progress
5. Review results and reports

### 4. Reports & Analytics
**Location:** Reports page

**Analytics Dashboard:**
- Success rate tracking
- Application volume over time
- Source performance analysis
- Processing time metrics

**Detailed Reports:**
- Success analysis with top companies/sources
- Failure analysis with error diagnostics
- Performance insights and recommendations
- Troubleshooting guides for common issues

## 🤖 AI Features

### Resume Analysis
- Automatically extracts skills and experience
- Suggests relevant job titles
- Identifies key keywords for searches
- Updates suggestions based on your profile

### Personalized Cover Letters
- Generated for each specific job
- Tailored to company and role
- Uses your resume and job description
- Saved as professional DOCX files

### Smart Application Responses
- AI generates responses to common questions
- Contextual answers based on job requirements
- Handles various application prompts
- Maintains consistency with your profile

### Job Matching & Scoring
- AI scores jobs based on relevance
- Considers your skills, experience, and preferences
- Prioritizes high-potential opportunities
- Auto-queues jobs above threshold

## ⚙️ Settings & Configuration

### Profile Settings
- **Personal Information:** Name, email, phone, location
- **Work Authorization:** Citizenship/visa status
- **Professional Links:** LinkedIn, GitHub, portfolio
- **EEO Information:** Optional, stored locally only

### Job Preferences
- **Work Modes:** Remote, hybrid, onsite preferences
- **Locations:** Target geographic areas
- **Job Titles:** Roles you're interested in
- **Keywords:** Required and nice-to-have skills
- **Exclusions:** Keywords to avoid
- **Thresholds:** Auto-apply score threshold

### AI Configuration
- **Provider:** Ollama (local) or OpenAI (cloud)
- **Model Selection:** Choose specific AI models
- **Feature Toggles:** Enable/disable AI features
- **Quality Settings:** Creativity and response style

### Application Settings
- **Automation Behavior:** Pause settings, screenshots
- **Supported Platforms:** Whitelist management
- **Retry Logic:** Failed application handling
- **Credentials:** Environment variable setup

### System Settings
- **File Paths:** Resume and document locations
- **Discovery Settings:** Search parameters
- **Data Management:** Export and cleanup options

## 🔧 Troubleshooting

### Common Issues

**AI Connection Problems:**
- Check if Ollama is running (for local AI)
- Verify OpenAI API key (for cloud AI)
- Test connection in Settings > AI Configuration

**Login Failures:**
- Verify credentials in environment variables
- Clear login state in Settings > Application Settings
- Check if websites require 2FA

**Application Errors:**
- Review error reports in Reports > Failure Analysis
- Check screenshots for visual debugging
- Follow troubleshooting guides for specific errors

**Performance Issues:**
- Reduce batch size for slower connections
- Check system resources and internet speed
- Monitor application health in Reports

### Getting Help

**Error Diagnostics:**
- Check Reports > Failure Analysis for detailed error information
- Review troubleshooting guides for specific error types
- Use screenshots to understand what went wrong

**Performance Monitoring:**
- Monitor success rates in Reports > Performance Insights
- Track application health metrics
- Follow recommendations for optimization

## 📊 Best Practices

### Effective Job Searching
1. **Start with AI-Suggested Jobs** for best results
2. **Review and refine** your job preferences regularly
3. **Monitor success rates** and adjust thresholds
4. **Use bulk URL import** for specific opportunities

### Successful Applications
1. **Keep your resume updated** and accessible
2. **Review generated cover letters** before applying
3. **Monitor application progress** in real-time
4. **Address failed applications** promptly

### System Maintenance
1. **Regularly update** your profile and preferences
2. **Clear login state** if experiencing authentication issues
3. **Monitor error reports** for recurring problems
4. **Keep credentials** up to date in environment variables

## 🔒 Privacy & Security

### Data Storage
- All data stored locally in the `data/` directory
- No external servers required for core functionality
- EEO information never transmitted externally

### Credentials
- Stored in environment variables only
- Never logged or transmitted in plain text
- Can be cleared and reset at any time

### AI Processing
- Resume analysis happens locally (Ollama) or securely (OpenAI)
- Job descriptions processed for matching only
- No personal data stored by AI providers

## 📈 Advanced Features

### Custom Automation
- Modify application behavior in Settings
- Create custom keyword lists and exclusions
- Set up complex filtering rules

### Batch Processing
- Process multiple applications simultaneously
- Monitor progress with real-time updates
- Generate comprehensive reports

### Analytics & Insights
- Track performance over time
- Identify successful patterns
- Optimize application strategy

## 🆘 Support

### Self-Help Resources
1. **Error Reports:** Detailed diagnostics in Reports section
2. **Troubleshooting Guides:** Built-in guides for common issues
3. **Health Monitoring:** System performance tracking
4. **Configuration Validation:** Settings verification

### Getting Additional Help
- Review error logs in `data/logs/`
- Check application reports for detailed information
- Verify configuration in Settings pages
- Test individual components (AI, credentials, etc.)

---

**Happy job hunting with Job-Finder Pro! 🎯**
