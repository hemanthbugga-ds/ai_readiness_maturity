"""
Tavily search integration for additional company information
"""
from tavily import TavilyClient
from typing import List, Dict
import re


def normalize_company_name(company_name: str) -> str:
    """
    Normalize company name for search by removing corporate suffixes, generic words, and punctuation

    Args:
        company_name: Original company name (e.g., "Nexstar Media Group, Inc.")

    Returns:
        Normalized name (e.g., "Nexstar Media")

    Examples:
        "Nexstar Media Group, Inc." → "Nexstar Media"
        "Microsoft Corporation" → "Microsoft"
        "Apple Inc." → "Apple"
        "Accenture PLC" → "Accenture"
        "Tiger Analytics Group" → "Tiger Analytics"
        "DataBeat Holdings" → "DataBeat"
        "Databeat ApS" → "Databeat"
        "SAP AG" → "SAP"
    """
    # Step 1: Remove corporate suffixes (with and without punctuation)
    # Includes both US and international corporate suffixes
    suffixes = [
        # US/UK suffixes
        r',\s*Inc\.?$', r',\s*LLC\.?$', r',\s*Ltd\.?$', r',\s*Limited$',
        r',\s*Corporation$', r',\s*Corp\.?$', r',\s*Company$', r',\s*Co\.?$',
        r',\s*LP$', r',\s*LLP$', r',\s*PLC$', r',\s*Plc$',
        r'\s+Inc\.?$', r'\s+LLC\.?$', r'\s+Ltd\.?$', r'\s+Limited$',
        r'\s+Corporation$', r'\s+Corp\.?$', r'\s+Company$', r'\s+Co\.?$',
        r'\s+LP$', r'\s+LLP$', r'\s+PLC$', r'\s+Plc$',
        r'\s+Incorporated$', r',\s*Incorporated$',
        # International suffixes
        r',\s*ApS$', r'\s+ApS$',  # Danish
        r',\s*A/S$', r'\s+A/S$',  # Danish/Norwegian
        r',\s*GmbH$', r'\s+GmbH$',  # German
        r',\s*AG$', r'\s+AG$',  # German/Swiss
        r',\s*SA$', r'\s+SA$',  # French/Spanish/Portuguese
        r',\s*SAS$', r'\s+SAS$',  # French
        r',\s*BV$', r'\s+BV$',  # Dutch
        r',\s*NV$', r'\s+NV$',  # Dutch/Belgian
        r',\s*AB$', r'\s+AB$',  # Swedish
        r',\s*SpA$', r'\s+SpA$',  # Italian
        r',\s*Pty\.?\s+Ltd\.?$', r'\s+Pty\.?\s+Ltd\.?$',  # Australian
        r',\s*Pvt\.?\s+Ltd\.?$', r'\s+Pvt\.?\s+Ltd\.?$',  # Indian
        r',\s*Private\s+Limited$', r'\s+Private\s+Limited$'  # Indian/UK
    ]

    normalized = company_name
    for suffix_pattern in suffixes:
        normalized = re.sub(suffix_pattern, '', normalized, flags=re.IGNORECASE)

    # Step 2: Remove generic corporate words (at the end of the name)
    # These are common but add no search value
    generic_words = [
        r'\s+Group$', r'\s+Groups$', r'\s+Holdings$', r'\s+Holding$',
        r'\s+Ventures$', r'\s+Venture$', r'\s+Partners$', r'\s+Partner$',
        r'\s+International$', r'\s+Global$', r'\s+Worldwide$',
        r'\s+Enterprises$', r'\s+Enterprise$', r'\s+Industries$',
        r'\s+Solutions$', r'\s+Services$', r'\s+Systems$',
        r'\s+Associates$', r'\s+Advisors$', r'\s+Capital$'
    ]

    for generic_pattern in generic_words:
        normalized = re.sub(generic_pattern, '', normalized, flags=re.IGNORECASE)

    # Step 3: Remove extra punctuation
    normalized = normalized.replace(',', '').replace('.', '')

    # Step 4: Clean up extra whitespace
    normalized = ' '.join(normalized.split())

    return normalized.strip()


def count_ai_ml_keywords(text: str) -> int:
    """
    Count AI/ML related keywords in text

    Args:
        text: Article content to analyze

    Returns:
        Count of AI/ML keyword occurrences
    """
    ai_ml_keywords = [
        r'\bAI\b', r'\bML\b', r'\bAI/ML\b', r'\bAI ML\b',
        r'\bmachine learning\b', r'\bdata science\b',
        r'\bartificial intelligence\b',
        r'\bdeep learning\b', r'\bneural network\b',
        r'\bagentic\b', r'\bgenerative\b', r'\bLLM\b', r'\bLLMs\b',
        r'\blanguage model\b', r'\blarge language model\b',
        r'\bcomputer vision\b', r'\bnatural language\b', r'\bNLP\b',
        r'\bautomation\b', r'\bpredictive\b', r'\banalytics\b',
        r'\btransformer\b', r'\bGPT\b', r'\bChatGPT\b'
    ]

    text_lower = text.lower()
    total_count = 0

    for keyword_pattern in ai_ml_keywords:
        matches = re.findall(keyword_pattern, text_lower, re.IGNORECASE)
        total_count += len(matches)

    return total_count


