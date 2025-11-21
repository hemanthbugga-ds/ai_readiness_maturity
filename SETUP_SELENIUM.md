# Selenium Setup Guide

The hybrid scraper now supports JavaScript-heavy websites using Selenium. Here's how to set it up:

## Installation Steps

### 1. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 2. Install ChromeDriver

#### Option A: Automatic Installation (Recommended)
```bash
pip install webdriver-manager
```

Then update `selenium_scraper.py` line 49 to use webdriver-manager:
```python
from webdriver_manager.chrome import ChromeDriverManager
self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
```

#### Option B: Manual Installation
1. Check your Chrome version: `chrome://version/`
2. Download matching ChromeDriver: https://chromedriver.chromium.org/downloads
3. Add ChromeDriver to your system PATH

**Windows:**
- Place `chromedriver.exe` in `C:\Windows\System32\` or add its folder to PATH

**Mac/Linux:**
```bash
# Move to /usr/local/bin
sudo mv chromedriver /usr/local/bin/
sudo chmod +x /usr/local/bin/chromedriver
```

### 3. Verify Installation
```python
from selenium import webdriver
driver = webdriver.Chrome()
driver.quit()
```

If this runs without errors, you're ready!

## How It Works

### Hybrid Scraping Strategy

**Stage 1: Static HTML Attempt (Fast - 2-3 seconds)**
- Uses BeautifulSoup + requests
- Works for most traditional websites
- No browser overhead

**Stage 2: JavaScript Detection**
- If < 5 links found on homepage → JavaScript likely needed
- Automatically switches to Selenium

**Stage 3: JavaScript Link Discovery (15 seconds max)**
- Headless Chrome loads page with JavaScript
- Interacts with dropdowns to reveal hidden links
- Extracts all navigation links

**Stage 4: Fast Static Crawling**
- Uses discovered links with fast static scraper
- Best of both worlds: comprehensive + fast

### Time Limits

| Scraping Type | Time Limit | Pages Scraped |
|---------------|------------|---------------|
| Static HTML   | 25 seconds | 5 pages max   |
| Hybrid (JS)   | 40 seconds | 5 pages max   |

**JavaScript overhead:** ~15 seconds (homepage only)
**Remaining pages:** Static scraping (fast)

### Examples

**databeat.io (JavaScript-heavy):**
- Static scraper: 3 links found ❌
- Triggers JavaScript scraper ✅
- Finds dropdown links (Advanced Analytics, etc.) ✅
- Scrapes 5+ pages total ✅

**mediamint.com (Static HTML):**
- Static scraper: 20+ links found ✅
- No JavaScript needed ✅
- Fast scraping: 25 seconds ✅

## Troubleshooting

### "Chrome driver not found"
- Install ChromeDriver (see Option A or B above)
- Make sure Chrome browser is installed

### "Session not created: version mismatch"
- ChromeDriver version must match Chrome version
- Update ChromeDriver: https://chromedriver.chromium.org/

### Scraping still slow
- Check firewall/antivirus blocking Chrome
- Close other Chrome instances
- System might be low on resources

### Falls back to static scraper
- This is intentional if JavaScript scraper fails
- You still get results, just fewer pages
- Check console for specific error messages

## Fallback Behavior

The hybrid scraper is fault-tolerant:
1. If Selenium fails → continues with static results
2. If ChromeDriver missing → uses static scraper only
3. If timeout → returns what was scraped so far
4. Tavily search always provides additional context

**Result:** You always get an assessment, even if JavaScript scraping fails!
