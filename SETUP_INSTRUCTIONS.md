# 🚀 JobFinderAI Setup Instructions

## 📋 **Initial Configuration Required**

Before using JobFinderAI, you need to configure it with your personal information. Follow these steps:

### **1. Configure Your Profile**

1. **Copy the template configuration:**
   ```bash
   cp config_template.yaml config.yaml
   ```

2. **Edit `config.yaml` with your information:**
   - Replace all placeholder values with your actual details
   - Update personal information (name, email, phone, address)
   - Add your work experience and education
   - Configure your job search preferences
   - Set your skills and certifications

### **2. Add Your Resume**

1. **Create the resume directory:**
   ```bash
   mkdir -p data/resume
   ```

2. **Add your resume file:**
   - Copy your resume PDF to `data/resume/your_resume.pdf`
   - Or create a text version at `data/resume/your_resume.txt`
   - Update the `docs.resume_current` path in `config.yaml`

### **3. Update Application Engine**

The application engine contains placeholder profile information that needs to be updated:

1. **Edit `core/application_engine.py`:**
   - Find the `self.profile` dictionary (around line 45)
   - Replace all placeholder values with your actual information

2. **Edit `main_bulletproof.py`:**
   - Update the profile information displayed in the help text
   - Replace placeholder email and contact information

3. **Edit `tests/test_application.py`:**
   - Update the test profile with your information

### **4. Environment Variables (Optional)**

For enhanced features, set these environment variables:

```bash
# For AI-powered features
export OPENAI_API_KEY="your-openai-api-key"

# For Google job search
export GOOGLE_CSE_CX="your-google-custom-search-engine-id"
export GOOGLE_CSE_API_KEY="your-google-api-key"
```

### **5. Test Your Configuration**

1. **Test the application:**
   ```bash
   python main.py
   ```

2. **Verify your profile loads correctly in the web interface**

3. **Test a job application:**
   ```bash
   python tests/test_application.py "https://boards.greenhouse.io/company/jobs/123"
   ```

## 🔒 **Security Notes**

- **Never commit your `config.yaml` to version control** - it contains personal information
- **Keep your API keys secure** and never share them publicly
- **Use strong passwords** for your application accounts
- **Review privacy settings** on job platforms before applying

## 📁 **File Structure After Setup**

```
JobFinderAI/
├── config.yaml                    # Your personal configuration (DO NOT COMMIT)
├── data/
│   ├── resume/
│   │   └── your_resume.pdf        # Your resume file
│   ├── logs/                      # Application logs
│   └── state/                     # Application state
├── core/
│   └── application_engine.py      # Updated with your profile
└── ...
```

## ✅ **Verification Checklist**

- [ ] `config.yaml` created and filled with your information
- [ ] Resume file added to `data/resume/` directory
- [ ] Profile information updated in `core/application_engine.py`
- [ ] Contact information updated in `main_bulletproof.py`
- [ ] Test profile updated in `tests/test_application.py`
- [ ] Application launches successfully with `python main.py`
- [ ] Your profile displays correctly in the web interface

## 🆘 **Need Help?**

If you encounter issues during setup:

1. Check the main [README.md](README.md) for troubleshooting
2. Verify all dependencies are installed: `pip install -r requirements.txt`
3. Ensure Python 3.8+ is installed
4. Check that Google Chrome is installed and accessible

---

**🎯 Once configured, you're ready to automate your job search with JobFinderAI!**