def search_company_info(company_name: str, tavily_api_key: str, domain: str = "", industry: str = "", exclude_url: str = "") -> tuple[str, List[Dict]]:
    """
    Search for company AI information using Tavily with domain and industry context

    Automatically normalizes company name by removing corporate suffixes (Inc., LLC, etc.)
    and punctuation for better search results. Original name preserved for display.

    When > 7 sources found, filters by AI/ML keyword relevance.

    Args:
        company_name: Company name to search for (e.g., "Nexstar Media Group, Inc.")
        tavily_api_key: Tavily API key
        domain: Company domain (e.g., "fenestra.io") for filtering
        industry: Industry keywords (e.g., "adtech advertising") for better search
        exclude_url: User's website URL to exclude from results

    Returns:
        Tuple of (combined_text, source_list)
        where source_list is [{'url': str, 'title': str, 'mention_count': int, 'ai_ml_count': int, ...}, ...]
    """
    if not tavily_api_key:
        print("  ⚠ No Tavily API key - skipping external search")
        return "", []

    try:
        from urllib.parse import urlparse

        client = TavilyClient(api_key=tavily_api_key)

        # Store original company name for display purposes
        display_name = company_name

        # STEP 1: Normalize company name for search (remove corporate suffixes & punctuation)
        search_name = normalize_company_name(company_name)
        print(f"  📝 Normalized for search: '{company_name}' → '{search_name}'")

        # STEP 2: Remove "The" prefix if present
        if search_name.lower().startswith('the '):
            search_name = search_name[4:].strip()
            print(f"  ℹ️  Removed 'The' prefix: '{search_name}'")

        # STEP 3: Build search term using normalized name
        search_term = search_name

        # For matching: create variations without special chars
        normalized_company = re.sub(r'[^a-zA-Z0-9]', '', search_name).lower()

        industry_part = f" {industry}" if industry else ""

        # Search queries - balanced between specificity and breadth
        # Primary queries (always run):
        # Query 1: Agentic + Generative AI (specific AI capabilities)
        # Query 2: AI/ML/Data Science (broader technical terms)
        # Fallback query (only if < 3 sources found):
        # Query 3: Latest news (catches recent announcements and press releases)
        primary_queries = [
            f"{search_term} {industry} agentic generative ai",
            f"{search_term} {industry} AI ML data science"
        ]
        fallback_query = f"company {search_term} news"

        all_content = []
        all_sources = []
        seen_urls = set()  # Track unique URLs
        all_raw_results = []  # Store ALL raw Tavily results for potential re-filtering

        # Parse and normalize the exclude URL
        exclude_domain = ""
        if exclude_url:
            try:
                parsed_exclude = urlparse(exclude_url)
                exclude_domain = parsed_exclude.netloc.replace('www.', '').lower()
                print(f"  Excluding URLs from: {exclude_domain}")
            except:
                pass

        print(f"\n🔍 Searching external sources about {company_name}...")

        # STEP 1: Run primary queries first (AI/ML focused)
        for idx, query in enumerate(primary_queries, 1):
            print(f"  Query {idx}: {query}")

            try:
                # Build exclude domains list
                exclude_domains_list = [
                    "facebook.com", "twitter.com", "x.com",
                    "instagram.com", "linkedin.com", "youtube.com",
                    "reddit.com", "medium.com", "scribd.com", "keka.com",
                    "indeed.com", "naukri.com", "instahyre.com", "shine.com",
                    "stackoverflow.com", "sciencedirect.com",
                    "ambitionbox.com", "glassdoor.com", "fyilevels.com", "6figr.com", "blind.com",
                    "bold.pro", "cbinsights.com"
                ]

                # Add user's domain to exclusion list (with normalized version)
                if exclude_domain:
                    exclude_domains_list.append(exclude_domain)
                    # Also exclude domain without TLD in case of variations
                    domain_base = exclude_domain.split('.')[0] if '.' in exclude_domain else exclude_domain
                    if domain_base and domain_base != exclude_domain:
                        exclude_domains_list.append(f"{domain_base}.com")

                results = client.search(
                    query=query,
                    max_results=10,
                    search_depth="advanced",
                    exclude_domains=exclude_domains_list
                )

                # Store raw results for potential re-filtering with no-space fallback
                if 'results' in results:
                    all_raw_results.extend(results['results'])

                # Process results with strict spaced-name filtering
                if 'results' in results:
                    for result in results['results']:
                        url = result.get('url', '')
                        title = result.get('title', 'Source')
                        content = result.get('content', '')

                        # Skip if duplicate URL
                        if url in seen_urls:
                            print(f"    ✗ Skipped (duplicate): {title[:50]}")
                            continue

                        # Skip if URL is from the user's input domain
                        if exclude_domain:
                            try:
                                result_parsed = urlparse(url)
                                result_domain = result_parsed.netloc.replace('www.', '').lower()
                                if result_domain == exclude_domain:
                                    print(f"    ✗ Skipped (user's website): {title[:50]}")
                                    continue
                            except:
                                pass

                        # Skip job/career-related pages
                        url_lower = url.lower()
                        title_lower = title.lower()
                        job_keywords = [
                            '/job', '/jobs', '/career', '/careers', '/hiring',
                            '/employment', '/recruit', '/recruiting', '/recruitment',
                            '/vacancy', '/vacancies', '/apply', '/position', '/positions',
                            '/opening', '/openings', '/work-at', '/work-with-us',
                            '/join-us', '/join-our-team', '/join-team', '/talent',
                            '/opportunity', '/opportunities', '/job-', '/career-',
                            'careers.', 'jobs.', 'hiring.', 'talent.', 'apply.',
                            '/about/careers', '/company/careers', '/life-at'
                        ]

                        if any(keyword in url_lower for keyword in job_keywords):
                            print(f"    ✗ Skipped (job/career page): {title[:50]}")
                            continue

                        # Also check title for job-related keywords
                        job_title_keywords = [
                            'job', 'jobs', 'career', 'careers', 'hiring', 'we are hiring',
                            'join our team', 'join us', 'work with us', 'now hiring',
                            'job opening', 'job opportunities', 'apply now'
                        ]

                        if any(keyword in title_lower for keyword in job_title_keywords):
                            print(f"    ✗ Skipped (job-related title): {title[:50]}")
                            continue

                        # Skip PDF and ASHX files
                        file_extensions = ['.pdf', '.ashx', '.doc', '.docx']
                        if any(url_lower.endswith(ext) for ext in file_extensions):
                            print(f"    ✗ Skipped (file type): {title[:50]}")
                            continue

                        # Skip podcast-related pages
                        podcast_keywords = [
                            'podcast', 'podcasts', '/episode', '/episodes',
                            'spotify.com', 'apple.com/podcast', 'soundcloud.com',
                            'anchor.fm', 'buzzsprout.com', 'podbean.com'
                        ]
                        if any(keyword in url_lower or keyword in title_lower for keyword in podcast_keywords):
                            print(f"    ✗ Skipped (podcast): {title[:50]}")
                            continue

                        # Filter: Check if company name is mentioned at least 3 times
                        # Check multiple variations to handle names with/without spaces
                        content_lower = content.lower()
                        title_lower = title.lower()

                        # Generate variations of company name (using SEARCH name, not display name)
                        # e.g., "Nexstar Media Group" (from "Nexstar Media Group, Inc.")
                        # e.g., "Tiger Analytics" → ["tiger analytics", "tigeranalytics"]
                        company_variations = [
                            search_name.lower(),   # Normalized search name: "nexstar media group"
                            normalized_company,    # Without special chars: "nexstarmediagroup"
                        ]

                        # For company names with "The" prefix, also add version without "The"
                        # (already removed from search_name, but keep for safety)
                        if search_name.lower().startswith('the '):
                            without_the = search_name[4:].strip()
                            company_variations.append(without_the.lower())

                        # Add spaced version if company name has no spaces
                        if ' ' not in search_name:
                            # Method 1: Split camelCase: "logicPursuits" → "logic Pursuits"
                            spaced = re.sub(r'([a-z])([A-Z])', r'\1 \2', search_name).lower()
                            if spaced != search_name.lower():
                                company_variations.append(spaced)

                            # Method 2: Intelligent compound word splitting
                            # Try common word boundaries: "tigeranalytics" → "tiger analytics"
                            lower_name = search_name.lower()
                            common_words = ['analytics', 'technologies', 'solutions', 'systems', 'software',
                                          'digital', 'services', 'consulting', 'labs', 'works', 'tech',
                                          'media', 'data', 'cloud', 'networks', 'group', 'india']

                            for word in common_words:
                                if lower_name.endswith(word) and len(lower_name) > len(word) + 2:
                                    # Found a match: split before the word
                                    prefix = lower_name[:-len(word)]
                                    spaced_version = f"{prefix} {word}"
                                    company_variations.append(spaced_version)
                                    break  # Only do one split
                        else:
                            # Company name has spaces (e.g., "Tiger Analytics")
                            # Also add version without spaces: "tiger analytics" → "tigeranalytics"
                            no_spaces = search_name.replace(' ', '').lower()
                            company_variations.append(no_spaces)

                        # Remove duplicates while preserving order
                        company_variations = list(dict.fromkeys(company_variations))

                        # Count mentions of company name in content and title
                        # Use word boundaries to avoid matching substrings (e.g., "fenestra" in "fenestral" or "fenestra-gram")
                        mention_counts = []
                        for variation in company_variations:
                            # Handle multi-word variations differently (e.g., "tiger analytics")
                            # vs single-word variations (e.g., "tigeranalytics")
                            if ' ' in variation:
                                # Multi-word: match each word with boundaries, allowing whitespace between
                                # "tiger analytics" → \btiger\s+analytics\b
                                words = variation.split()
                                escaped_words = [re.escape(word) for word in words]
                                pattern = r'\b' + r'\s+'.join(escaped_words) + r'\b'
                            else:
                                # Single word: use word boundaries + negative lookahead for hyphen
                                # Matches: "fenestra", "fenestra.", "Fenestra's"
                                # Skips: "fenestral", "fenestra-gram", "defenestration"
                                pattern = r'\b' + re.escape(variation) + r'(?!-[a-z])\b'

                            count_in_content = len(re.findall(pattern, content_lower, re.IGNORECASE))
                            count_in_title = len(re.findall(pattern, title_lower, re.IGNORECASE))

                            # For spaced variations (e.g., "media mint"), also check without spaces
                            # to catch "mediamint" - but only if variation has spaces
                            if ' ' in variation:
                                variation_nospace = variation.replace(' ', '')
                                pattern_nospace = r'\b' + re.escape(variation_nospace) + r'(?!-[a-z])\b'
                                count_in_content += len(re.findall(pattern_nospace, content_lower, re.IGNORECASE))
                                count_in_title += len(re.findall(pattern_nospace, title_lower, re.IGNORECASE))

                            total_count = count_in_content + count_in_title
                            mention_counts.append((variation, total_count))

                        # Get the variation with highest mention count
                        best_variation, max_mentions = max(mention_counts, key=lambda x: x[1])

                        # Smart threshold with multiple fallbacks:
                        # 1. If company name in TITLE: accept with 1+ mentions
                        # 2. If company name in URL PATH: accept with 1+ mentions
                        # 3. Otherwise: require 3+ mentions
                        title_has_company = any(
                            len(re.findall(r'\b' + re.escape(var) + r'(?!-[a-z])\b', title_lower)) > 0
                            for var in company_variations
                        )

                        # Check if company name appears in URL path (excluding subdomain)
                        url_has_company = False
                        try:
                            parsed_url = urlparse(url)
                            url_path = parsed_url.path.lower()  # /news/nexstar-media-group-acquisition
                            # Check if any variation appears in URL path
                            for var in company_variations:
                                # Remove spaces and check
                                var_nospace = var.replace(' ', '-').lower()  # "nexstar-media-group"
                                var_nospace2 = var.replace(' ', '').lower()   # "nexstarmediagroup"
                                if var_nospace in url_path or var_nospace2 in url_path:
                                    url_has_company = True
                                    break
                        except:
                            pass

                        MINIMUM_MENTIONS = 1 if (title_has_company or url_has_company) else 3

                        if max_mentions >= MINIMUM_MENTIONS:
                            # Count AI/ML keywords in content
                            ai_ml_count = count_ai_ml_keywords(content + " " + title)

                            all_content.append(f"Source: {title}\n{content}")
                            all_sources.append({
                                'url': url,
                                'title': title,
                                'mention_count': max_mentions,  # Store mention count for sorting
                                'best_variation': best_variation,
                                'ai_ml_count': ai_ml_count  # Store AI/ML keyword count
                            })
                            seen_urls.add(url)
                            if title_has_company:
                                threshold_info = "in title"
                            elif url_has_company:
                                threshold_info = "in URL"
                            else:
                                threshold_info = f"{MINIMUM_MENTIONS}+ needed"
                            print(f"    ✓ {title[:60]} ['{best_variation}' {max_mentions}x, {threshold_info}, AI/ML: {ai_ml_count}]")
                        else:
                            print(f"    ✗ Skipped (only {max_mentions} mention{'s' if max_mentions != 1 else ''}, need {MINIMUM_MENTIONS}+): {title[:50]}")

            except Exception as e:
                print(f"    ✗ Query failed: {str(e)[:100]}")
                continue

        # STEP 2: Check if we need the fallback "latest news" query
        if len(all_sources) < 3:
            print(f"\n  ⚠ Only {len(all_sources)} sources found from primary queries")
            print(f"  🔄 Running fallback query: {fallback_query}")

            try:
                # Build exclude domains list (same as primary queries)
                exclude_domains_list = [
                    "facebook.com", "twitter.com", "x.com",
                    "instagram.com", "linkedin.com", "youtube.com",
                    "reddit.com", "medium.com", "scribd.com", "keka.com",
                    "indeed.com", "naukri.com", "instahyre.com", "shine.com",
                    "stackoverflow.com", "sciencedirect.com",
                    "ambitionbox.com", "glassdoor.com", "fyilevels.com", "6figr.com", "blind.com",
                    "bold.pro", "cbinsights.com"
                ]

                if exclude_domain:
                    exclude_domains_list.append(exclude_domain)
                    domain_base = exclude_domain.split('.')[0] if '.' in exclude_domain else exclude_domain
                    if domain_base and domain_base != exclude_domain:
                        exclude_domains_list.append(f"{domain_base}.com")

                results = client.search(
                    query=fallback_query,
                    max_results=10,
                    search_depth="advanced",
                    exclude_domains=exclude_domains_list
                )

                # Store raw results for potential re-filtering
                if 'results' in results:
                    all_raw_results.extend(results['results'])

                # Process results (same filtering logic as primary queries)
                if 'results' in results:
                    for result in results['results']:
                        url = result.get('url', '')
                        title = result.get('title', 'Source')
                        content = result.get('content', '')

                        # Skip if duplicate URL
                        if url in seen_urls:
                            print(f"    ✗ Skipped (duplicate): {title[:50]}")
                            continue

                        # Skip if URL is from the user's input domain
                        if exclude_domain:
                            try:
                                result_parsed = urlparse(url)
                                result_domain = result_parsed.netloc.replace('www.', '').lower()
                                if result_domain == exclude_domain:
                                    print(f"    ✗ Skipped (user's website): {title[:50]}")
                                    continue
                            except:
                                pass

                        # Skip job/career-related pages
                        url_lower = url.lower()
                        title_lower = title.lower()
                        job_keywords = [
                            '/job', '/jobs', '/career', '/careers', '/hiring',
                            '/employment', '/recruit', '/recruiting', '/recruitment',
                            '/vacancy', '/vacancies', '/apply', '/position', '/positions',
                            '/opening', '/openings', '/work-at', '/work-with-us',
                            '/join-us', '/join-our-team', '/join-team', '/talent',
                            '/opportunity', '/opportunities', '/job-', '/career-',
                            'careers.', 'jobs.', 'hiring.', 'talent.', 'apply.',
                            '/about/careers', '/company/careers', '/life-at'
                        ]

                        if any(keyword in url_lower for keyword in job_keywords):
                            print(f"    ✗ Skipped (job/career page): {title[:50]}")
                            continue

                        # Also check title for job-related keywords
                        job_title_keywords = [
                            'job', 'jobs', 'career', 'careers', 'hiring', 'we are hiring',
                            'join our team', 'join us', 'work with us', 'now hiring',
                            'job opening', 'job opportunities', 'apply now'
                        ]

                        if any(keyword in title_lower for keyword in job_title_keywords):
                            print(f"    ✗ Skipped (job-related title): {title[:50]}")
                            continue

                        # Skip PDF and ASHX files
                        file_extensions = ['.pdf', '.ashx', '.doc', '.docx']
                        if any(url_lower.endswith(ext) for ext in file_extensions):
                            print(f"    ✗ Skipped (file type): {title[:50]}")
                            continue

                        # Skip podcast-related pages
                        podcast_keywords = [
                            'podcast', 'podcasts', '/episode', '/episodes',
                            'spotify.com', 'apple.com/podcast', 'soundcloud.com',
                            'anchor.fm', 'buzzsprout.com', 'podbean.com'
                        ]
                        if any(keyword in url_lower or keyword in title_lower for keyword in podcast_keywords):
                            print(f"    ✗ Skipped (podcast): {title[:50]}")
                            continue

                        # Filter: Check if company name is mentioned (same logic as primary queries)
                        content_lower = content.lower()
                        title_lower = title.lower()

                        # Generate variations of company name
                        company_variations = [
                            company_name.lower(),
                            normalized_company,
                        ]

                        if company_name.lower().startswith('the '):
                            without_the = company_name[4:].strip()
                            company_variations.append(without_the.lower())

                        if ' ' not in company_name:
                            spaced = re.sub(r'([a-z])([A-Z])', r'\1 \2', company_name).lower()
                            if spaced != company_name.lower():
                                company_variations.append(spaced)

                            lower_name = company_name.lower()
                            common_words = ['analytics', 'technologies', 'solutions', 'systems', 'software',
                                          'digital', 'services', 'consulting', 'labs', 'works', 'tech',
                                          'media', 'data', 'cloud', 'networks', 'group', 'india']

                            for word in common_words:
                                if lower_name.endswith(word) and len(lower_name) > len(word) + 2:
                                    prefix = lower_name[:-len(word)]
                                    spaced_version = f"{prefix} {word}"
                                    company_variations.append(spaced_version)
                                    break
                        else:
                            no_spaces = company_name.replace(' ', '').lower()
                            company_variations.append(no_spaces)

                        company_variations = list(dict.fromkeys(company_variations))

                        # Count mentions
                        mention_counts = []
                        for variation in company_variations:
                            if ' ' in variation:
                                words = variation.split()
                                escaped_words = [re.escape(word) for word in words]
                                pattern = r'\b' + r'\s+'.join(escaped_words) + r'\b'
                            else:
                                pattern = r'\b' + re.escape(variation) + r'(?!-[a-z])\b'

                            count_in_content = len(re.findall(pattern, content_lower, re.IGNORECASE))
                            count_in_title = len(re.findall(pattern, title_lower, re.IGNORECASE))

                            if ' ' in variation:
                                variation_nospace = variation.replace(' ', '')
                                pattern_nospace = r'\b' + re.escape(variation_nospace) + r'(?!-[a-z])\b'
                                count_in_content += len(re.findall(pattern_nospace, content_lower, re.IGNORECASE))
                                count_in_title += len(re.findall(pattern_nospace, title_lower, re.IGNORECASE))

                            total_count = count_in_content + count_in_title
                            mention_counts.append((variation, total_count))

                        best_variation, max_mentions = max(mention_counts, key=lambda x: x[1])

                        # Smart threshold with URL fallback
                        title_has_company = any(
                            len(re.findall(r'\b' + re.escape(var) + r'(?!-[a-z])\b', title_lower)) > 0
                            for var in company_variations
                        )

                        # Check if company name appears in URL path
                        url_has_company = False
                        try:
                            parsed_url = urlparse(url)
                            url_path = parsed_url.path.lower()
                            for var in company_variations:
                                var_nospace = var.replace(' ', '-').lower()
                                var_nospace2 = var.replace(' ', '').lower()
                                if var_nospace in url_path or var_nospace2 in url_path:
                                    url_has_company = True
                                    break
                        except:
                            pass

                        MINIMUM_MENTIONS = 1 if (title_has_company or url_has_company) else 3

                        if max_mentions >= MINIMUM_MENTIONS:
                            # Count AI/ML keywords in content
                            ai_ml_count = count_ai_ml_keywords(content + " " + title)

                            all_content.append(f"Source: {title}\n{content}")
                            all_sources.append({
                                'url': url,
                                'title': title,
                                'mention_count': max_mentions,
                                'best_variation': best_variation,
                                'ai_ml_count': ai_ml_count  # Store AI/ML keyword count
                            })
                            seen_urls.add(url)
                            if title_has_company:
                                threshold_info = "in title"
                            elif url_has_company:
                                threshold_info = "in URL"
                            else:
                                threshold_info = f"{MINIMUM_MENTIONS}+ needed"
                            print(f"    ✓ {title[:60]} ['{best_variation}' {max_mentions}x, {threshold_info}, AI/ML: {ai_ml_count}]")
                        else:
                            print(f"    ✗ Skipped (only {max_mentions} mention{'s' if max_mentions != 1 else ''}, need {MINIMUM_MENTIONS}+): {title[:50]}")

            except Exception as e:
                print(f"    ✗ Fallback query failed: {str(e)[:100]}")
        else:
            print(f"\n  ✓ Found {len(all_sources)} sources from primary queries - skipping 'latest news' query")

        # SMART MATCHING: If < 3 sources found with original name, try without spaces
        if len(all_sources) < 3 and ' ' in search_name:
            print(f"\n  ⚠ Only {len(all_sources)} sources found with '{search_name}'")
            print(f"  🔄 Trying without spaces: '{search_name.replace(' ', '')}'...")

            # Create no-space version of company name
            nospace_company = search_name.replace(' ', '')

            # Re-run queries with no-space version
            for idx, query in enumerate(primary_queries, 1):
                # Replace search_name with no-space version in query
                nospace_query = query.replace(search_term, nospace_company)
                print(f"  Query {idx} (no-space): {nospace_query}")

                try:
                    results = client.search(
                        query=nospace_query,
                        max_results=10,
                        search_depth="advanced",
                        exclude_domains=exclude_domains_list
                    )

                    if 'results' in results:
                        for result in results['results']:
                            url = result.get('url', '')
                            title = result.get('title', 'Source')
                            content = result.get('content', '')

                            # Skip if duplicate URL
                            if url in seen_urls:
                                continue

                            # Apply same filters (podcasts, jobs, etc.)
                            url_lower = url.lower()
                            title_lower = title.lower()

                            # Skip job pages
                            job_keywords = [
                                '/job', '/jobs', '/career', '/careers', '/hiring',
                                '/employment', '/recruit', '/recruiting', '/recruitment',
                                '/vacancy', '/vacancies', '/apply', '/position', '/positions',
                                '/opening', '/openings', '/work-at', '/work-with-us',
                                '/join-us', '/join-our-team', '/join-team', '/talent',
                                '/opportunity', '/opportunities', '/job-', '/career-',
                                'careers.', 'jobs.', 'hiring.', 'talent.', 'apply.',
                                '/about/careers', '/company/careers', '/life-at'
                            ]
                            if any(keyword in url_lower for keyword in job_keywords):
                                continue

                            # Skip podcasts
                            podcast_keywords = [
                                'podcast', 'podcasts', '/episode', '/episodes',
                                'spotify.com', 'apple.com/podcast', 'soundcloud.com',
                                'anchor.fm', 'buzzsprout.com', 'podbean.com'
                            ]
                            if any(keyword in url_lower or keyword in title_lower for keyword in podcast_keywords):
                                continue

                            # Count mentions of no-space version
                            content_lower = content.lower()
                            nospace_pattern = r'\b' + re.escape(nospace_company.lower()) + r'(?!-[a-z])\b'
                            count_in_content = len(re.findall(nospace_pattern, content_lower, re.IGNORECASE))
                            count_in_title = len(re.findall(nospace_pattern, title_lower, re.IGNORECASE))
                            total_count = count_in_content + count_in_title

                            # Check if company name appears in URL path
                            url_has_company = False
                            try:
                                parsed_url = urlparse(url)
                                url_path = parsed_url.path.lower()
                                var_nospace = nospace_company.replace(' ', '-').lower()
                                var_nospace2 = nospace_company.replace(' ', '').lower()
                                if var_nospace in url_path or var_nospace2 in url_path:
                                    url_has_company = True
                            except:
                                pass

                            # Accept if 3+ mentions OR if in URL path (1+ mentions)
                            MINIMUM_MENTIONS_NOSPACE = 1 if url_has_company else 3
                            if total_count >= MINIMUM_MENTIONS_NOSPACE:
                                # Count AI/ML keywords in content
                                ai_ml_count = count_ai_ml_keywords(content + " " + title)

                                all_content.append(f"Source: {title}\n{content}")
                                all_sources.append({
                                    'url': url,
                                    'title': title,
                                    'mention_count': total_count,
                                    'best_variation': nospace_company,
                                    'ai_ml_count': ai_ml_count  # Store AI/ML keyword count
                                })
                                seen_urls.add(url)
                                match_info = "in URL" if url_has_company else "no-space match"
                                print(f"    ✓ {title[:60]} ['{nospace_company}' {total_count}x, {match_info}, AI/ML: {ai_ml_count}]")

                except Exception as e:
                    print(f"    ✗ Query failed: {str(e)[:100]}")
                    continue

        # SMART FALLBACK: If we found ≤ 3 filtered sources, re-filter with no-space version
        if len(all_sources) <= 3 and ' ' in search_name:
            print(f"\n  ⚠ Only {len(all_sources)} filtered sources with '{search_name}'")
            print(f"  🔄 Re-filtering {len(all_raw_results)} raw Tavily results with '{search_name.replace(' ', '')}' (no API call)...")

            nospace_name = search_name.replace(' ', '').lower()
            refiltered_count = 0

            # Re-filter the already fetched raw results with no-space matching
            for result in all_raw_results:
                url = result.get('url', '')
                title = result.get('title', 'Source')
                content = result.get('content', '')

                # Skip if already found in first pass
                if url in seen_urls:
                    continue

                # Apply same filters as primary filtering
                url_lower = url.lower()
                title_lower = title.lower()

                # Skip job/career pages
                job_keywords = [
                    '/job', '/jobs', '/career', '/careers', '/hiring',
                    '/employment', '/recruit', '/recruiting', '/recruitment',
                    '/vacancy', '/vacancies', '/apply', '/position', '/positions',
                    '/opening', '/openings', '/work-at', '/work-with-us',
                    '/join-us', '/join-our-team', '/join-team', '/talent',
                    '/opportunity', '/opportunities', '/job-', '/career-',
                    'careers.', 'jobs.', 'hiring.', 'talent.', 'apply.',
                    '/about/careers', '/company/careers', '/life-at'
                ]
                if any(keyword in url_lower for keyword in job_keywords):
                    continue

                # Skip job-related titles
                job_title_keywords = [
                    'job', 'jobs', 'career', 'careers', 'hiring', 'we are hiring',
                    'join our team', 'join us', 'work with us', 'now hiring',
                    'job opening', 'job opportunities', 'apply now'
                ]
                if any(keyword in title_lower for keyword in job_title_keywords):
                    continue

                # Skip PDF and ASHX files
                file_extensions = ['.pdf', '.ashx', '.doc', '.docx']
                if any(url_lower.endswith(ext) for ext in file_extensions):
                    continue

                # Skip podcasts
                podcast_keywords = [
                    'podcast', 'podcasts', '/episode', '/episodes',
                    'spotify.com', 'apple.com/podcast', 'soundcloud.com',
                    'anchor.fm', 'buzzsprout.com', 'podbean.com'
                ]
                if any(keyword in url_lower or keyword in title_lower for keyword in podcast_keywords):
                    continue

                # Skip if from user's website
                if exclude_domain:
                    try:
                        result_parsed = urlparse(url)
                        result_domain = result_parsed.netloc.replace('www.', '').lower()
                        if result_domain == exclude_domain:
                            continue
                    except:
                        pass

                # Count mentions of NO-SPACE version
                content_lower = content.lower()
                nospace_pattern = r'\b' + re.escape(nospace_name) + r'(?!-[a-z])\b'
                count_in_content = len(re.findall(nospace_pattern, content_lower, re.IGNORECASE))
                count_in_title = len(re.findall(nospace_pattern, title_lower, re.IGNORECASE))
                total_count = count_in_content + count_in_title

                # Check if in URL path
                url_has_company = False
                try:
                    parsed_url = urlparse(url)
                    url_path = parsed_url.path.lower()
                    if nospace_name in url_path:
                        url_has_company = True
                except:
                    pass

                # Accept if 1+ mentions in URL, or 3+ mentions elsewhere
                MINIMUM_MENTIONS = 1 if url_has_company else 3

                if total_count >= MINIMUM_MENTIONS:
                    ai_ml_count = count_ai_ml_keywords(content + " " + title)
                    all_content.append(f"Source: {title}\n{content}")
                    all_sources.append({
                        'url': url,
                        'title': title,
                        'mention_count': total_count,
                        'best_variation': nospace_name,
                        'ai_ml_count': ai_ml_count
                    })
                    seen_urls.add(url)
                    refiltered_count += 1
                    match_info = "in URL" if url_has_company else "no-space match"
                    print(f"    ✓ {title[:60]} ['{nospace_name}' {total_count}x, {match_info}, AI/ML: {ai_ml_count}]")

            print(f"  ✓ Re-filtering complete: +{refiltered_count} additional sources (total: {len(all_sources)})")

        # SORT and LIMIT to top 7
        if len(all_sources) > 0:
            # Create list of (source, content) tuples for synchronized sorting
            sources_with_content = list(zip(all_sources, all_content))

            # SMART SORTING: If > 7 sources, prioritize AI/ML relevance
            if len(sources_with_content) > 7:
                print(f"  📊 Found {len(sources_with_content)} sources - filtering by AI/ML relevance")
                # Sort by AI/ML keyword count first, then by mention count
                sources_with_content_sorted = sorted(
                    sources_with_content,
                    key=lambda x: (x[0]['ai_ml_count'], x[0]['mention_count']),
                    reverse=True
                )
                sources_with_content_sorted = sources_with_content_sorted[:7]
                print(f"  ✓ Selected top 7 AI/ML-focused articles")
            else:
                # Sort by mention count only (standard sorting)
                sources_with_content_sorted = sorted(
                    sources_with_content,
                    key=lambda x: x[0]['mention_count'],
                    reverse=True
                )

            # Unzip back to separate lists
            all_sources = [x[0] for x in sources_with_content_sorted]
            all_content = [x[1] for x in sources_with_content_sorted]

        combined_text = "\n\n---\n\n".join(all_content) if all_content else ""

        sorting_method = "AI/ML relevance" if len(all_sources) == 7 and len(sources_with_content) > 7 else "mention count"
        print(f"  ✓ Found {len(all_sources)} relevant sources (sorted by {sorting_method})\n")

        # Print all Tavily result links
        if all_sources:
            print(f"  📚 Tavily Result Links:")
            for idx, source in enumerate(all_sources, 1):
                print(f"    {idx}. {source['title']}")
                print(f"       → {source['url']}")
            print()  # Empty line for spacing

        return combined_text, all_sources

    except Exception as e:
        print(f"  ❌ Tavily search error: {str(e)[:100]}")
        return "", []
