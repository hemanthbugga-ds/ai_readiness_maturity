"""
Fast JavaScript-aware scraper using Selenium
Optimized for speed with strict timeouts and headless mode
"""
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from typing import List, Dict, Set
import time


class FastJavaScriptScraper:
    """
    Fast JavaScript-aware scraper with aggressive timeouts
    Only used for link discovery on homepage
    """

    def __init__(self, timeout: int = 15):
        """
        Initialize with strict timeout

        Args:
            timeout: Max seconds to wait for page load (default: 15s)
        """
        self.timeout = timeout
        self.driver = None

    def _setup_driver(self):
        """Setup headless Chrome with optimizations"""
        import os

        options = Options()
        options.add_argument('--headless=new')  # Updated headless mode
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-images')  # Don't load images
        options.add_argument('--disable-javascript-harmony')
        options.add_argument('--blink-settings=imagesEnabled=false')  # Skip images
        options.add_argument('--disable-notifications')
        options.add_argument('--disable-popup-blocking')
        options.add_argument('--disable-infobars')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--disable-software-rasterizer')
        options.add_argument('--disable-setuid-sandbox')

        # Set page load timeout
        options.page_load_strategy = 'eager'  # Don't wait for all resources

        # Check if running on Streamlit Cloud (Linux environment)
        is_streamlit_cloud = os.path.exists('/usr/bin/chromium') or os.path.exists('/usr/bin/chromium-browser')

        try:
            if is_streamlit_cloud:
                # Streamlit Cloud uses chromium from packages.txt
                print(f"  🔍 Detected Streamlit Cloud environment")

                # Set chromium binary location
                if os.path.exists('/usr/bin/chromium'):
                    options.binary_location = '/usr/bin/chromium'
                    print(f"  ✓ Found chromium at /usr/bin/chromium")
                elif os.path.exists('/usr/bin/chromium-browser'):
                    options.binary_location = '/usr/bin/chromium-browser'
                    print(f"  ✓ Found chromium at /usr/bin/chromium-browser")
                else:
                    print(f"  ⚠ Warning: Chromium binary not found at expected locations")
                    print(f"     - /usr/bin/chromium: {os.path.exists('/usr/bin/chromium')}")
                    print(f"     - /usr/bin/chromium-browser: {os.path.exists('/usr/bin/chromium-browser')}")

                # Check if chromedriver exists
                if not os.path.exists('/usr/bin/chromedriver'):
                    print(f"  ⚠ Warning: ChromeDriver not found at /usr/bin/chromedriver")
                    print(f"  ℹ️  Make sure packages.txt contains: chromium, chromium-driver")
                    return False
                else:
                    print(f"  ✓ Found chromedriver at /usr/bin/chromedriver")

                # Use system chromedriver from packages.txt
                service = Service('/usr/bin/chromedriver')
                self.driver = webdriver.Chrome(service=service, options=options)
                print(f"  ✓ Successfully initialized Streamlit Cloud Chromium + ChromeDriver")
            else:
                # Local environment - try webdriver-manager first
                try:
                    from webdriver_manager.chrome import ChromeDriverManager
                    service = Service(ChromeDriverManager().install())
                    self.driver = webdriver.Chrome(service=service, options=options)
                    print(f"  ✓ Using ChromeDriver via webdriver-manager")
                except ImportError:
                    # Fallback to system ChromeDriver
                    self.driver = webdriver.Chrome(options=options)
                    print(f"  ✓ Using system ChromeDriver")

            self.driver.set_page_load_timeout(self.timeout)
            self.driver.set_script_timeout(self.timeout)
            return True
        except WebDriverException as e:
            error_msg = str(e)
            print(f"  ❌ Chrome driver setup failed: {error_msg[:200]}")
            if is_streamlit_cloud:
                print(f"  ℹ️  Streamlit Cloud troubleshooting:")
                print(f"     - Verify packages.txt contains: chromium, chromium-driver")
                print(f"     - Check Streamlit Cloud logs for system package installation errors")
                print(f"     - This is expected behavior - system will fall back to static scraping")
            else:
                print(f"  ℹ️  Run: python install_chromedriver.py")
                print(f"  ℹ️  Or install manually: https://chromedriver.chromium.org/")
            return False
        except Exception as e:
            print(f"  ❌ Unexpected error during driver setup: {type(e).__name__}: {str(e)[:150]}")
            print(f"  ℹ️  This is acceptable - system will fall back to static scraping")
            return False

    def extract_links_from_homepage(self, url: str) -> Dict:
        """
        Extract all links from homepage after JavaScript renders

        Args:
            url: Homepage URL

        Returns:
            Dict with links and homepage text
        """
        if not url.startswith('http'):
            url = 'https://' + url

        print(f"  🌐 Using JavaScript scraper for: {url}")
        start_time = time.time()

        try:
            # Setup driver
            if not self._setup_driver():
                return {
                    'success': False,
                    'error': 'Chrome driver not available',
                    'links': [],
                    'text': ''
                }

            # Load page
            print(f"  → Loading page with JavaScript...")
            try:
                self.driver.get(url)
            except TimeoutException:
                print(f"  ⚠ Page load timeout (continuing anyway)")

            # Wait briefly for dynamic content (2 seconds for JS to load)
            time.sleep(2)

            # Get page source after JavaScript execution
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'lxml')

            # Extract text
            for element in soup(['script', 'style', 'nav', 'footer', 'header', 'aside', 'iframe']):
                element.decompose()

            import re
            text = soup.get_text(separator=' ', strip=True)
            text = re.sub(r'\s+', ' ', text)

            # Extract only VISIBLE links (not hidden in DOM)
            links_data = []
            seen_urls = set()

            print(f"  → Extracting VISIBLE links from rendered page")

            # Use Selenium to find only displayed links
            try:
                all_links = self.driver.find_elements(By.TAG_NAME, 'a')
                visible_count = 0

                # IMPORTANT: Limit link checking to prevent hanging
                # is_displayed() is VERY slow, so we limit to first 200 links
                max_links_to_check = min(200, len(all_links))
                print(f"  → Checking visibility for {max_links_to_check} links (out of {len(all_links)} total)")

                # Add timeout for link extraction (10 seconds max)
                link_extraction_start = time.time()
                LINK_EXTRACTION_TIMEOUT = 10  # seconds

                for idx, link_element in enumerate(all_links[:max_links_to_check]):
                    try:
                        # Check timeout to prevent hanging
                        if time.time() - link_extraction_start > LINK_EXTRACTION_TIMEOUT:
                            print(f"  ⏱ Link extraction timeout after {visible_count} links - continuing")
                            break

                        # Check if element is displayed (visible on page)
                        # This is slow, so we have timeout protection above
                        if not link_element.is_displayed():
                            continue

                        href = link_element.get_attribute('href')
                        if not href:
                            continue

                        absolute_url = urljoin(url, href)
                        normalized = absolute_url.rstrip('/')

                        if normalized not in seen_urls:
                            link_text = link_element.text.strip()
                            links_data.append({
                                'url': absolute_url,
                                'text': link_text
                            })
                            seen_urls.add(normalized)
                            visible_count += 1

                    except Exception as e:
                        # Link might be stale or inaccessible
                        continue

                print(f"  ✓ Found {visible_count} visible links (checked {idx+1}/{max_links_to_check} links)")

            except Exception as e:
                print(f"  ⚠ Error extracting visible links: {str(e)[:50]}")
                # Fallback to BeautifulSoup if Selenium fails
                print(f"  → Falling back to BeautifulSoup extraction")
                for link in soup.find_all('a', href=True):
                    href = link.get('href')
                    if href:
                        try:
                            absolute_url = urljoin(url, href)
                            normalized = absolute_url.rstrip('/')

                            if normalized not in seen_urls:
                                link_text = link.get_text(strip=True)
                                links_data.append({
                                    'url': absolute_url,
                                    'text': link_text
                                })
                                seen_urls.add(normalized)
                        except:
                            continue

            elapsed = time.time() - start_time
            print(f"  ✓ JavaScript scraper found {len(links_data)} links in {elapsed:.1f}s")

            return {
                'success': True,
                'links': links_data,
                'text': text.strip(),
                'method': 'selenium'
            }

        except TimeoutException:
            elapsed = time.time() - start_time
            print(f"  ⏱ Timeout after {elapsed:.1f}s")
            return {
                'success': False,
                'error': 'Timeout',
                'links': [],
                'text': ''
            }

        except Exception as e:
            elapsed = time.time() - start_time
            print(f"  ❌ Error after {elapsed:.1f}s: {str(e)[:100]}")
            return {
                'success': False,
                'error': str(e)[:200],
                'links': [],
                'text': ''
            }

        finally:
            # Always close driver
            if self.driver:
                try:
                    self.driver.quit()
                except:
                    pass

    def __del__(self):
        """Cleanup driver on deletion"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass


def detect_javascript_site(static_links: List[Dict], homepage_text: str) -> bool:
    """
    Detect if site likely needs JavaScript scraping

    Args:
        static_links: Links found by static scraper
        homepage_text: Text content from homepage

    Returns:
        True if JavaScript scraper should be used
    """
    # If we found very few links (< 5), likely JavaScript-heavy
    if len(static_links) < 5:
        return True

    # If homepage has substantial text but few links, might be SPA
    if len(homepage_text) > 500 and len(static_links) < 10:
        return True

    return False


def scrape_with_javascript(url: str, timeout: int = 15) -> Dict:
    """
    Main function to scrape JavaScript-heavy site

    Args:
        url: Website URL
        timeout: Max seconds for page load

    Returns:
        Dict with homepage text and links
    """
    scraper = FastJavaScriptScraper(timeout=timeout)
    return scraper.extract_links_from_homepage(url)
