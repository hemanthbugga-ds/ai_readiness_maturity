"""
Helper script to install ChromeDriver automatically using webdriver-manager
Run this after installing requirements.txt to enable JavaScript scraping
"""
import sys

def install_chromedriver():
    """Install ChromeDriver using webdriver-manager"""
    print("🔧 Installing ChromeDriver for JavaScript scraping...\n")

    # Step 1: Install webdriver-manager
    print("Step 1: Installing webdriver-manager...")
    import subprocess
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "webdriver-manager"])
        print("✅ webdriver-manager installed\n")
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install webdriver-manager: {e}")
        return False

    # Step 2: Download ChromeDriver
    print("Step 2: Downloading ChromeDriver...")
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.service import Service
        from webdriver_manager.chrome import ChromeDriverManager

        # This will download ChromeDriver if not present
        service = Service(ChromeDriverManager().install())
        print("✅ ChromeDriver downloaded and installed\n")

        # Step 3: Test it
        print("Step 3: Testing ChromeDriver...")
        driver = webdriver.Chrome(service=service)
        driver.quit()
        print("✅ ChromeDriver test successful!\n")

        print("=" * 60)
        print("✅ SUCCESS! JavaScript scraping is now enabled.")
        print("=" * 60)
        print("\nYou can now run the app with:")
        print("  streamlit run app.py")
        print("\nJavaScript-heavy sites like databeat.io will now be scraped fully.")
        return True

    except Exception as e:
        print(f"❌ Error: {e}\n")
        print("=" * 60)
        print("ALTERNATIVE SETUP:")
        print("=" * 60)
        print("1. Check your Chrome browser version: chrome://version/")
        print("2. Download matching ChromeDriver: https://chromedriver.chromium.org/")
        print("3. Add ChromeDriver to your system PATH")
        print("\nSee SETUP_SELENIUM.md for detailed instructions.")
        return False


def update_selenium_scraper():
    """Update selenium_scraper.py to use webdriver-manager"""
    print("\n🔧 Updating selenium_scraper.py to use webdriver-manager...\n")

    file_path = "selenium_scraper.py"

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Check if already using webdriver-manager
        if 'webdriver_manager' in content:
            print("✅ selenium_scraper.py already uses webdriver-manager\n")
            return True

        # Add import
        if 'from selenium.webdriver.chrome.service import Service' in content:
            content = content.replace(
                'from selenium.webdriver.chrome.service import Service',
                'from selenium.webdriver.chrome.service import Service\nfrom webdriver_manager.chrome import ChromeDriverManager'
            )

        # Update driver initialization
        old_code = "            self.driver = webdriver.Chrome(options=options)"
        new_code = "            service = Service(ChromeDriverManager().install())\n            self.driver = webdriver.Chrome(service=service, options=options)"

        if old_code in content:
            content = content.replace(old_code, new_code)

            # Save updated file
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)

            print("✅ selenium_scraper.py updated successfully\n")
            return True
        else:
            print("⚠️  Could not find code to update in selenium_scraper.py")
            print("    Please manually add webdriver-manager support\n")
            return False

    except FileNotFoundError:
        print(f"❌ {file_path} not found")
        return False
    except Exception as e:
        print(f"❌ Error updating file: {e}")
        return False


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  ChromeDriver Installation for AI Maturity Assessment")
    print("=" * 60 + "\n")

    # Install ChromeDriver
    success = install_chromedriver()

    if success:
        # Update selenium_scraper.py
        update_selenium_scraper()

        print("\n" + "=" * 60)
        print("  Installation Complete!")
        print("=" * 60)
        print("\n✅ JavaScript scraping is ready to use")
        print("\nNext steps:")
        print("  1. Run: streamlit run app.py")
        print("  2. Test with: https://databeat.io/")
        print("  3. Verify it scrapes more than 3 pages\n")
    else:
        print("\n" + "=" * 60)
        print("  Installation Failed")
        print("=" * 60)
        print("\nPlease follow manual installation in SETUP_SELENIUM.md\n")
