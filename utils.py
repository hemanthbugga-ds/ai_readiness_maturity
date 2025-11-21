"""
Utility functions for AI Maturity Assessment
Includes Google Sheets integration with 'new_workflow' sheet
"""
import os
import json
from datetime import datetime
from typing import Dict, List
import gspread
from google.oauth2.service_account import Credentials
import streamlit as st


def load_config() -> Dict:
    """
    Load configuration from Streamlit secrets or environment variables

    Returns:
        Dict with API keys and configuration
    """
    config = {}

    # Try Streamlit secrets first (for deployment)
    try:
        if hasattr(st, 'secrets') and len(st.secrets) > 0:
            config['gemini_api_key'] = st.secrets.get('GEMINI_API_KEY', '')
            config['tavily_api_key'] = st.secrets.get('TAVILY_API_KEY', '')
            config['spreadsheet_id'] = st.secrets.get('SPREADSHEET_ID', '')

            # Google Sheets credentials
            if 'GOOGLE_SHEETS_CREDENTIALS' in st.secrets:
                config['google_credentials'] = dict(st.secrets['GOOGLE_SHEETS_CREDENTIALS'])
            else:
                config['google_credentials'] = None

            print(f"✓ Loaded config from Streamlit secrets:")
            print(f"  - GEMINI_API_KEY: {'✓' if config['gemini_api_key'] else '✗'}")
            print(f"  - TAVILY_API_KEY: {'✓' if config['tavily_api_key'] else '✗'}")
            print(f"  - SPREADSHEET_ID: {config['spreadsheet_id'][:20] if config['spreadsheet_id'] else '✗'}")
            print(f"  - GOOGLE_CREDENTIALS: {'✓' if config['google_credentials'] else '✗'}")
            return config
    except Exception as e:
        print(f"  ⚠ Failed to load Streamlit secrets: {e}")

    # Fall back to environment variables (for local development)
    from dotenv import load_dotenv
    load_dotenv()

    config['gemini_api_key'] = os.getenv('GEMINI_API_KEY', '')
    config['tavily_api_key'] = os.getenv('TAVILY_API_KEY', '')
    config['spreadsheet_id'] = os.getenv('SPREADSHEET_ID', '')

    print(f"✓ Loaded config from .env file:")
    print(f"  - GEMINI_API_KEY: {'✓' if config['gemini_api_key'] else '✗'}")
    print(f"  - TAVILY_API_KEY: {'✓' if config['tavily_api_key'] else '✗'}")
    print(f"  - SPREADSHEET_ID: {config['spreadsheet_id'][:20] if config['spreadsheet_id'] else '✗'}")

    # Try to load Google credentials from file (check multiple locations)
    possible_paths = [
        'google_credentials.json',  # Current directory
        'new_workflow/google_credentials.json',  # In new_workflow folder
        '../google_credentials.json',  # Parent directory
        os.path.join(os.path.dirname(__file__), 'google_credentials.json'),  # Same as this file
        os.path.join(os.path.dirname(__file__), '..', 'google_credentials.json'),  # Parent of this file
    ]

    config['google_credentials'] = None
    for creds_file in possible_paths:
        if os.path.exists(creds_file):
            try:
                with open(creds_file, 'r') as f:
                    config['google_credentials'] = json.load(f)
                print(f"  Loaded Google credentials from: {creds_file}")
                break
            except Exception as e:
                print(f"  Failed to load {creds_file}: {e}")
                continue

    if not config['google_credentials']:
        print(f"  Warning: google_credentials.json not found in any of these locations:")
        for path in possible_paths[:3]:
            print(f"    - {os.path.abspath(path)}")

    return config


