"""
AI Maturity Assessment Tool - New Workflow
With background web scraping during questionnaire
"""
import streamlit as st
import threading
from datetime import datetime
from typing import Dict, Optional

from questions import get_questionnaire, calculate_questionnaire_score, get_answer_details
from scraper import scrape_company_website, extract_company_name_from_url
from analyzer import analyze_company
from pdf_generator import generate_pdf_report
from utils import (
    load_config, validate_config, save_to_google_sheets,
    get_maturity_badge, get_tag_color, format_score_display,
    validate_email, validate_url
)


# Page config
st.set_page_config(
    page_title="AI Maturity Assessment",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Navy Blue Theme CSS + Logo
st.markdown("""
<style>
    /* Navy Blue Theme - RGB(32,42,68) */
    :root {
        --navy-blue: rgb(32, 42, 68);
        --navy-blue-light: rgb(52, 62, 88);
        --navy-blue-dark: rgb(22, 32, 58);
    }

    /* Logo Section */
    .logo-container {
        position: relative;
        background: white;
        padding: 8px 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.15);
        border-radius: 8px;
        display: inline-flex;
        align-items: center;
        margin: 0 0 0.3rem 0;
    }

    .logo-img {
        height: 50px;
        width: auto;
        display: block;
    }

    /* Main content spacing - remove all top padding */
    .main .block-container {
        padding-top: 0rem !important;
        margin-top: 0rem !important;
    }

    /* Headers */
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: var(--navy-blue);
        text-align: center;
        margin-bottom: 0.3rem;
        margin-top: 0rem;
    }

    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 0.8rem;
    }

    h1 {
        font-size: 1.8rem !important;
        color: var(--navy-blue);
    }

    h2, h3 {
        color: var(--navy-blue);
    }

    /* Buttons - Navy Blue */
    .stButton > button {
        background-color: var(--navy-blue) !important;
        color: white !important;
        border: none !important;
        padding: 0.6rem 2rem !important;
        font-size: 1rem !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
    }

    .stButton > button:hover {
        background-color: var(--navy-blue-light) !important;
        box-shadow: 0 4px 8px rgba(32, 42, 68, 0.3) !important;
    }

    /* Primary button */
    button[kind="primary"] {
        background-color: var(--navy-blue) !important;
    }

    /* Text inputs with navy blue focus border */
    .stTextInput > div > div > input {
        border: 2px solid #e0e0e0 !important;
        border-radius: 8px !important;
        padding: 0.6rem !important;
    }

    .stTextInput > div > div > input:focus {
        border: 2px solid var(--navy-blue) !important;
        box-shadow: 0 0 0 1px var(--navy-blue) !important;
    }

    /* Radio buttons - Visible with grey hover, no selection background */
    .stRadio > div {
        gap: 0.5rem;
    }

    .stRadio > div > label {
        background-color: transparent !important;
        padding: 0.6rem 1rem !important;
        border-radius: 6px !important;
        border: none !important;
        cursor: pointer;
        transition: background-color 0.2s !important;
        display: flex !important;
        align-items: center !important;
    }

    /* Grey background on hover */
    .stRadio > div > label:hover {
        background-color: #f0f0f0 !important;
    }

    /* Selected radio button - NO background, only bold text */
    .stRadio > div > label[data-checked="true"] {
        background-color: transparent !important;
        background: none !important;
        font-weight: 600 !important;
    }

    /* Remove hover effect for selected items */
    .stRadio > div > label[data-checked="true"]:hover {
        background-color: transparent !important;
    }

    /* Force transparent background on selected inner divs */
    .stRadio > div > label[data-checked="true"] > div {
        background-color: transparent !important;
        background: none !important;
    }

    /* Make radio button circle visible and always shown */
    .stRadio input[type="radio"] {
        appearance: auto !important;
        -webkit-appearance: radio !important;
        -moz-appearance: radio !important;
        width: 18px !important;
        height: 18px !important;
        min-width: 18px !important;
        min-height: 18px !important;
        margin-right: 0.8rem !important;
        cursor: pointer !important;
        opacity: 1 !important;
        position: relative !important;
        flex-shrink: 0 !important;
    }

    /* Navy blue when checked */
    .stRadio input[type="radio"]:checked {
        accent-color: var(--navy-blue) !important;
    }

    /* Ensure radio container doesn't hide circles */
    .stRadio [data-baseweb="radio"] {
        display: flex !important;
        align-items: center !important;
    }

    /* Ensure text is always dark and visible */
    .stRadio label,
    .stRadio label div,
    .stRadio label p,
    .stRadio label span {
        color: #262730 !important;
    }

    /* Override Streamlit default backgrounds */
    .stRadio [data-baseweb="radio"] > div {
        background-color: transparent !important;
    }

    /* Hide the extra dot/indicator that appears beside radio button */
    .stRadio [data-baseweb="radio"]::before,
    .stRadio [data-baseweb="radio"]::after {
        display: none !important;
    }

    /* Hide any extra visual indicators */
    .stRadio div[role="radiogroup"] > label > div:first-child {
        display: none !important;
    }

    /* Keep only the native radio button visible */
    .stRadio input[type="radio"] {
        display: block !important;
    }

    /* Question section - compact, no box */
    .question-section {
        margin-bottom: 0.8rem;
    }

    .question-text {
        color: var(--navy-blue);
        font-weight: 600;
        font-size: 1.05rem;
        margin-bottom: 0.3rem;
    }

    /* Reduce space between radio options */
    .stRadio > div {
        gap: 0.3rem !important;
    }

    .stRadio > div > label {
        margin-bottom: 0.2rem !important;
        padding: 0.3rem 0.5rem !important;
    }

    /* Result card */
    .result-card {
        background-color: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 4px solid var(--navy-blue);
        margin-bottom: 1rem;
    }

    /* Metric cards - Navy Blue gradient */
    .stMetric {
        background: linear-gradient(135deg, var(--navy-blue) 0%, var(--navy-blue-light) 100%);
        color: white;
        padding: 1rem;
        border-radius: 8px;
    }

    .stMetric label {
        color: white !important;
    }

    .stMetric [data-testid="stMetricValue"] {
        color: white !important;
    }

    /* Info boxes with navy blue accent */
    .stInfo {
        background-color: #f0f4ff;
        border-left-color: var(--navy-blue) !important;
    }

    .stSuccess {
        border-left-color: #28a745 !important;
    }

    .stWarning {
        border-left-color: #ffc107 !important;
    }

    /* Download button - Navy Blue */
    .stDownloadButton > button {
        background-color: var(--navy-blue) !important;
        color: white !important;
        border: none !important;
        padding: 0.6rem 2rem !important;
        font-size: 1rem !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
    }

    .stDownloadButton > button:hover {
        background-color: var(--navy-blue-light) !important;
        box-shadow: 0 4px 8px rgba(32, 42, 68, 0.3) !important;
    }

    .stDownloadButton > button:active {
        background-color: var(--navy-blue-dark) !important;
    }
</style>
""", unsafe_allow_html=True)


def initialize_session_state():
    """Initialize session state variables"""
    if 'stage' not in st.session_state:
        st.session_state.stage = 'input'  # Stages: input, questionnaire, processing, results
    if 'user_info' not in st.session_state:
        st.session_state.user_info = {}
    if 'answers' not in st.session_state:
        st.session_state.answers = {}
    if 'llm_thread' not in st.session_state:
        st.session_state.llm_thread = None
    if 'llm_result' not in st.session_state:
        st.session_state.llm_result = None
    if 'llm_complete' not in st.session_state:
        st.session_state.llm_complete = False
    if 'scraping_thread' not in st.session_state:
        st.session_state.scraping_thread = None
    if 'scraping_result' not in st.session_state:
        st.session_state.scraping_result = None
    if 'scraping_complete' not in st.session_state:
        st.session_state.scraping_complete = False
    if 'tavily_thread' not in st.session_state:
        st.session_state.tavily_thread = None
    if 'tavily_result' not in st.session_state:
        st.session_state.tavily_result = None
    if 'tavily_complete' not in st.session_state:
        st.session_state.tavily_complete = False
    if 'final_results' not in st.session_state:
        st.session_state.final_results = None


def llm_extract_in_background(url: str, gemini_api_key: str):
    """
    Background function to extract company name and industry using LLM

    Args:
        url: Website URL to analyze
        gemini_api_key: Gemini API key
    """
    import threading
    from scraper import CompanyScraper
    try:
        print(f"\n[LLM Thread] Starting LLM extraction for {url}")
        scraper = CompanyScraper()
        result = scraper.extract_with_llm(url, gemini_api_key)

        # Store in thread-local storage
        current_thread = threading.current_thread()
        current_thread.llm_result = result
        current_thread.llm_complete = True

        if result.get('success'):
            print(f"[LLM Thread] ✓ Extraction complete:")
            print(f"  - Company: {result.get('company_name')}")
            print(f"  - Search Name: {result.get('search_name')}")
            print(f"  - Industry: {result.get('industry')}")
        else:
            print(f"[LLM Thread] ❌ Extraction failed: {result.get('error', 'Unknown error')}")

    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        current_thread = threading.current_thread()
        current_thread.llm_result = {'success': False, 'error': str(e), 'traceback': error_details}
        current_thread.llm_complete = True
        print(f"[LLM Thread] ❌ Error: {str(e)}")
        print(f"[LLM Thread] ❌ Full traceback:")
        print(error_details)


def scrape_in_background_immediate(url: str, tavily_callback=None, llm_thread=None, gemini_api_key=None):
    """
    Background function to scrape website - starts IMMEDIATELY, checks LLM after homepage

    Args:
        url: Website URL to scrape
        tavily_callback: Function to call when company/industry detected
        llm_thread: LLM extraction thread (checked after homepage scrape)
        gemini_api_key: Gemini API key for fallback extraction
    """
    import threading
    import time
    from urllib.parse import urlparse

    try:
        # Start scraping IMMEDIATELY (don't wait for LLM)
        print(f"[Scraping Thread] 🚀 Starting homepage scrape immediately...")

        from scraper import CompanyScraper
        scraper = CompanyScraper(max_pages=5)

        # Scrape homepage first
        homepage = scraper.scrape_page(url)

        # After homepage, wait up to 15 seconds for LLM to complete
        # LLM is more robust for company name and industry extraction
        llm_result = None
        if llm_thread:
            print(f"[Scraping Thread] ⏳ Waiting up to 15 seconds for LLM extraction...")
            wait_start = time.time()
            max_wait = 15  # seconds - LLM extraction is more accurate, worth waiting for

            while time.time() - wait_start < max_wait:
                if hasattr(llm_thread, 'llm_complete') and llm_thread.llm_complete:
                    llm_result = llm_thread.llm_result
                    if llm_result and llm_result.get('success'):
                        elapsed = time.time() - wait_start
                        print(f"[Scraping Thread] ✓ LLM completed in {elapsed:.1f}s, using its data")
                        break
                time.sleep(0.2)  # Check every 200ms

            if llm_result is None or not llm_result.get('success'):
                elapsed = time.time() - wait_start
                print(f"[Scraping Thread] ⏱ LLM timeout/failed after {elapsed:.1f}s - using HTML parsing fallback")

        # Determine company name and industry with robust fallback
        company_name = None
        search_name = None
        industry = None

        # Priority 1: LLM extraction
        if llm_result and llm_result.get('success'):
            company_name = llm_result.get('company_name')
            search_name = llm_result.get('search_name')
            industry = llm_result.get('industry')
            print(f"[Scraping Thread] ✓ Using LLM data: {company_name} ({industry})")

        # Priority 2: HTML parsing from homepage
        elif homepage.get('success') and homepage.get('html'):
            from bs4 import BeautifulSoup
            from utils import extract_parent_domain
            from scraper import detect_industry_from_content
            from tavily_search import normalize_company_name

            domain = urlparse(url).netloc.replace('www.', '')
            clean_domain = extract_parent_domain(domain)

            soup = BeautifulSoup(homepage['html'], 'lxml')
            company_name = scraper.extract_company_name_from_html(soup, clean_domain)
            search_name = normalize_company_name(company_name)

            industry = detect_industry_from_content(
                homepage.get('html', ''),
                homepage.get('text', ''),
                url
            )
            print(f"[Scraping Thread] ✓ Using HTML parsing: {company_name} ({industry})")

        # Priority 3: Domain-based fallback (ALWAYS works)
        else:
            from utils import extract_parent_domain
            from tavily_search import normalize_company_name

            domain = urlparse(url).netloc.replace('www.', '')
            clean_domain = extract_parent_domain(domain)
            company_name = clean_domain.split('.')[0].capitalize()
            search_name = normalize_company_name(company_name)
            industry = "Technology"
            print(f"[Scraping Thread] ⚠ Using domain fallback: {company_name} ({industry})")

        # ALWAYS trigger Tavily callback with best available data
        if tavily_callback and company_name and industry:
            print(f"[Scraping Thread] 🚀 Triggering Tavily with: {search_name or company_name} ({industry})")
            try:
                tavily_callback(
                    company_name=search_name or company_name,
                    industry=industry,
                    base_url=url
                )
            except Exception as e:
                print(f"[Scraping Thread] ⚠ Tavily callback error: {str(e)[:100]}")

        # Continue with full website crawl
        result = scraper.crawl_website(url, tavily_callback=None, llm_result=llm_result)

        # Ensure company_name and industry are in result
        if not result.get('company_name'):
            result['company_name'] = company_name
        if not result.get('industry'):
            result['industry'] = industry
        if not result.get('search_name'):
            result['search_name'] = search_name

        # Store in thread-local storage
        current_thread = threading.current_thread()
        current_thread.scraping_result = result
        current_thread.scraping_complete = True
        current_thread.tavily_started_via_callback = True  # Mark Tavily as started
        print(f"[Scraping Thread] ✓ Complete: success={result.get('success')}, text_length={len(result.get('total_text', ''))}")

    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        current_thread = threading.current_thread()
        current_thread.scraping_result = {'success': False, 'error': str(e), 'traceback': error_details}
        current_thread.scraping_complete = True
        print(f"[Scraping Thread] ❌ Error: {str(e)}")
        print(f"[Scraping Thread] ❌ Full traceback:")
        print(error_details)


# Legacy function removed - now using scrape_in_background_immediate() exclusively


def tavily_search_in_background(company_name: str, industry: str, domain: str, tavily_api_key: str):
    """Background function to search Tavily"""
    import threading
    from tavily_search import search_company_info
    from urllib.parse import urlparse

    try:
        print(f"\n🔍 [Background] Starting Tavily search for {company_name}...")

        # Extract domain and website URL
        parsed_domain = urlparse(domain).netloc if domain.startswith('http') else domain
        website_url = domain if domain.startswith('http') else f"https://{domain}"

        tavily_content, tavily_sources = search_company_info(
            company_name, tavily_api_key,
            domain=parsed_domain,
            industry=industry,
            exclude_url=website_url
        ) if tavily_api_key else ("", [])

        # Store in thread-local storage
        current_thread = threading.current_thread()
        current_thread.tavily_result = {
            'content': tavily_content,
            'sources': tavily_sources,
            'success': True
        }
        current_thread.tavily_complete = True
        print(f"  ✓ [Background] Tavily search complete: {len(tavily_sources)} sources")
    except Exception as e:
        current_thread = threading.current_thread()
        current_thread.tavily_result = {'content': '', 'sources': [], 'success': False, 'error': str(e)}
        current_thread.tavily_complete = True
        print(f"  ✗ [Background] Tavily error: {str(e)}")


def start_tavily_search(company_name: str, industry: str, domain: str):
    """Start Tavily search in background thread"""
    from utils import load_config

    # Load config to get Tavily API key
    config = load_config()
    tavily_api_key = config.get('tavily_api_key', '')

    if not tavily_api_key:
        print("  ⚠ No Tavily API key - skipping background search")
        return

    thread = threading.Thread(
        target=tavily_search_in_background,
        args=(company_name, industry, domain, tavily_api_key)
    )
    thread.daemon = True
    thread.start()
    st.session_state.tavily_thread = thread
    print(f"  ✓ Tavily background thread started")


def start_questionnaire():
    """Move to questionnaire stage and start parallel LLM extraction + background scraping"""
    import time
    import threading

    # Validate inputs
    name = st.session_state.get('input_name', '').strip()
    email = st.session_state.get('input_email', '').strip()
    url = st.session_state.get('input_url', '').strip()

    if not all([name, email, url]):
        st.error("Please fill in all fields")
        return

    if not validate_email(email):
        st.error("Please enter a valid email address")
        return

    is_valid, normalized_url = validate_url(url)
    if not is_valid:
        st.error(f"Invalid URL: {normalized_url}")
        return

    # Extract company name from URL (temporary, will be replaced by LLM)
    company = extract_company_name_from_url(normalized_url)
    print(f"  ℹ️  Temporary company name from URL: {company}")

    # Extract domain from URL for filtering
    from urllib.parse import urlparse
    parsed = urlparse(normalized_url)
    domain = parsed.netloc.replace('www.', '')

    # Store user info (company_name will be updated by LLM or scraping)
    st.session_state.user_info = {
        'name': name,
        'email': email,
        'company_name': company,  # Temporary
        'website_url': normalized_url,
        'domain': domain
    }

    # Load config for API keys
    config = load_config()
    gemini_api_key = config.get('gemini_api_key')

    print(f"\n{'='*60}")
    print(f"🚀 STARTING PARALLEL EXECUTION")
    print(f"{'='*60}")

    # STEP 1: Start LLM extraction thread (runs in background)
    st.session_state.llm_complete = False
    st.session_state.llm_result = None
    llm_thread = threading.Thread(target=llm_extract_in_background, args=(normalized_url, gemini_api_key))
    llm_thread.daemon = True
    llm_thread.start()
    st.session_state.llm_thread = llm_thread
    print(f"[Main] ✓ LLM extraction thread started (running in background)")

    # Define callback to start Tavily when industry is detected
    def on_industry_detected(company_name: str, industry: str, base_url: str):
        """Called from scraper when industry is detected (after homepage)"""
        print(f"\n🚀 [Callback] Industry detected: {industry}")
        print(f"   Starting Tavily search in parallel with remaining scraping...")

        # Start Tavily thread directly (can't use st.session_state from background thread)
        config = load_config()
        tavily_api_key = config.get('tavily_api_key')

        if not tavily_api_key:
            print(f"   ⚠ No Tavily API key, skipping search")
            return

        # Create and start Tavily thread
        tavily_thread = threading.Thread(
            target=tavily_search_in_background,
            args=(company_name, industry, base_url, tavily_api_key)
        )
        tavily_thread.daemon = True
        tavily_thread.start()

        # Store thread reference on the SCRAPING thread (not session state)
        current_thread = threading.current_thread()
        current_thread.tavily_thread = tavily_thread
        current_thread.tavily_started_via_callback = True
        print(f"   ✓ Tavily thread started and stored on scraping thread")

    # STEP 2: Start web scraping thread (runs in background IMMEDIATELY, doesn't wait for LLM)
    st.session_state.scraping_complete = False
    st.session_state.scraping_result = None
    scraping_thread = threading.Thread(target=scrape_in_background_immediate, args=(normalized_url, on_industry_detected, llm_thread, gemini_api_key))
    scraping_thread.daemon = True
    scraping_thread.start()
    st.session_state.scraping_thread = scraping_thread
    print(f"[Main] ✓ Web scraping thread started IMMEDIATELY (runs parallel with LLM)")

    print(f"[Main] ✓ QUESTIONNAIRE SHOWN IMMEDIATELY (background threads running)")
    print(f"{'='*60}\n")

    # STEP 3: Move to questionnaire stage IMMEDIATELY (don't wait for anything!)
    st.session_state.stage = 'questionnaire'
    st.rerun()


def display_input_form():
    """Display initial input form"""
    # Logo
    st.markdown("""
    <!-- Logo Header -->
    <div class="logo-container">
        <img src="https://databeat.io/wp-content/uploads/2025/05/DataBeat-Mediamint-Logo-1-1.png" class="logo-img" alt="DataBeat Logo">
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="main-header">🤖 AI Maturity Assessment </div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Evaluate your organization\'s AI readiness and capabilities</div>', unsafe_allow_html=True)

    st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:
        st.text_input("Full Name *", key="input_name", placeholder="John Doe")
        st.text_input("Email Address *", key="input_email", placeholder="john@databeat.com")

    with col2:
        st.text_input("Company Website *", key="input_url", placeholder="www.databeat.io")
        st.markdown("<small style='color: #888;'>Company name will be extracted from the website URL</small>", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        if st.button("📋 Start Assessment", use_container_width=True, type="primary"):
            start_questionnaire()


def display_questionnaire():
    """Display questionnaire while scraping runs in background"""
    # Logo
    st.markdown("""
    <div class="logo-container">
        <img src="https://databeat.io/wp-content/uploads/2025/05/DataBeat-Mediamint-Logo-1-1.png" class="logo-img" alt="DataBeat Logo">
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="main-header">📋 AI Maturity Questionnaire</div>', unsafe_allow_html=True)

    # Display questions - compact format
    questionnaire = get_questionnaire()

    for idx, q in enumerate(questionnaire):
        # Compact question format - no box, no category
        st.markdown(f"""
        <div class="question-section">
            <p class="question-text" style="margin-top: 0.5rem; margin-bottom: 0.3rem;">
                <strong>Q{idx + 1}:</strong> {q['question']}
            </p>
        </div>
        """, unsafe_allow_html=True)

        # Radio buttons for options (no default selection)
        options_text = [f"{opt['label']}. {opt['text']}" for opt in q['options']]
        selected = st.radio(
            "Select your answer:",
            options_text,
            key=f"q_{q['id']}",
            index=None,  # No default selection
            label_visibility="collapsed"
        )

        # Store answer
        if selected:
            label = selected.split('.')[0]
            st.session_state.answers[q['id']] = label

    # Generate Report button
    st.markdown("---")

    # Check if all questions are answered
    all_answered = len(st.session_state.answers) == len(questionnaire)

    # Show error if validation failed
    if st.session_state.get('show_incomplete_warning', False):
        st.error(f"⚠️ Please answer all {len(questionnaire)} questions before generating the report. (Currently answered: {len(st.session_state.answers)}/{len(questionnaire)})")
        st.session_state.show_incomplete_warning = False  # Reset flag

        # Scroll to top to show error
        st.markdown("""
        <script>
            setTimeout(function() {
                window.parent.document.querySelector('section.main').scrollTo({top: 0, behavior: 'smooth'});
                window.parent.scrollTo({top: 0, behavior: 'smooth'});
            }, 100);
        </script>
        """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        if st.button("🚀 Generate Report", use_container_width=True, type="primary"):
            if all_answered:
                # All questions answered - proceed
                generate_report()
            else:
                # Not all questions answered - show error
                st.session_state.show_incomplete_warning = True
                st.rerun()


def generate_report():
    """Generate final report using LLM"""
    st.session_state.stage = 'processing'
    st.rerun()


def process_and_display_results():
    """Process answers and display results"""
    # Scroll to top when processing starts
    st.markdown("""
    <script>
        setTimeout(function() {
            window.parent.document.querySelector('section.main').scrollTo({top: 0, behavior: 'smooth'});
            window.parent.scrollTo({top: 0, behavior: 'smooth'});
        }, 100);
    </script>
    """, unsafe_allow_html=True)

    # Add spacing to center the spinner vertically
    st.markdown("<br><br><br><br>", unsafe_allow_html=True)

    # Centered loading message
    st.markdown("""
    <div style="text-align: center; padding: 50px;">
        <h2 style="color: #202A44;">⏳ Generating Your Report...</h2>
        <p style="color: #666; font-size: 1.1rem;">Analyzing your responses and generating insights...</p>
    </div>
    """, unsafe_allow_html=True)

    with st.spinner(""):
        import time
        start_time = time.time()

        # Load config
        config = load_config()
        is_valid, msg = validate_config(config)
        print(f"\n⏱️  Config loaded: {time.time() - start_time:.2f}s")

        if not is_valid:
            st.error(f"Configuration error: {msg}")
            return

        # Show warning if Google Sheets not configured (but continue)
        if msg and "Warning" in msg:
            pass  # Silently continue - Google Sheets is optional

        # Calculate questionnaire score
        step_start = time.time()
        raw_score, questionnaire_score = calculate_questionnaire_score(st.session_state.answers)
        print(f"⏱️  Questionnaire score calculated: {time.time() - step_start:.2f}s")

        # Get answer details
        questionnaire_answers = []
        for q_id, answer_label in st.session_state.answers.items():
            details = get_answer_details(q_id, answer_label)
            if details:
                questionnaire_answers.append(details)

        # Wait for scraping to complete (silently)
        step_start = time.time()
        scraping_result = None
        if st.session_state.scraping_thread:
            if st.session_state.scraping_thread.is_alive():
                # Wait silently without showing message
                # Increased timeout: Selenium needs time to load ChromeDriver + scrape pages
                print(f"  ⏳ Waiting for web scraping to complete...")
                st.session_state.scraping_thread.join(timeout=60)

                # Check if still alive after timeout
                if st.session_state.scraping_thread.is_alive():
                    print(f"  ⚠ Scraping thread still running after 60s, waiting 30s more...")
                    st.session_state.scraping_thread.join(timeout=30)

            # Get result from thread after it completes
            if hasattr(st.session_state.scraping_thread, 'scraping_result'):
                scraping_result = st.session_state.scraping_thread.scraping_result
                print(f"  → Retrieved result from thread: success={scraping_result.get('success')}")
            else:
                print(f"  ⚠ Scraping thread did not complete in time (no result available)")

            # Check if Tavily was started via callback (stored on scraping thread)
            tavily_started_via_callback = getattr(st.session_state.scraping_thread, 'tavily_started_via_callback', False)

            if tavily_started_via_callback:
                print(f"  ✓ Tavily was started via early callback (parallel with Selenium)")
                # Retrieve Tavily thread from scraping thread and store in session state
                tavily_thread_from_callback = getattr(st.session_state.scraping_thread, 'tavily_thread', None)
                if tavily_thread_from_callback:
                    st.session_state.tavily_thread = tavily_thread_from_callback
                    print(f"  ✓ Retrieved Tavily thread from scraping thread")
                else:
                    print(f"  ⚠ Tavily callback flag set but no thread found")
            else:
                # Fallback: If Tavily wasn't started via callback, start it now (safety net)
                if not st.session_state.get('tavily_thread'):
                    # Try to start Tavily even if scraping failed (use domain-based company name)
                    company_name = None
                    industry = None

                    if scraping_result:
                        company_name = scraping_result.get('company_name')
                        industry = scraping_result.get('industry')

                    # Fallback to session state if scraping result incomplete
                    if not company_name:
                        company_name = st.session_state.user_info.get('company_name', '')

                    if company_name:
                        if not industry:
                            industry = 'Technology'  # Default fallback
                            print(f"  ⚠ No industry detected, using fallback: {industry}")

                        print(f"  ⚠ Tavily not started via callback, starting now with company='{company_name}', industry='{industry}'")
                        start_tavily_search(
                            company_name=company_name,
                            industry=industry,
                            domain=st.session_state.user_info.get('domain', '')
                        )
                    else:
                        print(f"  ⚠ Cannot start Tavily - no company name available")
                else:
                    print(f"  ✓ Tavily thread already exists in session state")

        print(f"⏱️  Scraping thread joined: {time.time() - step_start:.2f}s")

        # Get scraped data and industry
        scraped_data = ""
        has_web_data = False
        industry = ""

        print(f"\n📊 Checking scraping results...")
        print(f"  Scraping result exists: {scraping_result is not None}")
        if scraping_result:
            print(f"  Success flag: {scraping_result.get('success')}")
            print(f"  Total text length: {len(scraping_result.get('total_text', ''))}")
            print(f"  Industry: {scraping_result.get('industry', 'Not detected')}")

        if scraping_result and scraping_result.get('success'):
            scraped_data = scraping_result.get('total_text', '')
            industry = scraping_result.get('industry', '')
            has_web_data = True
            print(f"  ✓ Using scraped data: {len(scraped_data)} characters")
            print(f"  ✓ Industry: {industry}")

            # IMPORTANT: Update company name with the properly extracted name from HTML
            # This ensures we use "CW Network" instead of "Cwtv" throughout the report
            if scraping_result.get('company_name'):
                extracted_name = scraping_result.get('company_name')
                original_name = st.session_state.user_info.get('company_name', '')
                if extracted_name != original_name:
                    print(f"  ✓ Updating company name: '{original_name}' → '{extracted_name}'")
                    st.session_state.user_info['company_name'] = extracted_name
                else:
                    print(f"  ✓ Company name unchanged: '{extracted_name}'")
        else:
            print(f"  ⚠ No valid scraped data available")

        # Wait for Tavily search to complete (if running)
        step_start = time.time()
        tavily_content = ""
        tavily_sources = []

        print(f"\n🔍 Checking Tavily thread status...")
        print(f"  Tavily thread exists: {st.session_state.tavily_thread is not None}")

        if st.session_state.tavily_thread:
            print(f"  Thread is alive: {st.session_state.tavily_thread.is_alive()}")
            print(f"  Has tavily_result attr: {hasattr(st.session_state.tavily_thread, 'tavily_result')}")

            if st.session_state.tavily_thread.is_alive():
                print(f"\n⏳ Waiting for Tavily background search to complete...")
                # Increased timeout: Tavily makes 2 queries with multiple API calls
                st.session_state.tavily_thread.join(timeout=30)

                # Check if still alive after timeout
                if st.session_state.tavily_thread.is_alive():
                    print(f"  ⚠ Tavily still running after 30s, waiting 15s more...")
                    st.session_state.tavily_thread.join(timeout=15)

            # Get result from thread
            if hasattr(st.session_state.tavily_thread, 'tavily_result'):
                tavily_result = st.session_state.tavily_thread.tavily_result
                print(f"  Tavily result: {tavily_result}")
                if tavily_result.get('success'):
                    tavily_content = tavily_result.get('content', '')
                    tavily_sources = tavily_result.get('sources', [])
                    print(f"  ✓ Retrieved Tavily results: {len(tavily_sources)} sources, {len(tavily_content)} chars")
                else:
                    error = tavily_result.get('error', 'Unknown')
                    print(f"  ⚠ Tavily search failed: {error}")
            else:
                print(f"  ⚠ No tavily_result attribute on thread (Tavily did not complete in time)")
        else:
            print(f"  ⚠ No Tavily thread was started")

        print(f"⏱️  Tavily thread joined: {time.time() - step_start:.2f}s")

        # Combine scraped data with Tavily results
        combined_data = scraped_data
        if tavily_content:
            combined_data += f"\n\n=== EXTERNAL SOURCES ===\n\n{tavily_content}"
            print(f"  ✓ Combined data: {len(combined_data)} characters")

        # Analyze with LLM (NO Tavily search, NO industry extraction - both already done)
        step_start = time.time()
        print(f"\n🤖 Starting LLM analysis...")
        analysis_result = analyze_company(
            company_name=st.session_state.user_info['company_name'],
            questionnaire_answers=questionnaire_answers,
            questionnaire_score=questionnaire_score,
            scraped_data=combined_data,  # Already includes Tavily results
            gemini_api_key=config['gemini_api_key'],
            tavily_api_key=None,  # Don't search again - already done in background
            has_web_data=has_web_data,
            domain=st.session_state.user_info.get('domain', ''),
            industry=industry,  # Pass pre-extracted industry
            tavily_sources=tavily_sources  # Pass pre-fetched Tavily sources
        )
        print(f"⏱️  LLM analysis completed: {time.time() - step_start:.2f}s")

        # Prepare data for storage
        step_start = time.time()
        final_data = {
            **st.session_state.user_info,
            **analysis_result
        }

        # Debug: Check tavily_sources
        print(f"\n📊 Final data check:")
        print(f"  'tavily_sources' in final_data: {'tavily_sources' in final_data}")
        print(f"  Tavily sources count: {len(final_data.get('tavily_sources', []))}")
        if final_data.get('tavily_sources'):
            print(f"  First source: {final_data['tavily_sources'][0].get('title', 'No title')}")

        # Add scraped pages info if available
        if scraping_result and scraping_result.get('pages_scraped'):
            final_data['scraped_pages'] = scraping_result.get('pages_scraped', [])

        print(f"⏱️  Data prepared: {time.time() - step_start:.2f}s")

        # Store results and data for Google Sheets (save later, after showing results)
        st.session_state.final_results = final_data
        st.session_state.questionnaire_answers = questionnaire_answers
        st.session_state.config = config
        st.session_state.sheets_saved = False  # Flag to save in background

        print(f"\n⏱️  TOTAL TIME: {time.time() - start_time:.2f}s\n")
        print(f"  → Moving to results display (Google Sheets save will happen in background)")

    # Move to results stage (show results immediately, save sheets later)
    st.session_state.stage = 'results'
    st.rerun()


def display_results():
    """Display final results"""
    # CRITICAL: Scroll to top FIRST before any content renders
    # Use multiple aggressive methods to ensure scroll works
    scroll_key = f"scroll_{st.session_state.get('results_render_count', 0)}"

    # Method 1: HTML anchor at absolute top
    st.markdown(f'<div id="top-anchor-{scroll_key}"></div>', unsafe_allow_html=True)

    # Method 2: Aggressive JavaScript with longer retry intervals
    st.markdown(f"""
    <script>
        // Ultra-aggressive scroll to top - execute multiple ways
        (function() {{
            let scrollAttempts = 0;
            const maxAttempts = 20;

            const scrollToTop = () => {{
                scrollAttempts++;
                try {{
                    // Get all possible scroll containers
                    const mainSection = window.parent.document.querySelector('section.main');
                    const appView = window.parent.document.querySelector('[data-testid="stAppViewContainer"]');
                    const mainBlock = window.parent.document.querySelector('.main .block-container');

                    // Scroll main section (primary container)
                    if (mainSection) {{
                        mainSection.scrollTop = 0;
                        mainSection.scrollTo({{top: 0, behavior: 'instant'}});
                    }}

                    // Scroll app view container
                    if (appView) {{
                        appView.scrollTop = 0;
                        appView.scrollTo({{top: 0, behavior: 'instant'}});
                    }}

                    // Scroll block container
                    if (mainBlock) {{
                        mainBlock.scrollTop = 0;
                        mainBlock.scrollTo({{top: 0, behavior: 'instant'}});
                    }}

                    // Scroll window and document
                    window.parent.scrollTo({{top: 0, behavior: 'instant'}});
                    window.parent.document.documentElement.scrollTop = 0;
                    window.parent.document.body.scrollTop = 0;

                    // Check if we're at top
                    const isAtTop = (mainSection?.scrollTop || 0) === 0;
                    if (isAtTop && scrollAttempts >= 3) {{
                        console.log('✓ Scrolled to top successfully');
                        return true; // Stop retrying
                    }}
                }} catch(e) {{
                    console.log('Scroll attempt ' + scrollAttempts + ' error:', e);
                }}
                return false; // Keep retrying
            }};

            // Execute immediately and repeatedly
            scrollToTop();
            const intervals = [0, 10, 50, 100, 150, 200, 300, 400, 500, 600, 800, 1000, 1200, 1500, 2000];
            intervals.forEach(delay => {{
                setTimeout(() => {{
                    if (scrollAttempts < maxAttempts) {{
                        scrollToTop();
                    }}
                }}, delay);
            }});
        }})();
    </script>
    """, unsafe_allow_html=True)

    # Increment render count
    if 'results_render_count' not in st.session_state:
        st.session_state.results_render_count = 0
    st.session_state.results_render_count += 1

    results = st.session_state.final_results

    # Save to Google Sheets in background (after UI is rendered)
    if not st.session_state.get('sheets_saved', False):
        import threading

        # Capture config and questionnaire_answers BEFORE creating the thread
        # Background threads cannot access st.session_state
        saved_config = st.session_state.get('config', {})
        saved_questionnaire_answers = st.session_state.get('questionnaire_answers', [])

        def save_sheets_background(config, questionnaire_answers):
            """Background thread to save to Google Sheets"""
            try:
                print(f"\n💾 [Background] Saving to Google Sheets...")
                success, message = save_to_google_sheets(results, config, questionnaire_answers)

                if success:
                    print(f"  ✓ [Background] {message}")
                else:
                    print(f"  ✗ [Background] {message}")
            except Exception as e:
                print(f"  ✗ [Background] Google Sheets save error: {str(e)}")

        # Start background thread with captured values
        sheets_thread = threading.Thread(
            target=save_sheets_background,
            args=(saved_config, saved_questionnaire_answers)
        )
        sheets_thread.daemon = True
        sheets_thread.start()

        # Mark as started (don't start multiple threads)
        st.session_state.sheets_saved = True

    # Logo
    st.markdown("""
    <div class="logo-container">
        <img src="https://databeat.io/wp-content/uploads/2025/05/DataBeat-Mediamint-Logo-1-1.png" class="logo-img" alt="DataBeat Logo">
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="main-header">AI Readiness and Maturity Report</div>', unsafe_allow_html=True)
    st.markdown(f"<div class='sub-header'>{results['company_name']}</div>", unsafe_allow_html=True)

    st.markdown("---")

    # Main Score Display - Final Score and Maturity on same line (narrower)
    col_left, col1, col2, col_right = st.columns([1, 2, 2, 1])

    with col1:
        # Only show score breakdown if web search was successful (web_score > 0)
        breakdown_html = ""
        if results['web_score'] > 0:
            breakdown_html = f"<p style=\"color: #B8BDCC; font-size: 0.85rem; margin: 0;\">Questionnaire: {results['questionnaire_score']}/100 | Web Search: {results['web_score']}/100</p>"

        st.markdown(f"""
        <div style="text-align: center; padding: 30px 20px; background: linear-gradient(135deg, #202A44 0%, #344266 100%); border-radius: 8px; box-shadow: 0 2px 6px rgba(32,42,68,0.2); height: 180px; display: flex; flex-direction: column; justify-content: center;">
            <h1 style="color: white; font-size: 3.5rem; margin: 0;">{results['final_score']}/100</h1>
            <p style="color: #E8EAF0; font-size: 1.2rem; margin: 10px 0 5px 0; font-weight: 600;">Final Score</p>
            {breakdown_html}
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div style="text-align: center; padding: 30px 20px; background: linear-gradient(135deg, #202A44 0%, #344266 100%); border-radius: 8px; box-shadow: 0 2px 6px rgba(32,42,68,0.2); height: 180px; display: flex; flex-direction: column; justify-content: center;">
            <h1 style="color: white; font-size: 3.5rem; margin: 0; font-weight: 700;">{results['maturity_tag']}</h1>
            <p style="color: #E8EAF0; font-size: 1.2rem; margin: 10px 0 0 0; font-weight: 600;">Maturity Level</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Comprehensive Assessment CTA - Compact and centered
    col_left2, col_cta, col_right2 = st.columns([1, 3, 1])
    with col_cta:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #E8F0FF 0%, #D4E4FF 100%); padding: 25px; border-radius: 8px; border: 1px solid #202A44; box-shadow: 0 2px 6px rgba(32,42,68,0.15); text-align: center; margin: 10px 0;">
            <h2 style="color: #202A44; margin: 0 0 20px 0; font-size: 1.6rem;">🎯 Want a More Comprehensive Assessment?</h2>
            <a href="https://ai-maturity.streamlit.app/" target="_blank" style="background: #202A44; color: #FFD700; padding: 14px 35px; border-radius: 8px; text-decoration: none; font-weight: 600; font-size: 1.05rem; display: inline-block; box-shadow: 0 2px 4px rgba(32,42,68,0.2);">
                <i>DataBeat's detailed questionnaire</i> →
            </a>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    # Executive Summary
    st.markdown("### 📄 Executive Summary")
    st.markdown(f'<div class="result-card">{results["summary"]}</div>', unsafe_allow_html=True)

    # Strengths and Opportunities side by side
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 💪 Key Strengths")
        for idx, strength in enumerate(results['strengths'], 1):
            st.markdown(f"**{idx}.** {strength}")

    with col2:
        st.markdown("### 🎯 Growth Opportunities")
        for idx, opportunity in enumerate(results['opportunities'], 1):
            st.markdown(f"**{idx}.** {opportunity}")

    st.markdown("---")

    # Implementation Roadmap
    # Debug: Check if roadmap exists
    print(f"\n📋 Roadmap Debug:")
    print(f"  'roadmap' in results: {'roadmap' in results}")
    print(f"  results.get('roadmap'): {results.get('roadmap')}")
    print(f"  Roadmap length: {len(results.get('roadmap', []))}")

    if 'roadmap' in results and results.get('roadmap'):
        st.markdown("### 📋 Implementation Roadmap")
        st.markdown("*A phased approach to advance your AI maturity*")
        st.markdown("<br>", unsafe_allow_html=True)

        for phase in results['roadmap']:
            phase_name = phase.get('name', 'Phase')
            timeframe = phase.get('timeframe', '')
            initiatives = phase.get('initiatives', [])

            # Phase header with navy blue color
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, #202A44 0%, #344266 100%); padding: 15px 20px; border-radius: 8px 8px 0 0; margin-top: 15px;">
                <h4 style="color: white; margin: 0; font-size: 1.2rem;">{phase_name}</h4>
                <p style="color: #E8EAF0; margin: 5px 0 0 0; font-size: 0.9rem;">{timeframe}</p>
            </div>
            """, unsafe_allow_html=True)

            # Initiatives with light blue background
            initiatives_html = ""
            for idx, initiative in enumerate(initiatives, 1):
                initiatives_html += f"<div style='padding: 8px 0; border-bottom: 1px solid #E8F0FF;'><strong style='color: #202A44;'>├─</strong> {initiative}</div>"

            st.markdown(f"""
            <div style="background: #F8FAFF; padding: 15px 20px; border-radius: 0 0 8px 8px; border: 1px solid #D4E4FF; border-top: none;">
                {initiatives_html}
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")

    # Sources side by side
    col1, col2 = st.columns(2)

    with col1:
        # Scraped Pages
        if 'scraped_pages' in results and results.get('scraped_pages'):
            st.markdown("### 🌐 Pages Analyzed")
            for idx, page_info in enumerate(results['scraped_pages'], 1):
                page_url = page_info.get('url', '')
                page_title = page_info.get('title', 'Page')
                st.markdown(f"{idx}. [{page_title}]({page_url})")

    with col2:
        # Tavily Sources
        if 'tavily_sources' in results and results.get('tavily_sources'):
            st.markdown("### 📚 Other Sources")
            for idx, source_info in enumerate(results['tavily_sources'], 1):
                source_url = source_info.get('url', '')
                source_title = source_info.get('title', 'Source')
                st.markdown(f"{idx}. [{source_title}]({source_url})")

    st.markdown("---")

    # Generate and download PDF report
    pdf_bytes = generate_pdf_report(results)

    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        st.download_button(
            label="📥 Download PDF Report",
            data=pdf_bytes,
            file_name=f"AI_Maturity_Report_{results['company_name'].replace(' ', '_')}.pdf",
            mime="application/pdf",
            use_container_width=True,
            type="primary"
        )

    st.markdown("<br>", unsafe_allow_html=True)

def main():
    """Main application"""
    initialize_session_state()

    if st.session_state.stage == 'input':
        display_input_form()

    elif st.session_state.stage == 'questionnaire':
        display_questionnaire()

    elif st.session_state.stage == 'processing':
        process_and_display_results()

    elif st.session_state.stage == 'results':
        display_results()


if __name__ == "__main__":
    main()
