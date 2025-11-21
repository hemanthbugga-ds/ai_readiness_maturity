"""
Hybrid Scraper - Intelligently chooses between static and JavaScript scraping
Optimized for speed while handling JavaScript-heavy sites
"""
from typing import Dict, List
from scraper import CompanyScraper
from selenium_scraper import scrape_with_javascript, detect_javascript_site


def scrape_company_website_hybrid(url: str, max_pages: int = 5) -> Dict:
    """
    Hybrid scraping: Try static first, fall back to JavaScript if needed

    Strategy:
    1. Try fast static scraper on homepage
    2. If < 5 links found, use JavaScript scraper for link discovery
    3. Use static scraper for remaining pages (fast)

    Args:
        url: Website URL
        max_pages: Max pages to scrape (default: 5)

    Returns:
        Dict with company info and scraped content
    """
    if not url.startswith('http'):
        url = 'https://' + url

    from urllib.parse import urlparse
    import time

    start_time = time.time()
    base_domain = urlparse(url).netloc.replace('www.', '')

    print(f"\n🌐 Starting hybrid web scraping for: {url}")

    # STEP 1: Try static scraper first (fast)
    print(f"  → Attempting static HTML scraping...")
    static_scraper = CompanyScraper(max_pages=max_pages)
    homepage = static_scraper.scrape_page(url)

    if not homepage['success']:
        print(f"  ❌ Static scraper failed: {homepage.get('error', 'Unknown error')}")
        return {
            'company_name': extract_company_name_from_url(url),
            'base_url': url,
            'pages_scraped': [],
            'total_text': '',
            'page_count': 0,
            'success': False,
            'error': homepage.get('error', 'Failed to scrape')
        }

    static_links = homepage['links']
    homepage_text = homepage['text']

    print(f"  ✓ Static scraper found {len(static_links)} links on homepage")

    # STEP 2: Detect if JavaScript scraping is needed
    needs_javascript = detect_javascript_site(static_links, homepage_text)

    links_to_crawl = static_links
    javascript_used = False

    if needs_javascript:
        print(f"  🔍 Detected JavaScript-heavy site (few links found)")
        print(f"  → Activating JavaScript scraper...")

        try:
            js_result = scrape_with_javascript(url, timeout=15)

            if js_result['success']:
                js_links = js_result['links']
                js_text = js_result.get('text', '')

                print(f"  ✓ JavaScript scraper found {len(js_links)} links")

                # Use JavaScript results if they found more links
                if len(js_links) > len(static_links):
                    links_to_crawl = js_links
                    homepage_text = js_text if js_text else homepage_text
                    javascript_used = True
                else:
                    print(f"  ℹ️  Static scraper had sufficient links, using those")
            else:
                error_msg = js_result.get('error', 'Unknown')
                print(f"  ⚠ JavaScript scraper failed: {error_msg}")
                print(f"  → Continuing with static scraper results")

                # Check if ChromeDriver is missing
                if 'Chrome driver not available' in error_msg:
                    print(f"\n  ⚠️  WARNING: ChromeDriver not installed!")
                    print(f"  📝 To enable JavaScript scraping:")
                    print(f"     1. Install: pip install selenium")
                    print(f"     2. Install ChromeDriver: see SETUP_SELENIUM.md")
                    print(f"     3. Or use: pip install webdriver-manager\n")

        except Exception as e:
            print(f"  ⚠ JavaScript scraper error: {str(e)[:100]}")
            print(f"  → Continuing with static scraper results")

            # Check for common Selenium errors
            if 'selenium' in str(e).lower() or 'chrome' in str(e).lower():
                print(f"\n  ⚠️  WARNING: Selenium/ChromeDriver issue detected!")
                print(f"  📝 See SETUP_SELENIUM.md for installation instructions\n")

    else:
        print(f"  ✓ Site appears to be static HTML (sufficient links found)")

    # STEP 3: Build results
    from scraper import extract_company_name_from_url

    results = {
        'company_name': extract_company_name_from_url(url),
        'base_url': url,
        'pages_scraped': [],
        'total_text': '',
        'page_count': 0,
        'success': True,
        'javascript_used': javascript_used
    }

    # Add homepage
    static_scraper.visited_urls.add(static_scraper.normalize_url(url))
    results['pages_scraped'].append({
        'url': url,
        'title': 'Homepage',
        'text_length': len(homepage_text)
    })
    results['total_text'] += homepage_text + '\n\n'
    results['page_count'] = 1

    # STEP 4: Score and filter links
    print(f"\n  📋 DEBUG: All {len(links_to_crawl)} links found by Selenium:")
    print(f"  Base domain for validation: '{base_domain}'")
    print(f"  " + "="*80)

    scored_links = []
    for idx, link_data in enumerate(links_to_crawl, 1):
        link_url = link_data['url']
        link_text = link_data.get('text', '')[:40]
        normalized = static_scraper.normalize_url(link_url)

        # Debug: Print each link
        print(f"  [{idx:2d}] {link_url}")
        print(f"       Text: '{link_text}'")

        # Check why link is rejected
        if normalized in static_scraper.visited_urls:
            print(f"       ❌ REJECTED: Already visited")
            continue

        if not static_scraper.is_valid_url(link_url, base_domain, debug=True):
            print(f"       ❌ REJECTED")
            continue

        score = static_scraper.score_url_priority(link_url, link_data.get('text', ''))
        print(f"       ✅ VALID: Score = {score}")
        scored_links.append((score, link_url, link_data.get('text', '')))

    # Sort by priority
    scored_links.sort(reverse=True, key=lambda x: x[0])
    priority_links = scored_links[:max_pages - 1]

    print(f"  → Found {len(scored_links)} valid links, crawling top {len(priority_links)}...")

    # STEP 5: Crawl priority pages with STATIC scraper (fast)
    for idx, (score, link_url, link_text) in enumerate(priority_links, 1):
        if time.time() - start_time > 25:  # Global timeout
            print(f"  ⏱ Timeout reached after {idx-1} additional pages")
            break

        normalized = static_scraper.normalize_url(link_url)
        if normalized in static_scraper.visited_urls:
            continue

        # Use static scraper for speed
        page = static_scraper.scrape_page(link_url)

        if page['success']:
            static_scraper.visited_urls.add(normalized)
            title = link_text[:50] if link_text else 'Page'
            results['pages_scraped'].append({
                'url': link_url,
                'title': title,
                'text_length': len(page['text'])
            })
            results['total_text'] += f"\n\n=== {title} ===\n\n{page['text']}"
            results['page_count'] += 1
            print(f"    [{idx}/{len(priority_links)}] ✓ {title[:40]}")
        else:
            print(f"    [{idx}/{len(priority_links)}] ✗ Failed: {page.get('error', 'Unknown')[:50]}")

        time.sleep(0.1)

    elapsed = time.time() - start_time
    results['elapsed_time'] = elapsed

    method = "hybrid (JavaScript + static)" if javascript_used else "static HTML"
    print(f"  ✓ Scraping complete: {results['page_count']} pages in {elapsed:.1f}s ({method})")
    print(f"  Total content: {len(results['total_text'])} characters\n")

    return results


def extract_company_name_from_url(url: str) -> str:
    """Extract company name from URL domain"""
    from urllib.parse import urlparse
    try:
        parsed = urlparse(url)
        domain = parsed.netloc or parsed.path
        domain = domain.replace('www.', '')
        company_name = domain.split('.')[0]
        return company_name.capitalize()
    except Exception as e:
        return "Company"
