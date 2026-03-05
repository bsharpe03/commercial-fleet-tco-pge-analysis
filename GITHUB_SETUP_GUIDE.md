# GitHub Setup Guide for First-Time Users

This guide walks you through setting up a GitHub repository to share your analysis code with NRDC and make it available for potential data requests in the regulatory proceeding.

---

## Why GitHub?

GitHub provides:
- **Version control:** Track all changes to your analysis over time
- **Transparency:** Anyone can view and download your methodology
- **Audit trail:** Complete history of when changes were made
- **Collaboration:** Easy sharing with NRDC and regulatory parties

---

## Step 1: Create a GitHub Account

1. Go to [github.com](https://github.com)
2. Click "Sign up" in the top right
3. Follow the prompts to create your account
   - Use a professional email address
   - Choose a username (e.g., `atlas-policy` or your name)
4. Verify your email address

**Time:** ~5 minutes

---

## Step 2: Install Git on Your Computer

### For Mac:
1. Open Terminal (Applications → Utilities → Terminal)
2. Type: `git --version`
3. If Git isn't installed, macOS will prompt you to install it
4. Follow the prompts to install Xcode Command Line Tools

### For Windows:
1. Download Git from [git-scm.com/download/win](https://git-scm.com/download/win)
2. Run the installer
3. Use default settings (just keep clicking "Next")
4. Open "Git Bash" from your Start menu when complete

### For Linux:
```bash
sudo apt-get install git  # Ubuntu/Debian
sudo yum install git      # Fedora/CentOS
```

**Time:** ~10 minutes

---

## Step 3: Configure Git

Open Terminal (Mac/Linux) or Git Bash (Windows) and run:

```bash
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"
```

Use the same email you used for GitHub.

**Time:** ~2 minutes

---

## Step 4: Create a New Repository on GitHub

1. Log in to GitHub
2. Click the "+" icon in the top right → "New repository"
3. Fill in the details:
   - **Repository name:** `commercial-fleet-tco-pge-analysis`
   - **Description:** "TCO analysis for NRDC testimony on PG&E rate impacts"
   - **Visibility:** 
     - Choose "Private" initially if you want to review before making public
     - Change to "Public" when ready to share
   - **Initialize with:**
     - ✅ Check "Add a README file"
     - ❌ Don't add .gitignore or license yet
4. Click "Create repository"

**Time:** ~3 minutes

---

## Step 5: Prepare Your Analysis Files

Organize your files in a folder on your computer:

```
commercial-fleet-tco-pge/
├── commercial_fleet_tco_analysis.py
├── README.md
├── requirements.txt
├── METHODOLOGY.md
├── validation_script.py
└── output/
    └── (your CSV result files)
```

**Important:** 
- Make sure all file paths in the scripts are relative (not absolute like `/Users/ben/...`)
- Remove any sensitive information (API keys, personal data, etc.)
- Check that CSV files contain only the results you want to share

**Time:** ~10 minutes

---

## Step 6: Upload Files to GitHub

### Option A: Using GitHub Website (Easiest for Beginners)

1. Go to your repository on GitHub
2. Click "Add file" → "Upload files"
3. Drag and drop all your files
4. Add a commit message: "Initial upload of TCO analysis scripts and results"
5. Click "Commit changes"

**Time:** ~5 minutes

### Option B: Using Git Command Line (Recommended for Future Updates)

1. Open Terminal/Git Bash
2. Navigate to your folder:
   ```bash
   cd /path/to/your/commercial-fleet-tco-pge
   ```

3. Initialize Git repository:
   ```bash
   git init
   ```

4. Connect to GitHub:
   ```bash
   git remote add origin https://github.com/YOUR-USERNAME/commercial-fleet-tco-pge-analysis.git
   ```
   (Replace YOUR-USERNAME with your actual GitHub username)

5. Add all files:
   ```bash
   git add .
   ```

6. Commit files:
   ```bash
   git commit -m "Initial upload of TCO analysis scripts and results"
   ```

7. Push to GitHub:
   ```bash
   git branch -M main
   git push -u origin main
   ```

8. If prompted, enter your GitHub username and password
   - **Note:** GitHub now requires a Personal Access Token instead of password
   - Create one at: Settings → Developer settings → Personal access tokens → Generate new token
   - Give it "repo" permissions
   - Use this token as your password

**Time:** ~10-15 minutes

---

## Step 7: Verify Upload

1. Go to your repository on GitHub
2. Refresh the page
3. You should see all your files listed
4. Click on `README.md` to make sure it displays properly
5. Click on `commercial_fleet_tco_analysis.py` to verify the code is there

**Time:** ~2 minutes

---

## Step 8: Make Repository Public (When Ready)

When you're ready to share with NRDC and make it available for the proceeding:

1. Go to your repository on GitHub
2. Click "Settings" (top right)
3. Scroll down to "Danger Zone"
4. Click "Change visibility"
5. Select "Make public"
6. Type the repository name to confirm
7. Click "I understand, make this repository public"

**Time:** ~2 minutes

---

## Step 9: Share with NRDC

Send Jordan the repository URL:

```
https://github.com/YOUR-USERNAME/commercial-fleet-tco-pge-analysis
```

Include in your email:
- Repository URL
- Brief description of what's in the repository
- Note that this is the complete reproducible analysis
- Mention which CSV files correspond to which testimony tables

**Example email:**

```
Hi Jordan,

I've uploaded the complete TCO analysis to GitHub for transparency and 
reproducibility:

https://github.com/[your-username]/commercial-fleet-tco-pge-analysis

The repository contains:
- Full Python simulation code with detailed documentation
- All input assumptions and rate structures
- Output CSV files with results for all scenarios
- README with methodology explanation
- Validation scripts for quality assurance

The main script is commercial_fleet_tco_analysis.py which generates:
- class2b_van_tco_results_*.csv (for Table 3 and Table 4)
- transit_bus_tco_results_*.csv (for Table 4)
- class8_truck_tco_results_*.csv (for Table 4)

Anyone can download and run the analysis to reproduce our findings.
Let me know if you need any clarification on the methodology or code.

Best,
Ben
```

---

## Step 10: Making Updates (After Initial Upload)

If you need to update the analysis:

### Using Website:
1. Click on the file you want to update
2. Click the pencil icon (Edit)
3. Make your changes
4. Add commit message explaining what you changed
5. Click "Commit changes"

### Using Command Line:
```bash
# Navigate to your folder
cd /path/to/your/commercial-fleet-tco-pge

# Make your edits to files

# Add changes
git add .

# Commit with message
git commit -m "Updated rate calculations to reflect Errata II"

# Push to GitHub
git push
```

---

## Common Issues and Solutions

### "Permission denied" when pushing

**Problem:** GitHub authentication failing  
**Solution:** 
1. Create a Personal Access Token (Settings → Developer settings → Personal access tokens)
2. Use the token as your password when prompted
3. Or, set up SSH keys (more advanced): [docs.github.com/en/authentication](https://docs.github.com/en/authentication/connecting-to-github-with-ssh)

### "Repository not found"

**Problem:** Incorrect repository URL  
**Solution:** Double-check the URL matches your repository exactly (case-sensitive)

### Files not showing up

**Problem:** Files weren't staged before commit  
**Solution:** Make sure you ran `git add .` before `git commit`

### Large file warnings

**Problem:** CSV files too large (>100MB)  
**Solution:** 
- GitHub has a 100MB file size limit
- If your CSV files are huge, consider:
  - Compressing them (.zip or .gz)
  - Using Git LFS (Large File Storage)
  - Uploading only summary results, not raw iteration data

---

## Resources

- **GitHub Docs:** [docs.github.com](https://docs.github.com)
- **Git Tutorial:** [git-scm.com/book/en/v2](https://git-scm.com/book/en/v2)
- **Markdown Guide:** [www.markdownguide.org](https://www.markdownguide.org) (for editing README files)

---

## Security Best Practices

✅ **DO:**
- Use descriptive commit messages
- Keep repository public once analysis is finalized
- Include thorough documentation
- Remove any API keys or passwords before uploading

❌ **DON'T:**
- Upload proprietary data you don't have rights to share
- Include personal information (home addresses, phone numbers)
- Upload files with absolute file paths that reference your personal directories
- Commit API keys, passwords, or credentials

---

## Support

If you get stuck:
1. Google the error message (someone has probably solved it before)
2. Check [GitHub Community Forum](https://github.community)
3. Ask a colleague familiar with Git/GitHub
4. Reach out to GitHub Support if you suspect an account issue

**Total Time for Complete Setup:** ~45-60 minutes for first time

Once set up, future updates take <5 minutes!
