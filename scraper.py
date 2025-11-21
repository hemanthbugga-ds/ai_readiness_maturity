"""
Background web scraper for AI maturity assessment
Simplified version focused on gathering company information
Hybrid approach: Uses Selenium for JavaScript-heavy sites
Includes keyword-based industry detection
"""
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time
from typing import Dict, List, Set
import re
import json
import google.generativeai as genai
from selenium_scraper import scrape_with_javascript, detect_javascript_site


# Industry keyword mapping
INDUSTRY_KEYWORDS = {
    'analytics': ['analytics', 'data analytics', 'business intelligence', 'data visualization', 'bi platform', 'analytics platform', 'dashboard', 'domo', 'power bi', 'tableau', 'reporting', 'insights'],
    'consulting': ['consulting', 'consultant', 'professional services', 'advisory', 'implementation', 'implementation services', 'expert'],
    'saas': ['saas', 'software as a service', 'cloud software', 'enterprise software', 'b2b software', 'platform'],
    'financial': ['fintech', 'financial technology', 'banking', 'payments', 'digital wallet', 'blockchain', 'cryptocurrency'],
    'healthcare': ['healthcare', 'medical', 'health tech', 'telemedicine', 'patient care', 'clinical', 'pharmaceutical'],
    'retail': ['ecommerce', 'e-commerce', 'online retail', 'marketplace', 'shopping platform', 'retail technology'],
    'adtech': ['adtech', 'advertising', 'marketing technology', 'digital advertising', 'programmatic', 'media platform', 'fenestra'],
    'industrial': ['manufacturing', 'industrial', 'factory', 'production', 'supply chain', 'logistics'],
    'edtech': ['education', 'edtech', 'learning platform', 'online courses', 'lms', 'educational technology'],
    'real estate': ['real estate', 'property', 'proptech', 'real estate technology', 'property management'],
    'cybersecurity': ['cybersecurity', 'security', 'infosec', 'threat detection', 'network security'],
    'cloud infrastructure': ['cloud infrastructure', 'iaas', 'paas', 'cloud computing', 'hosting', 'devops'],
}


def detect_industry_from_content(html_content: str, text_content: str, url: str) -> str:
    """
    Extract industry from webpage using hybrid approach:
    1. Check meta tags
    2. Keyword matching in content
    3. URL analysis

    Args:
        html_content: Raw HTML
        text_content: Extracted text
        url: Website URL

    Returns:
        Industry keywords (e.g., "data analytics business intelligence")
    """
    try:
        soup = BeautifulSoup(html_content, 'lxml')
        text_lower = text_content.lower()

        # Step 1: Try meta tags first
        meta_description = soup.find('meta', attrs={'name': 'description'})
        meta_keywords = soup.find('meta', attrs={'name': 'keywords'})

        meta_text = ""
        if meta_description and meta_description.get('content'):
            meta_text += meta_description.get('content', '').lower() + " "
        if meta_keywords and meta_keywords.get('content'):
            meta_text += meta_keywords.get('content', '').lower() + " "

        # Step 2: Combine meta + first 2000 chars of content for matching
        search_text = meta_text + text_lower[:2000]

        # Step 3: Score each industry based on keyword matches
        industry_scores = {}
        for industry, keywords in INDUSTRY_KEYWORDS.items():
            score = 0
            for keyword in keywords:
                keyword_lower = keyword.lower()
                # Meta tags get higher weight
                if keyword_lower in meta_text:
                    score += 10
                # Content matches
                count = search_text.count(keyword_lower)
                if count > 0:
                    score += count * 2  # Weight each occurrence

            if score > 0:
                industry_scores[industry] = score

        # Step 4: Return highest scoring industry
        if industry_scores:
            best_industry = max(industry_scores, key=industry_scores.get)
            print(f"  ✓ Industry detected (keyword matching): {best_industry} (score: {industry_scores[best_industry]})")
            return best_industry

        # Step 5: Fallback - URL/domain analysis
        url_lower = url.lower()
        for industry, keywords in INDUSTRY_KEYWORDS.items():
            for keyword in keywords:
                # Check if keyword appears in domain
                if keyword.replace(' ', '') in url_lower.replace('-', '').replace('_', ''):
                    print(f"  ✓ Industry detected (URL pattern): {industry}")
                    return industry

        # Final fallback
        print(f"  ⚠ Could not detect industry, using default 'technology'")
        return "technology"

    except Exception as e:
        print(f"  ⚠ Error detecting industry: {e}")
        return "technology"