def validate_config(config: Dict) -> tuple[bool, str]:
    """
    Validate configuration

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not config.get('gemini_api_key'):
        return False, "Missing GEMINI_API_KEY"

    # Google Sheets is optional - just warn if not configured
    if not config.get('spreadsheet_id') or not config.get('google_credentials'):
        return True, "Warning: Google Sheets not configured - data will not be saved"

    return True, ""


def save_to_google_sheets(data: Dict, config: Dict,
                          questionnaire_data: List[Dict]) -> tuple[bool, str]:
    """
    Save assessment data to Google Sheets in 'new_workflow' sheet

    Args:
        data: Assessment data with scores and report
        config: Configuration with credentials
        questionnaire_data: List of Q&A details [{question, category, answer_label, answer_text, score}, ...]

    Returns:
        Tuple of (success, message)
    """
    try:
        print(f"  📊 save_to_google_sheets called with config keys: {list(config.keys())}")
        print(f"  📊 spreadsheet_id in config: {config.get('spreadsheet_id', 'NOT FOUND')[:30] if config.get('spreadsheet_id') else 'NOT FOUND'}")

        if not config.get('spreadsheet_id'):
            print("  ✗ Missing SPREADSHEET_ID in config")
            return False, "Google Sheets not configured: Missing spreadsheet ID"

        if not config.get('google_credentials'):
            print("  Missing google_credentials in config")
            return False, "Google Sheets not configured: Missing credentials"

        print(f"  Connecting to spreadsheet: {config['spreadsheet_id'][:20]}...")

        # Set up credentials
        scopes = [
            'https://www.googleapis.com/auth/spreadsheets',
            'https://www.googleapis.com/auth/drive'
        ]

        credentials = Credentials.from_service_account_info(
            config['google_credentials'],
            scopes=scopes
        )

        # Open spreadsheet
        client = gspread.authorize(credentials)
        spreadsheet = client.open_by_key(config['spreadsheet_id'])
        print(f"  Connected to spreadsheet: {spreadsheet.title}")

        # Try to get or create 'new_workflow' sheet
        try:
            worksheet = spreadsheet.worksheet('new_workflow')
            print(f"  Found existing worksheet: new_workflow")
        except gspread.exceptions.WorksheetNotFound:
            print(f"  Creating new worksheet: new_workflow")
            # Create new sheet with headers
            worksheet = spreadsheet.add_worksheet(
                title='new_workflow',
                rows=1000,
                cols=40  # Increased for all columns
            )
            headers = [
                'Timestamp',
                'Name',
                'Email',
                'Company Name',
                'Website URL',
                'Industry',
                'Questionnaire Score (0-100)',
                'Web Search Score (0-100)',
                'Final Score (0-100)',
                'Maturity Level',
                'Web Scraper Tokens',
                'Tavily Tokens',
                'LLM Input Tokens',
                'Q1 - Category',
                'Q1 - Question',
                'Q1 - Answer',
                'Q1 - Score',
                'Q2 - Category',
                'Q2 - Question',
                'Q2 - Answer',
                'Q2 - Score',
                'Q3 - Category',
                'Q3 - Question',
                'Q3 - Answer',
                'Q3 - Score',
                'Q4 - Category',
                'Q4 - Question',
                'Q4 - Answer',
                'Q4 - Score',
                'Q5 - Category',
                'Q5 - Question',
                'Q5 - Answer',
                'Q5 - Score',
                'Q6 - Category',
                'Q6 - Question',
                'Q6 - Answer',
                'Q6 - Score',
                'Q7 - Category',
                'Q7 - Question',
                'Q7 - Answer',
                'Q7 - Score',
                'Summary',
                'Strengths',
                'Opportunities'
            ]
            worksheet.append_row(headers)

        # Prepare questionnaire columns (7 questions × 4 columns each)
        qa_cells = []
        for i in range(7):
            if i < len(questionnaire_data):
                qa = questionnaire_data[i]
                qa_cells.extend([
                    qa.get('category', ''),
                    qa.get('question', ''),
                    f"{qa.get('answer_label', '')}. {qa.get('answer_text', '')}",
                    qa.get('score', 0)
                ])
            else:
                qa_cells.extend(['', '', '', ''])

        # Format strengths and opportunities as numbered lists
        strengths_text = '\n'.join([f"{i+1}. {s}" for i, s in enumerate(data.get('strengths', []))])
        opportunities_text = '\n'.join([f"{i+1}. {o}" for i, o in enumerate(data.get('opportunities', []))])

        # Prepare row data
        row = [
            datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            data.get('name', ''),
            data.get('email', ''),
            data.get('company_name', ''),
            data.get('website_url', ''),
            data.get('industry', 'Not available'),
            data.get('questionnaire_score', 0),
            data.get('web_score', 0),
            data.get('final_score', 0),
            data.get('maturity_tag', ''),
            data.get('web_scraper_tokens', 0),
            data.get('tavily_tokens', 0),
            data.get('llm_input_tokens', 0),
            *qa_cells,  # 7 questions × 4 columns = 28 columns
            data.get('summary', ''),
            strengths_text,
            opportunities_text
        ]

        # Append row
        print(f"  Appending row with {len(row)} columns...")
        worksheet.append_row(row)
        print(f"  Row appended successfully")

        return True, "Data saved successfully to 'new_workflow' sheet"

    except Exception as e:
        error_msg = f"Error saving to Google Sheets: {str(e)}"
        print(f"  ✗ {error_msg}")
        return False, error_msg


def get_maturity_badge(tag: str) -> str:
    """Get emoji badge for maturity tag"""
    badges = {
        'Novice': '🌱',
        'Explorer': '🔍',
        'Pacesetter': '🚀',
        'Trailblazer': '⭐'
    }
    return badges.get(tag, '📊')


def get_tag_color(tag: str) -> str:
    """Get color for maturity tag"""
    colors = {
        'Novice': 'red',
        'Explorer': 'orange',
        'Pacesetter': 'blue',
        'Trailblazer': 'green'
    }
    return colors.get(tag, 'gray')


def format_score_display(score: int) -> str:
    """Format score with color coding"""
    if score <= 25:
        color = "🔴"
    elif score <= 50:
        color = "🟡"
    elif score <= 75:
        color = "🔵"
    else:
        color = "🟢"

    return f"{color} **{score}/100**"


def detect_and_remove_subdomain(url: str) -> tuple[str, bool]:
    """
    Detect and remove blacklisted subdomains from URL

    Args:
        url: Full URL or domain

    Returns:
        Tuple of (cleaned_url, was_subdomain_removed)

    Examples:
        "https://login.salesforce.com" → ("https://salesforce.com", True)
        "https://app.databeat.io" → ("https://databeat.io", True)
        "https://www.microsoft.com" → ("https://microsoft.com", True)
        "https://salesforce.com" → ("https://salesforce.com", False)
    """
    from urllib.parse import urlparse, urlunparse

    # Blacklist of common subdomains that should be removed
    SUBDOMAIN_BLACKLIST = [
        'login', 'www', 'app', 'api', 'admin', 'dashboard', 'portal',
        'account', 'my', 'secure', 'auth', 'signin', 'signup', 'console',
        'panel', 'manage', 'support', 'help', 'docs', 'dev', 'staging',
        'beta', 'mail', 'webmail', 'shop', 'store', 'checkout', 'pay',
        'payments', 'billing', 'invoice', 'client', 'customer', 'user',
        'member', 'members', 'demo', 'sandbox', 'test', 'uat', 'preprod',
        'web', 'home', 'main', 'welcome', 'start', 'get', 'go', 'try'
    ]

    try:
        # Parse URL
        parsed = urlparse(url)
        domain = parsed.netloc if parsed.netloc else url

        # Split domain into parts
        parts = domain.split('.')

        # Need at least 3 parts to have a subdomain (e.g., login.salesforce.com)
        if len(parts) < 3:
            return url, False

        # Check if first part is a blacklisted subdomain
        subdomain = parts[0].lower()

        if subdomain in SUBDOMAIN_BLACKLIST:
            # Remove the subdomain
            parent_domain = '.'.join(parts[1:])

            # Reconstruct URL with parent domain
            if parsed.netloc:
                cleaned_parsed = parsed._replace(netloc=parent_domain)
                cleaned_url = urlunparse(cleaned_parsed)
            else:
                cleaned_url = parent_domain

            print(f"  ⚠ Detected blacklisted subdomain '{subdomain}' - using parent domain: {parent_domain}")
            return cleaned_url, True

        return url, False

    except Exception as e:
        print(f"  ⚠ Error detecting subdomain: {e}")
        return url, False


def extract_parent_domain(domain: str) -> str:
    """
    Extract parent domain from a domain string (without subdomain)

    Args:
        domain: Domain string (e.g., "login.salesforce.com")

    Returns:
        Parent domain (e.g., "salesforce.com")

    Examples:
        "login.salesforce.com" → "salesforce.com"
        "app.databeat.io" → "databeat.io"
        "www.microsoft.com" → "microsoft.com"
        "salesforce.com" → "salesforce.com"
    """
    # Remove www. prefix
    domain = domain.replace('www.', '')

    # Split into parts
    parts = domain.split('.')

    # If we have 3+ parts (subdomain.domain.tld), check if first part is blacklisted
    SUBDOMAIN_BLACKLIST = [
        'login', 'app', 'api', 'admin', 'dashboard', 'portal',
        'account', 'my', 'secure', 'auth', 'signin', 'signup', 'console',
        'panel', 'manage', 'support', 'help', 'docs', 'dev', 'staging',
        'beta', 'mail', 'webmail', 'shop', 'store', 'checkout', 'pay',
        'payments', 'billing', 'invoice', 'client', 'customer', 'user',
        'member', 'members', 'demo', 'sandbox', 'test', 'uat', 'preprod',
        'web', 'home', 'main', 'welcome', 'start', 'get', 'go', 'try'
    ]

    if len(parts) >= 3 and parts[0].lower() in SUBDOMAIN_BLACKLIST:
        # Return domain without subdomain
        return '.'.join(parts[1:])

    # Return as-is if no blacklisted subdomain
    return domain


def validate_email(email: str) -> bool:
    """Basic email validation"""
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_url(url: str) -> tuple[bool, str]:
    """
    Validate and normalize URL
    Automatically removes blacklisted subdomains (login, app, admin, etc.)

    Returns:
        Tuple of (is_valid, normalized_url)
    """
    import re
    from urllib.parse import urlparse

    url = url.strip()

    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url

    try:
        result = urlparse(url)
        if not result.netloc:
            return False, "Invalid URL format"

        domain_pattern = r'^[a-zA-Z0-9][a-zA-Z0-9-_.]*\.[a-zA-Z]{2,}$'
        if not re.match(domain_pattern, result.netloc.replace('www.', '')):
            return False, "Invalid domain name"

        # Detect and remove blacklisted subdomains
        cleaned_url, was_cleaned = detect_and_remove_subdomain(url)

        return True, cleaned_url

    except Exception as e:
        return False, f"Invalid URL: {str(e)}"