def extract_company_name_from_url(url: str) -> str:
    """
    Extract company name from URL domain

    Args:
        url: Website URL

    Returns:
        Company name extracted from domain
    """
    try:
        parsed = urlparse(url)
        domain = parsed.netloc or parsed.path

        # Remove www. prefix
        domain = domain.replace('www.', '')

        # Get domain without TLD (before first dot)
        company_name = domain.split('.')[0]

        # Capitalize first letter
        company_name = company_name.capitalize()

        return company_name
    except Exception as e:
        print(f"  ⚠ Error extracting company name from URL: {e}")
        return "Company"


class CompanyScraper:
    """Scrapes company websites to gather AI-related information"""

    def __init__(self, max_pages: int = 5, timeout: int = 25):
        self.max_pages = max_pages
        self.timeout = timeout
        self.visited_urls: Set[str] = set()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive'
        })

        # Tiered priority keywords for AI maturity assessment
        # Higher tier = more important for understanding AI capabilities
        self.high_priority_keywords = [
            'ai', 'artificial-intelligence', 'machine-learning', 'automation',
            'analytics', 'data', 'technology', 'innovation',
            'solutions', 'products', 'services', 'capabilities'
        ]

        self.medium_priority_keywords = [
            'case-studies', 'portfolio', 'success-stories', 'work',
            'clients', 'partners', 'testimonials', 'reviews'
        ]

        self.low_priority_keywords = [
            'about', 'who-we-are', 'about-us', 'company', 'team', 'offerings'
        ]

        # Pages to deprioritize (culture/HR content less relevant for AI assessment)
        self.low_value_patterns = [
            'vibe', 'culture', 'career', 'job', 'hiring', 'recruit',
            'blog', 'news', 'press', 'media', 'event', 'webinar'
        ]

    def normalize_url(self, url: str) -> str:
        """Normalize URL for comparison (removes www, trailing slashes)"""
        parsed = urlparse(url)
        # Remove www. from domain to avoid duplicates
        netloc = parsed.netloc.replace('www.', '')
        path = parsed.path.rstrip('/')
        return f"{parsed.scheme}://{netloc}{path}"

    def is_valid_url(self, url: str, base_domain: str, debug: bool = False) -> bool:
        """Check if URL is valid for crawling"""
        try:
            parsed = urlparse(url)

            # Normalize URL domain (remove www.) for comparison
            url_domain = parsed.netloc.replace('www.', '')

            if base_domain not in url_domain:
                if debug:
                    print(f"       → Domain mismatch: '{url_domain}' doesn't contain '{base_domain}'")
                return False

            # Skip file downloads
            skip_extensions = [
                '.pdf', '.jpg', '.jpeg', '.png', '.gif', '.svg', '.ico',
                '.zip', '.tar', '.gz', '.rar',
                '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx',
                '.mp4', '.mp3', '.avi', '.mov', '.wav',
                '.css', '.js', '.xml', '.json'
            ]
            for ext in skip_extensions:
                if parsed.path.lower().endswith(ext):
                    if debug:
                        print(f"       → Blocked file extension: {ext}")
                    return False

            # Skip utility pages and low-value content
            # IMPORTANT: Check only the PATH, not the domain (to avoid blocking domains like mediamint.com)
            skip_patterns = [
                '/login', '/signin', '/signup', '/register', '/sign-in', '/sign-up', '/log-in',
                '/auth', '/authentication', '/user/login', '/account/login',
                '/cart', '/checkout', '/payment', '/account', '/my-account',
                '/search', '/filter', '/privacy', '/terms', '/cookie',
                '/wp-admin', '/wp-content', '/feed', '/rss',
                '/career', '/job', '/hiring', '/recruit', '/opening', '/position',
                '/blog', '/news', '/press', '/media', '/event'
            ]
            # Check full URL (path + query) - not domain
            url_path_query = (parsed.path + '?' + parsed.query if parsed.query else parsed.path).lower()

            for pattern in skip_patterns:
                if pattern in url_path_query:
                    if debug:
                        print(f"       → Blocked pattern: '{pattern}' found in path")
                    return False

            # Also check if path STARTS with these patterns (e.g., /login?redirect=...)
            path_lower = parsed.path.lower()
            if any(path_lower.startswith(p) or path_lower == p for p in skip_patterns):
                if debug:
                    print(f"       → Blocked: path starts with blocked pattern")
                return False

            return True
        except:
            return False

    def score_url_priority(self, url: str, link_text: str) -> int:
        """Score URL based on relevance to AI maturity - tiered scoring"""
        url_lower = url.lower()
        text_lower = link_text.lower().strip()
        score = 0

        # High priority keywords (AI, analytics, products, services)
        for keyword in self.high_priority_keywords:
            if keyword in url_lower:
                score += 20  # High weight for URL
            if keyword in text_lower:
                score += 25  # Higher weight for link text

        # Medium priority keywords (case studies, clients, testimonials)
        for keyword in self.medium_priority_keywords:
            if keyword in url_lower:
                score += 12
            if keyword in text_lower:
                score += 15

        # Low priority keywords (about, company, team)
        for keyword in self.low_priority_keywords:
            if keyword in url_lower:
                score += 5  # Low weight
            if keyword in text_lower:
                score += 7

        # Penalize low-value pages (company_vibes, careers, blog, etc.)
        for pattern in self.low_value_patterns:
            if pattern in url_lower or pattern in text_lower:
                score -= 15  # Heavy penalty
                break  # Only apply once

        # Slightly prefer shorter paths, but don't over-penalize
        # Important nested pages (like /analytics/reporting) shouldn't lose too much priority
        path_depth = url_lower.count('/')
        if path_depth > 4:  # Only penalize very deep paths
            score -= (path_depth - 4) * 1  # Reduced penalty from 2 to 1

        return max(score, 1)

    def extract_company_name_from_html(self, soup: BeautifulSoup, domain: str) -> str:
        """
        Extract actual company name from HTML content
        Tries multiple sources: title tag, meta tags, h1, og:site_name
        Falls back to domain-based name if extraction fails
        """
        def text_resembles_domain(text: str, domain: str) -> bool:
            """Check if text resembles the domain name"""
            # Extract domain base (e.g., "fenestra" from "fenestra.io")
            domain_base = domain.split('.')[0].lower()
            text_lower = text.lower().replace(' ', '').replace('-', '').replace('_', '')

            # Check if domain base is in the text (e.g., "fenestra" in "Fenestra")
            return domain_base in text_lower or text_lower in domain_base

        def is_likely_tagline(text: str) -> bool:
            """Check if text looks like a tagline rather than a brand name"""
            text_lower = text.lower()
            tagline_indicators = [
                'discover', 'welcome', 'power of', 'leader in', 'leading',
                'innovative', 'transform', 'revolutionize', 'best',
                'world', 'future', 'excellence', 'solutions for',
                'we are', 'your', 'the ultimate', 'empowering'
            ]
            # If text is long or contains tagline words, likely a tagline
            return len(text) > 40 or any(indicator in text_lower for indicator in tagline_indicators)

        try:
            # Try 1: Open Graph site_name (most reliable for brand names)
            og_site_name = soup.find('meta', property='og:site_name')
            if og_site_name and og_site_name.get('content'):
                name = og_site_name.get('content').strip()
                if name and len(name) < 50:  # Sanity check
                    print(f"  ✓ Company name from og:site_name: '{name}'")
                    return name

            # Try 2: Title tag (smart extraction - prefer part that matches domain)
            title_tag = soup.find('title')
            if title_tag and title_tag.string:
                title = title_tag.string.strip()

                # Common patterns: "Brand Name | Tagline" or "Tagline | Brand Name"
                for separator in ['|', '-', '–', '—', ':']:
                    if separator in title:
                        parts = [p.strip() for p in title.split(separator)]

                        # Check each part to find the one that resembles domain
                        for part in parts:
                            if (part and len(part) < 50 and
                                not part.lower().startswith(('home', 'welcome')) and
                                not is_likely_tagline(part)):

                                # Prefer part that matches domain
                                if text_resembles_domain(part, domain):
                                    print(f"  ✓ Company name from title (matched domain): '{part}'")
                                    return part

                        # If no domain match, use first part that's not a tagline
                        for part in parts:
                            if (part and len(part) < 50 and
                                not part.lower().startswith(('home', 'welcome')) and
                                not is_likely_tagline(part)):
                                print(f"  ✓ Company name from title: '{part}'")
                                return part

                # If no separator, use whole title if short and not tagline-like
                if (len(title) < 50 and
                    not title.lower().startswith(('home', 'welcome')) and
                    not is_likely_tagline(title)):
                    print(f"  ✓ Company name from title: '{title}'")
                    return title

            # Try 3: Application name meta tag
            app_name = soup.find('meta', attrs={'name': 'application-name'})
            if app_name and app_name.get('content'):
                name = app_name.get('content').strip()
                if name and len(name) < 50:
                    print(f"  ✓ Company name from application-name: '{name}'")
                    return name

            # Try 4: First H1 tag (only if it looks like a brand name, not a tagline)
            h1 = soup.find('h1')
            if h1:
                h1_text = h1.get_text(strip=True)
                if (h1_text and len(h1_text) < 50 and
                    not is_likely_tagline(h1_text)):
                    # Only use H1 if it resembles domain or is very short (likely brand)
                    if text_resembles_domain(h1_text, domain) or len(h1_text) < 20:
                        print(f"  ✓ Company name from h1: '{h1_text}'")
                        return h1_text
                    else:
                        print(f"  ⚠ Skipped H1 (doesn't match domain): '{h1_text[:30]}...'")

        except Exception as e:
            print(f"  ⚠ Error extracting company name from HTML: {e}")

        # Fallback: Use domain name after removing blacklisted subdomains
        # Import utility function
        try:
            from utils import extract_parent_domain
            clean_domain = extract_parent_domain(domain)
        except ImportError:
            # Fallback if import fails
            clean_domain = domain.replace('www.', '')

        fallback = clean_domain.split('.')[0].capitalize()
        print(f"  ⚠ Using domain-based fallback name: '{fallback}' (from domain: {clean_domain})")
        return fallback

    def extract_with_llm(self, url: str, gemini_api_key: str) -> Dict:
        """
        Use LLM with URL context to extract company name and industry by scraping the webpage

        Args:
            url: Company website URL
            gemini_api_key: Gemini API key

        Returns:
            Dict with 'company_name', 'search_name', and 'industry' keys
        """
        try:
            print(f"  🤖 Using LLM (Gemini 2.5 Flash) to scrape and extract company info...")

            # Clean URL by removing blacklisted subdomains first
            try:
                from utils import detect_and_remove_subdomain
                cleaned_url, was_cleaned = detect_and_remove_subdomain(url)
                if was_cleaned:
                    print(f"  ℹ️  Cleaned URL for LLM: {cleaned_url}")
                    url = cleaned_url
            except ImportError:
                pass

            # Configure Gemini with 2.5 Flash (has URL context capability)
            genai.configure(api_key=gemini_api_key)
            model = genai.GenerativeModel('gemini-2.5-flash')

            # Create prompt with URL context - LLM will scrape the page
            prompt = f"""You are analyzing a company website to extract accurate company information.

Please visit this URL and analyze the webpage content:
{url}

Your task:
1. Extract the OFFICIAL company name from the webpage
2. Create a SEARCH-OPTIMIZED version by removing corporate suffixes and generic words like "the", "group", "INC", "LTD"
3. Determine the company's industry based on what they actually do (from page content)

CRITICAL RULES for company_name (full official name):
- Use the exact official name as it appears on the website
- Include corporate suffixes if present: Inc., LLC, Ltd, Corporation, Corp, Co., PLC
- Example: "Nexstar Media Group, Inc." (full official name)

CRITICAL RULES for search_name (normalized for search):
- Remove corporate suffixes: Inc., LLC, Ltd, Limited, Corporation, Corp, Co., Company, LP, LLP, PLC, Incorporated, ApS, A/S, GmbH, AG, SA, SAS, BV, NV, AB, SpA, Pty Ltd, Pvt Ltd, Private Limited, the
- Remove generic words: Group, Groups, Holdings, Holding, Ventures, Venture, Partners, Partner, International, Global, Worldwide, Enterprises, Enterprise, Industries, Solutions, Services, Systems, Associates, Advisors, Capital
- Remove punctuation: commas, periods
- Keep only the core brand name
- Example: "Nexstar Media Group, Inc." → "Nexstar Media" (search name)
- Example: "Databeat ApS" → "Databeat" (search name)

CRITICAL RULES for industry:
- Analyze what the company ACTUALLY DOES from page content
- Use ONE word or short phrase (2-3 words max)
- Be specific when possible examples are: "Analytics", "AdTech", "Healthcare", "Manufacturing", "Consulting"
- Default to "Technology" only if truly unclear

Output format (JSON only):
{{
  "company_name": "Official Company Name with Inc., LLC, etc.",
  "search_name": "Core Brand Name Only",
  "industry": "Specific Industry"
}}

Examples:
- Website shows "Nexstar Media Group, Inc." → {{"company_name": "Nexstar Media Group, Inc.", "search_name": "Nexstar Media", "industry": "Media"}}
- Website shows "Tiger Analytics Private Limited" → {{"company_name": "Tiger Analytics Private Limited", "search_name": "Tiger Analytics", "industry": "Analytics"}}
- Website shows "Microsoft Corporation" → {{"company_name": "Microsoft Corporation", "search_name": "Microsoft", "industry": "Technology"}}
- Website shows "Fenestra" (automation platform) → {{"company_name": "Fenestra", "search_name": "Fenestra", "industry": "Analytics"}}
- Website shows "The CW Network, LLC" → {{"company_name": "CW Network, LLC", "search_name": "CW Network", "industry": "Media"}}



Now analyze the webpage and provide ONLY the JSON output:"""

            # Generate response with strict JSON schema
            # Gemini 2.5 Flash will automatically fetch and analyze the URL
            response = model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.1,
                    response_mime_type="application/json"
                )
            )

            # Parse JSON response
            result = json.loads(response.text)

            company_name = result.get('company_name', '').strip()
            search_name = result.get('search_name', '').strip()
            industry = result.get('industry', 'Technology').strip()

            # Validation
            if not company_name or len(company_name) < 2:
                print(f"  ⚠ LLM returned invalid company_name, marking as failed")
                return {'success': False, 'error': 'Invalid company name from LLM'}

            if not search_name or len(search_name) < 2:
                # Fallback: derive search_name from company_name
                from tavily_search import normalize_company_name
                search_name = normalize_company_name(company_name)
                print(f"  ⚠ LLM returned invalid search_name, derived: '{search_name}'")

            if not industry or len(industry) < 2:
                industry = "Technology"
                print(f"  ⚠ LLM returned invalid industry, using fallback: '{industry}'")

            print(f"  ✓ LLM extracted:")
            print(f"    - Company Name: '{company_name}'")
            print(f"    - Search Name: '{search_name}'")
            print(f"    - Industry: '{industry}'")

            return {
                'company_name': company_name,
                'search_name': search_name,
                'industry': industry,
                'success': True
            }

        except json.JSONDecodeError as e:
            print(f"  ❌ LLM JSON parsing error: {str(e)[:100]}")
            return {'success': False, 'error': f'JSON parsing error: {str(e)[:100]}'}
        except Exception as e:
            print(f"  ❌ LLM extraction error: {str(e)[:100]}")
            return {'success': False, 'error': f'LLM error: {str(e)[:100]}'}

    def extract_page_title(self, html: str, url: str, fallback_text: str = '') -> str:
        """
        Extract page title from HTML

        Args:
            html: HTML content
            url: Page URL
            fallback_text: Link text to use as fallback

        Returns:
            Page title
        """
        try:
            soup = BeautifulSoup(html, 'lxml')

            # Try 1: <title> tag
            title_tag = soup.find('title')
            if title_tag and title_tag.string:
                title = title_tag.string.strip()
                # Clean up - remove site name suffix if present
                for separator in ['|', '-', '–', '—', ':']:
                    if separator in title:
                        parts = title.split(separator)
                        # Usually page title is first part, site name is last
                        if len(parts) > 1:
                            title = parts[0].strip()
                            break
                if title and len(title) > 3 and not title.lower().startswith(('home', 'homepage')):
                    return title[:80]  # Limit length

            # Try 2: First h1 tag
            h1 = soup.find('h1')
            if h1:
                h1_text = h1.get_text(strip=True)
                if h1_text and len(h1_text) > 3:
                    return h1_text[:80]

        except Exception as e:
            pass

        # Fallback 1: Use link text
        if fallback_text and len(fallback_text) > 2:
            # Capitalize first letter
            return fallback_text[:80]

        # Fallback 2: Use URL path
        try:
            parsed = urlparse(url)
            path = parsed.path.strip('/')
            if path:
                # Convert URL path to readable title
                # /strategic-solutions/real-time-analytics/ → "Real Time Analytics"
                parts = path.split('/')
                last_part = parts[-1] if parts else path
                title = last_part.replace('-', ' ').replace('_', ' ').title()
                return title[:80]
        except:
            pass

        return 'Page'

    def extract_text_from_html(self, soup: BeautifulSoup) -> str:
        """Extract clean text from HTML"""
        for element in soup(['script', 'style', 'nav', 'footer', 'header', 'aside', 'iframe']):
            element.decompose()

        text = soup.get_text(separator=' ', strip=True)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def scrape_page(self, url: str) -> Dict:
        """Scrape single page"""
        try:
            # Enhanced headers to avoid bot detection
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            }
            response = self.session.get(url, timeout=20, allow_redirects=True, headers=headers)
            response.raise_for_status()

            # Check content type
            content_type = response.headers.get('content-type', '').lower()
            if 'text/html' not in content_type:
                return {
                    'url': url,
                    'text': '',
                    'links': [],
                    'success': False,
                    'error': f'Non-HTML content type: {content_type}'
                }

            soup = BeautifulSoup(response.content, 'lxml')
            text = self.extract_text_from_html(soup)

            # Find links
            links_data = []
            for link in soup.find_all('a', href=True):
                href = link.get('href')
                if href:
                    try:
                        absolute_url = urljoin(url, href)
                        link_text = link.get_text(strip=True)
                        links_data.append({
                            'url': absolute_url,
                            'text': link_text
                        })
                    except:
                        continue  # Skip invalid URLs

            return {
                'url': url,
                'text': text,
                'links': links_data,
                'html': response.content.decode('utf-8', errors='ignore'),
                'success': True
            }

        except requests.exceptions.Timeout:
            return {
                'url': url,
                'text': '',
                'links': [],
                'success': False,
                'error': 'Timeout'
            }
        except requests.exceptions.RequestException as e:
            return {
                'url': url,
                'text': '',
                'links': [],
                'success': False,
                'error': f'Request error: {str(e)[:100]}'
            }
        except Exception as e:
            return {
                'url': url,
                'text': '',
                'links': [],
                'success': False,
                'error': f'Error: {str(e)[:100]}'
            }

    def crawl_website(self, start_url: str, tavily_callback=None, llm_result: Dict = None) -> Dict:
        """
        Crawl website and gather content

        Args:
            start_url: Website URL to scrape
            tavily_callback: Optional callback function for Tavily search
            llm_result: Optional LLM extraction result with company_name, search_name, industry
        """
        start_time = time.time()

        if not start_url.startswith('http'):
            start_url = 'https://' + start_url

        # Extract base domain and normalize (remove www.)
        base_domain = urlparse(start_url).netloc.replace('www.', '')

        results = {
            'company_name': '',
            'base_url': start_url,
            'pages_scraped': [],
            'total_text': '',
            'page_count': 0,
            'success': True
        }

        print(f"\n🌐 Starting web scraping for: {start_url}")

        # If LLM result provided, use it immediately
        if llm_result and llm_result.get('success'):
            results['company_name'] = llm_result.get('company_name', '')
            results['industry'] = llm_result.get('industry', 'Technology')
            results['search_name'] = llm_result.get('search_name', '')
            print(f"  ✓ Using LLM-extracted company info:")
            print(f"    - Company: {results['company_name']}")
            print(f"    - Search Name: {results['search_name']}")
            print(f"    - Industry: {results['industry']}")

        try:
            # Scrape homepage
            print(f"  → Scraping homepage...")
            homepage = self.scrape_page(start_url)

            if not homepage['success']:
                error_msg = homepage.get('error', 'Unknown error')
                print(f"  ❌ Homepage scraping failed: {error_msg}")

                # If we don't have LLM data, this is a complete failure
                if not llm_result or not llm_result.get('success'):
                    results['error'] = f"Failed to scrape: {error_msg}"
                    results['success'] = False
                    return results
                else:
                    # We have LLM data, so mark as partial success
                    results['error'] = f"Scraping failed but have LLM data: {error_msg}"
                    results['success'] = False
                    results['scraping_failed'] = True
                    return results

            print(f"  ✓ Homepage scraped: {len(homepage['text'])} chars, {len(homepage['links'])} links")

            # HTML PARSING FALLBACK: Only if we don't have LLM result
            if not llm_result or not llm_result.get('success'):
                print(f"  🔄 Using HTML parsing fallback (no LLM data)...")

                # Extract company name from HTML content (title, meta tags, etc.)
                domain = urlparse(start_url).netloc.replace('www.', '')

                # Clean domain by removing blacklisted subdomains
                try:
                    from utils import extract_parent_domain
                    clean_domain = extract_parent_domain(domain)
                except ImportError:
                    clean_domain = domain

                if homepage.get('html'):
                    from bs4 import BeautifulSoup
                    soup = BeautifulSoup(homepage['html'], 'lxml')
                    results['company_name'] = self.extract_company_name_from_html(soup, clean_domain)
                else:
                    # Fallback if no HTML available
                    results['company_name'] = clean_domain.split('.')[0].capitalize()
                    print(f"  ⚠ No HTML content, using domain-based name: '{results['company_name']}'")

                # Detect industry from homepage content
                homepage_html = homepage.get('html', '')
                homepage_text = homepage.get('text', '')

                if homepage_html or homepage_text:
                    industry = detect_industry_from_content(homepage_html, homepage_text, start_url)
                    results['industry'] = industry
                    print(f"  ✓ Industry detected from content: {industry}")
                else:
                    results['industry'] = "Technology"
                    print(f"  ⚠ No content for industry detection, using fallback")

                # Normalize company name for search (remove suffixes, etc.)
                from tavily_search import normalize_company_name
                results['search_name'] = normalize_company_name(results['company_name'])
                print(f"  ✓ HTML parsing complete:")
                print(f"    - Company Name: {results['company_name']}")
                print(f"    - Search Name: {results['search_name']}")
                print(f"    - Industry: {results['industry']}")

            # Trigger Tavily callback immediately (parallel with Selenium)
            if tavily_callback and results.get('company_name') and results.get('industry'):
                print(f"  🚀 Triggering Tavily search (parallel with Selenium)...")
                try:
                    tavily_callback(
                        company_name=results.get('search_name', results['company_name']),
                        industry=results['industry'],
                        base_url=start_url
                    )
                except Exception as e:
                    print(f"  ⚠ Tavily callback error: {str(e)[:100]}")

            # NOW run Selenium (in parallel with Tavily)
            print(f"  🔄 Using Selenium to render JavaScript and discover links...")
            selenium_result = scrape_with_javascript(start_url, timeout=25)

            if selenium_result['success']:
                # Replace links with Selenium-extracted links (from rendered page)
                homepage['links'] = selenium_result['links']
                # Update text if Selenium got more content
                if len(selenium_result['text']) > len(homepage['text']):
                    homepage['text'] = selenium_result['text']
                print(f"  ✓ Selenium found {len(homepage['links'])} links from rendered page")
            else:
                print(f"  ⚠ Selenium failed, using static links: {selenium_result.get('error', 'Unknown')[:50]}")

            # Store homepage
            self.visited_urls.add(self.normalize_url(start_url))
            results['pages_scraped'].append({
                'url': start_url,
                'title': 'Homepage',
                'text_length': len(homepage['text'])
            })
            results['total_text'] += homepage['text'] + '\n\n'
            results['page_count'] = 1

            # Score and sort links
            scored_links = []
            for link_data in homepage['links']:
                link_url = link_data['url']
                normalized = self.normalize_url(link_url)

                if normalized in self.visited_urls:
                    continue
                if not self.is_valid_url(link_url, base_domain):
                    continue

                score = self.score_url_priority(link_url, link_data['text'])
                # Accept ALL valid internal links, even if score is 0
                scored_links.append((score, link_url, link_data['text']))

            # Crawl priority pages
            scored_links.sort(reverse=True, key=lambda x: x[0])
            priority_links = scored_links[:self.max_pages - 1]

            print(f"  → Found {len(scored_links)} valid links, crawling top {len(priority_links)}...")

            # Debug: Show top 15 scored links
            print(f"\n  📊 Top 15 Link Scores:")
            for idx, (score, url, text) in enumerate(scored_links[:15], 1):
                # Extract just the path for cleaner display
                path = urlparse(url).path if urlparse(url).path else '/'
                text_preview = text[:30] if text else '(no text)'
                print(f"    {idx}. Score={score:3d} | {path:40s} | {text_preview}")

            # Reset timeout for additional page crawling (don't count Selenium time)
            crawl_start_time = time.time()
            crawl_timeout = 35  # 35 seconds for crawling additional pages (increased for thorough scraping)

            for idx, (score, url, link_text) in enumerate(priority_links, 1):
                if time.time() - crawl_start_time > crawl_timeout:
                    print(f"  ⏱ Crawl timeout reached after {idx-1} additional pages")
                    break

                normalized = self.normalize_url(url)
                if normalized in self.visited_urls:
                    continue

                page = self.scrape_page(url)

                if page['success']:
                    self.visited_urls.add(normalized)
                    # Extract proper title from page HTML
                    title = self.extract_page_title(
                        html=page.get('html', ''),
                        url=url,
                        fallback_text=link_text
                    )
                    text_length = len(page['text'])
                    results['pages_scraped'].append({
                        'url': url,
                        'title': title,
                        'text_length': text_length
                    })
                    results['total_text'] += f"\n\n=== {title} ===\n\n{page['text']}"
                    results['page_count'] += 1
                    print(f"    [{idx}/{len(priority_links)}] ✓ {title[:40]} ({text_length:,} chars)")
                else:
                    print(f"    [{idx}/{len(priority_links)}] ✗ Failed: {page.get('error', 'Unknown')[:50]}")

                time.sleep(0.1)

        except KeyboardInterrupt:
            print(f"  ⚠ Scraping interrupted by user")
            results['error'] = "Interrupted by user"
            results['success'] = False
        except Exception as e:
            print(f"  ❌ Scraping error: {str(e)[:100]}")
            results['error'] = str(e)[:200]
            results['success'] = False

        elapsed = time.time() - start_time
        results['elapsed_time'] = elapsed

        # Add scraping method info
        scraping_method = "static"
        if 'use_selenium' in locals() and use_selenium:
            scraping_method = "hybrid (JavaScript + static)"

        print(f"  ✓ Scraping complete: {results['page_count']} pages in {elapsed:.1f}s ({scraping_method})")
        print(f"  📄 Total content for LLM: {len(results['total_text']):,} characters")

        # Show per-page breakdown
        if results.get('pages_scraped'):
            avg_chars = len(results['total_text']) // results['page_count']
            print(f"  📊 Average per page: {avg_chars:,} chars")
            print(f"  💰 Estimated tokens: ~{len(results['total_text']) // 4:,} tokens (at 4 chars/token)\n")

        return results


def scrape_company_website(url: str, max_pages: int = 5, tavily_callback=None, llm_result: Dict = None) -> Dict:
    """
    Main scraping function

    Args:
        url: Website URL to scrape
        max_pages: Maximum number of pages to scrape
        tavily_callback: Optional callback for Tavily search
        llm_result: Optional LLM extraction result with company_name, search_name, industry
    """
    scraper = CompanyScraper(max_pages=max_pages)
    return scraper.crawl_website(url, tavily_callback=tavily_callback, llm_result=llm_result)
