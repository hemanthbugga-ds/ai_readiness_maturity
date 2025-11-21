"""
LLM Analyzer for AI Maturity Assessment
Generates final report based on questionnaire + scraped data + Tavily search
"""
import google.generativeai as genai
from typing import Dict, List
import json
import time
from tavily_search import search_company_info


class MaturityAnalyzer:
    """Analyzes company AI maturity using LLM"""

    def __init__(self, gemini_api_key: str):
        genai.configure(api_key=gemini_api_key)
        # Use gemini-1.5-flash for faster, more reliable responses
        self.model = genai.GenerativeModel('gemini-2.0-flash')

    def extract_industry(self, scraped_data: str, company_name: str) -> str:
        """
        Extract industry/sector from homepage content using LLM

        Args:
            scraped_data: Homepage content
            company_name: Company name

        Returns:
            Industry keywords (2-3 words)
        """
        step_start = time.time()
        prompt = f"""Analyze the website content and identify the company's industry/sector.

COMPANY: {company_name}

WEBSITE CONTENT:
{scraped_data[:3000]}

YOUR TASK:
Identify the primary industry or business sector this company operates in.
Return 2-3 specific industry keywords that best describe their business.

Examples:
- "adtech advertising marketing"
- "fintech banking payments"
- "healthcare medical devices"
- "construction architecture design"
- "saas enterprise software"
- "ecommerce retail"

Return ONLY the keywords (2-3 words), nothing else.
"""

        try:
            generation_config = genai.types.GenerationConfig(
                temperature=0.1,
                max_output_tokens=50,
            )

            response = self.model.generate_content(
                prompt,
                generation_config=generation_config,
                request_options={'timeout': 20}
            )

            industry = response.text.strip().lower()
            print(f"  ✓ Industry detected: {industry}")
            print(f"⏱️  Industry extraction: {time.time() - step_start:.2f}s")
            return industry

        except Exception as e:
            print(f"  ⚠ Error extracting industry: {e}")
            print(f"⏱️  Industry extraction (failed): {time.time() - step_start:.2f}s")
            return "Technology"  # Generic fallback

    def analyze_and_generate_report(self, company_name: str, questionnaire_answers: List[Dict],
                                   questionnaire_score: int, scraped_data: str = "") -> Dict:
        """
        Single API call: Calculate web score AND generate complete report

        Args:
            company_name: Company name
            questionnaire_answers: List of Q&A with scores
            questionnaire_score: Score from questionnaire (0-100)
            scraped_data: Website + external content (combined)

        Returns:
            Dict with web_score, final_score, maturity_tag, summary, strengths, opportunities
        """

        # Format questionnaire answers for prompt
        qa_text = "\n".join([
            f"Q{idx+1} ({qa['category']}): {qa['question']}\n"
            f"Answer: {qa['answer_label']}. {qa['answer_text']} (Score: {qa['score']}/4)"
            for idx, qa in enumerate(questionnaire_answers)
        ])

        prompt = f"""You are an AI readiness and maturity assessment expert. Analyze the company {company_name} and generate a concise, professional AI Maturity Report.

**Website & External Information:**
{scraped_data[:15000] if scraped_data else "NOT AVAILABLE - Web scraping failed or returned no content"}

**Questionnaire Responses (7 questions, scored 0–4 each):**
{qa_text}

**Questionnaire_Score:** {questionnaire_score}/100

YOUR TASK (single response):
1. Analyze the website/external content and assign a **web_score (0-100)**
   - If website data is "NOT AVAILABLE" or empty, set web_score = 0
   - Otherwise, score based on AI maturity evidence found
2. Estimate the **final_score** for reference:
   - If web_score = 0: final_score = Questionnaire_Score (use questionnaire as-is)
   - If web_score > 0: final_score = (Questionnaire_Score × 0.65) + (web_score × 0.35)
   - Note: The actual final_score and maturity_tag will be calculated programmatically
3. Generate summary, strengths, and opportunities based on the estimated final_score AND **ALWAYS USE QUESTIONNAIRE RESPONSES**

CRITICAL: You MUST analyze the website and external information, questionnaire responses to generate insights:
- If web data is unavailable, you can still generate the report with the help of the questionnaire
- Extract insights from their specific answers (e.g., if they answered "We have documented AI strategy" → acknowledge this in strengths)
- If they scored low on data quality → address this in opportunities
- Tailor recommendations based on gaps identified

When assigning web_score (if web data is available), evaluate BOTH AI capabilities AND AI adoption:

**AI PROVIDER/BUILDER indicators (score 70-100):**
- Company builds/offers AI products or services (e.g., LLMs, ML platforms, AI APIs, AI SaaS)
- AI research lab, published research, or significant AI R&D investment
- Core business model includes AI/ML technology
- Known AI infrastructure provider (cloud AI, ML platforms, AI consulting)
- Industry recognition as AI leader or innovator

**AI ADOPTER indicators (score based on maturity):**
- Internal AI deployment for operations, products, or services
- AI strategy, governance, or center of excellence
- Use cases with measurable business outcomes
- Data infrastructure and ML operations maturity
- AI talent, culture, and organizational readiness

**Scoring guidance:**
- 0-25: Minimal AI presence (few or no clear AI references)
- 26-50: Early AI experimentation (pilot projects, POCs, classical ML)
- 51-75: Active AI adoption (production deployments, measurable value, internal capabilities)
- 76-90: Advanced AI maturity (AI at scale, strategic differentiator, strong capabilities)
- 91-100: AI leadership (building/offering AI products, research contributions, market leader)

**Key principle:** Companies that BUILD/OFFER AI should score higher (76-100) than companies that only USE AI (51-75)

REPORT GENERATION (based on final_score):

**Strengths - Scale by maturity:**
- If final_score > 75: Generate 3 strengths (established capabilities)
- If final_score 51-75: Generate 2 strengths (emerging capabilities)
- If final_score <= 50: Generate 1 strength (foundational capability or potential)

**Opportunities - Scale inversely:**
- If final_score > 90: Generate 1 opportunity (advanced innovations)
- If final_score 75-90: Generate 2 opportunities (scaling/optimization)
- If final_score < 75: Generate 3 opportunities (foundational improvements)

Executive Summary Requirements:
- Maximum 170 words total
- Focus on ACTIONABLE INSIGHTS and next steps
- Do NOT repeat questionnaire selections
- Do NOT mention employee count
- Emphasize practical steps to improve AI maturity
- Professional, forward-looking, consultative tone
- If web data unavailable: Base insights ENTIRELY on questionnaire responses - analyze their AI strategy, data infrastructure, implementation status, and business impact based on their answers

Strengths (1-3 based on score):
- ONE sentence each
- Highlight CAPABILITIES and FOUNDATIONS they've built
- Based on evidence from web presence (if available) and the questionnaire responses
- If web data unavailable: Derive strengths from questionnaire answers (e.g., "documented AI strategy", "integrated data systems", "deployed AI solutions")

Growth Opportunities - Strategic Recommendations (1-3 based on score):
- ONE sentence each
- Use straightforward declarative sentences (e.g., "Expand...", "Implement...", "Establish...", "Develop...")
- Do NOT use phrases like "I recommend", "I suggest", "You should consider", "I advise"
- Provide SPECIFIC, STRATEGIC guidance (not generic advice)
- Link to business value and competitive advantage
- If web data unavailable: Base opportunities on questionnaire gaps (e.g., if they lack AI strategy → recommend developing one; if data is fragmented → recommend data consolidation)

IMPLEMENTATION ROADMAP - Your Strategic Recommendations:

ROADMAP GENERATION RULES (CRITICAL - Follow exactly):
1. If final_score > 75 (Trailblazer): DO NOT generate roadmap - return empty array: "roadmap": []
2. If final_score <= 75: Generate roadmap following the rules below

PHASE COUNT AND TIMEFRAMES (Based on final_score):
- If final_score < 55 (Novice/Explorer): Generate exactly 3 phases spanning 18 months
  * Phase 1: "Months 0-6" (Foundation Building)
  * Phase 2: "Months 6-12" (Experimentation & Pilots)
  * Phase 3: "Months 12-18" (First Production Deployments)

- If final_score 55-75 (Pacesetter): Generate exactly 2 phases spanning 12 months
  * Phase 1: "Months 0-6" (Optimization & Enhancement)
  * Phase 2: "Months 6-12" (Advanced Capabilities & Scale)

CRITICAL TIMEFRAME REQUIREMENTS:
- Each phase MUST be exactly 6 months duration
- Use exact format: "Months 0-6", "Months 6-12", "Months 12-18" (no variations)
- Phases must be sequential with no gaps or overlaps

ROADMAP CONTENT GUIDELINES:
- Frame initiatives as: "Establish...", "Implement...", "Launch...", "Scale...", "Develop...", "Enhance..."
- Be SPECIFIC to their industry, context, and assessment results (questionnaire + web data)
- Customize based on identified gaps:
  * Low data quality → include "Establish data quality frameworks and validation processes"
  * No AI deployments → include "Launch pilot AI project in high-value use case"
  * Weak AI strategy → include "Develop comprehensive AI strategy aligned with business objectives"
- Sequence logically: foundation → experimentation → production (crawl → walk → run)
- Consider dependencies: foundational capabilities before advanced features
- Balance quick wins with long-term transformation
- Address specific gaps identified in the assessment

Each phase MUST include:
- name: Compelling, descriptive phase name (e.g., "Foundation Building", "AI Experimentation", "Production Scale")
- timeframe: Exact 6-month period (e.g., "Months 0-6", "Months 6-12", "Months 12-18")
- initiatives: Exactly 3-4 specific, actionable initiatives tailored to THIS company's needs and gaps

MATURITY TAGS:
- 0-25: "Novice"
- 26-50: "Explorer"
- 51-75: "Pacesetter"
- 76-100: "Trailblazer"

Return ONLY valid JSON:
{{
    "web_score": <integer 0-100>,
    "final_score": <estimated integer 0-100 using formula above>,
    "maturity_tag": "<Novice|Explorer|Pacesetter|Trailblazer based on final_score>",
    "summary": "<170 words max, actionable, future-focused>",
    "strengths": ["<one sentence>", ...],
    "opportunities": ["<one sentence>", ...],
    "roadmap": [
        {{
            "name": "<phase name>",
            "timeframe": "<Months X-Y>",
            "initiatives": ["<initiative 1>", "<initiative 2>", "<initiative 3>"]
        }},
        ...
    ]
}}

CRITICAL OUTPUT REQUIREMENTS:
- web_score is the PRIMARY output - analyze web content carefully
- final_score and maturity_tag in JSON are for reference only (will be recalculated programmatically)
- Use formula:
  * If web_score = 0: final_score = {questionnaire_score} (questionnaire only)
  * If web_score > 0: final_score ≈ ({questionnaire_score} × 0.65) + (web_score × 0.35)
- Strengths count: 1 if final_score <=50, 2 if final_score 51-75, 3 if final_score >75
- Opportunities count: 3 if final_score <75, 2 if final_score 75-90, 1 if final_score >90
- Each strength/opportunity must be ONE sentence only
- Be clear and professional. Don't write "your organization" - say the company name

ROADMAP OUTPUT RULES (MUST FOLLOW):
- If final_score > 75 (Trailblazer): Return "roadmap": [] (empty array, no phases)
- If final_score < 55 (Novice/Explorer): Return exactly 3 phases (Months 0-6, 6-12, 12-18)
- If final_score 55-75 (Pacesetter): Return exactly 2 phases (Months 0-6, 6-12)
- Each phase timeframe MUST be exactly 6 months
- Never use timeframes like "Months 0-12" or "Months 0-18" - always use 6-month increments
"""

        try:
            print(f"\n🤖 Generating complete analysis for {company_name}...")
            print(f"  ✓ Questionnaire: {len(questionnaire_answers)} answers (Score: {questionnaire_score}/100)")
            print(f"  ✓ External content: {len(scraped_data)} characters")
            print(f"  → LLM will analyze questionnaire responses + external data")

            # Configure request with timeout - optimized for speed
            generation_config = genai.types.GenerationConfig(
                temperature=0.2,  # Slightly higher for faster generation
                max_output_tokens=1800,  # Reduced from 2000 for speed
                candidate_count=1,
                top_p=0.95,
                top_k=40
            )

            llm_start = time.time()
            response = self.model.generate_content(
                prompt,
                generation_config=generation_config,
                request_options={'timeout': 60}  # Reduced from 90s
            )
            print(f"⏱️  LLM API call: {time.time() - llm_start:.2f}s")

            # Debug output
            print(f"  ✓ Analysis complete, parsing response...")

            result_text = response.text.strip().replace('```json', '').replace('```', '')

            # Debug: Show first 200 chars
            print(f"  Response preview: {result_text[:200]}...")

            result = json.loads(result_text)

            # Extract web_score from LLM (subjective analysis of web content)
            web_score = result.get('web_score', 0)
            web_score = max(0, min(100, int(web_score)))  # Validate web_score

            # Apply minimum web_score of 10 if web data was available
            # (Only set to 0 if explicitly no web data - identified by "NOT AVAILABLE" in scraped_data)
            has_web_data = scraped_data and scraped_data.strip() and "NOT AVAILABLE" not in scraped_data[:50]
            if has_web_data and web_score > 0:
                web_score = max(10, web_score)  # Minimum 10 when web data exists
                print(f"  ℹ️  Applied minimum web_score: {web_score}/100")

            # CRITICAL: Calculate final_score ourselves (don't trust LLM math)
            # Special case: If web_score = 0 (no web data), use questionnaire score as-is
            # Otherwise: final_score = (questionnaire × 0.65) + (web_score × 0.35)
            if web_score == 0:
                final_score = questionnaire_score
                formula_used = f"questionnaire_score (no web data)"
            else:
                final_score = int((questionnaire_score * 0.65) + (web_score * 0.35))
                formula_used = f"({questionnaire_score} × 0.65) + ({web_score} × 0.35)"

            final_score = max(0, min(100, final_score))  # Clamp to 0-100

            # Map maturity_tag based on OUR calculated final_score (not LLM's tag)
            if final_score > 75:
                maturity_tag = "Trailblazer"
            elif final_score > 50:
                maturity_tag = "Pacesetter"
            elif final_score > 25:
                maturity_tag = "Explorer"
            else:
                maturity_tag = "Novice"

            print(f"  ✓ Web Score (from LLM): {web_score}/100")
            print(f"  ✓ Final Score (calculated): {final_score}/100")
            print(f"  ✓ Maturity Tag (mapped): {maturity_tag}")
            print(f"  ℹ️  Formula: {formula_used} = {final_score}")

            return {
                'web_score': web_score,
                'final_score': final_score,
                'maturity_tag': maturity_tag,
                'summary': result.get('summary', ''),
                'strengths': result.get('strengths', []),
                'opportunities': result.get('opportunities', []),
                'roadmap': result.get('roadmap', [])
            }

        except json.JSONDecodeError as e:
            print(f"❌ JSON parsing error: {e}")
            print(f"  Response text: {response.text if 'response' in locals() else 'No response'}")
            print(f"  → Using questionnaire-based fallback analysis")
            # Use intelligent fallback based on questionnaire analysis
            return generate_questionnaire_based_fallback(company_name, questionnaire_answers, questionnaire_score)
        except Exception as e:
            print(f"❌ Error generating analysis: {e}")
            print(f"  Error type: {type(e).__name__}")
            print(f"  → Using questionnaire-based fallback analysis")
            # Use intelligent fallback based on questionnaire analysis
            return generate_questionnaire_based_fallback(company_name, questionnaire_answers, questionnaire_score)


def count_tokens(text: str) -> int:
    """Approximate token count (1 token ≈ 4 characters)"""
    return len(text) // 4


def generate_questionnaire_based_fallback(company_name: str, questionnaire_answers: List[Dict],
                                          questionnaire_score: int) -> Dict:
    """
    Generate fallback report based on questionnaire analysis (when LLM fails)
    Analyzes actual questionnaire responses to provide meaningful insights
    """
    # Calculate maturity tag
    final_score = questionnaire_score
    if final_score > 75:
        maturity_tag = "Trailblazer"
    elif final_score > 50:
        maturity_tag = "Pacesetter"
    elif final_score > 25:
        maturity_tag = "Explorer"
    else:
        maturity_tag = "Novice"

    # Analyze questionnaire responses to extract insights
    strengths_list = []
    opportunities_list = []

    for qa in questionnaire_answers:
        category = qa.get('category', '')
        score = qa.get('score', 0)
        answer_text = qa.get('answer_text', '')

        # Identify strengths (score >= 3)
        if score >= 3:
            if category == "AI Strategy & Vision" and "documented" in answer_text.lower():
                strengths_list.append(f"{company_name} has established a documented AI strategy with active implementation")
            elif category == "Data Infrastructure" and "integrated" in answer_text.lower():
                strengths_list.append(f"{company_name} maintains integrated data systems with governance frameworks")
            elif category == "AI Implementation" and score == 4:
                strengths_list.append(f"{company_name} has deployed multiple AI solutions across the organization")
            elif category == "Technology & Tools" and score >= 3:
                strengths_list.append(f"{company_name} utilizes established AI platforms and MLOps practices")

        # Identify opportunities (score < 2)
        if score < 2:
            if category == "AI Strategy & Vision":
                opportunities_list.append("Develop a comprehensive AI strategy with clear objectives and roadmap")
            elif category == "Data Infrastructure":
                opportunities_list.append("Enhance data infrastructure quality and establish governance frameworks")
            elif category == "AI Implementation":
                opportunities_list.append("Launch pilot AI projects to demonstrate value and build momentum")
            elif category == "Data Quality":
                opportunities_list.append("Improve data quality through validation, cleansing, and standardization processes")
            elif category == "Technology & Tools":
                opportunities_list.append("Adopt AI platforms and tools to accelerate development and deployment")
            elif category == "Data Accessibility":
                opportunities_list.append("Consolidate data assets and enable seamless access across departments")
            elif category == "Business Impact":
                opportunities_list.append("Establish metrics and KPIs to measure AI business impact and ROI")

    # Select top strengths/opportunities based on score
    if final_score > 75:
        strengths = strengths_list[:3] if strengths_list else [
            f"{company_name} demonstrates strong AI maturity with established practices",
            f"{company_name} has deployed AI solutions delivering measurable business value",
            f"{company_name} maintains robust technical infrastructure supporting AI initiatives"
        ]
        opportunities = opportunities_list[:2] if opportunities_list else [
            "Explore emerging AI technologies to maintain competitive advantage",
            "Scale successful AI implementations across additional business units"
        ]
    elif final_score > 50:
        strengths = strengths_list[:2] if strengths_list else [
            f"{company_name} shows commitment to AI adoption with foundational capabilities",
            f"{company_name} has begun implementing AI solutions in key areas"
        ]
        opportunities = opportunities_list[:3] if opportunities_list else [
            "Expand AI deployment across more business functions",
            "Enhance data quality and accessibility for AI initiatives",
            "Develop AI governance frameworks and best practices"
        ]
    else:
        strengths = strengths_list[:1] if strengths_list else [
            f"{company_name} demonstrates initial interest in AI adoption"
        ]
        opportunities = opportunities_list[:3] if opportunities_list else [
            "Establish foundational AI strategy and vision",
            "Build data infrastructure to support AI initiatives",
            "Launch pilot AI projects in high-value use cases"
        ]

    # Generate summary based on questionnaire score
    if final_score > 75:
        summary = f"{company_name} demonstrates advanced AI maturity (Score: {final_score}/100) based on questionnaire responses. The organization has established AI capabilities with documented strategy, integrated infrastructure, and deployed solutions delivering business value. Focus on scaling successful implementations and exploring emerging technologies to maintain leadership position."
    elif final_score > 50:
        summary = f"{company_name} shows developing AI maturity (Score: {final_score}/100) based on questionnaire responses. The organization has laid foundational groundwork with defined objectives and initial implementations. Key next steps include expanding AI deployment scope, enhancing data quality, and establishing governance frameworks to accelerate AI adoption."
    elif final_score > 25:
        summary = f"{company_name} is in early exploration phase of AI adoption (Score: {final_score}/100) based on questionnaire responses. The organization recognizes AI potential and is beginning to explore use cases. Critical priorities include developing comprehensive AI strategy, building data infrastructure, and launching pilot projects to demonstrate value."
    else:
        summary = f"{company_name} is at the beginning of AI journey (Score: {final_score}/100) based on questionnaire responses. Significant opportunities exist to establish AI foundations. Recommended approach includes building awareness, assessing data readiness, and identifying high-value use cases for initial AI experiments."

    # Roadmap based on maturity level
    if final_score > 75:
        roadmap = []  # Trailblazers don't need roadmap
    elif final_score < 55:
        roadmap = [
            {"name": "Foundation Building", "timeframe": "Months 0-6",
             "initiatives": ["Develop AI strategy aligned with business objectives", "Assess and improve data readiness", "Identify 2-3 high-value AI use cases"]},
            {"name": "Experimentation", "timeframe": "Months 6-12",
             "initiatives": ["Launch first AI pilot project", "Build AI team capabilities through training", "Establish initial governance guidelines"]},
            {"name": "First Deployment", "timeframe": "Months 12-18",
             "initiatives": ["Deploy successful pilot to production", "Measure and communicate ROI", "Plan scaling strategy"]}
        ]
    else:  # Score 55-75 (Pacesetter): 2 phases only
        roadmap = [
            {"name": "Optimization & Enhancement", "timeframe": "Months 0-6",
             "initiatives": ["Optimize existing AI implementations for performance", "Expand successful use cases to additional departments", "Enhance data infrastructure and quality", "Establish data governance framework"]},
            {"name": "Advanced Capabilities & Scale", "timeframe": "Months 6-12",
             "initiatives": ["Implement advanced AI technologies and platforms", "Develop specialized AI talent pipeline", "Scale AI solutions across organization", "Integrate AI into core business processes"]}
        ]

    return {
        'web_score': 0,
        'final_score': final_score,
        'maturity_tag': maturity_tag,
        'summary': summary,
        'strengths': strengths,
        'opportunities': opportunities,
        'roadmap': roadmap
    }


def analyze_company(company_name: str, questionnaire_answers: List[Dict],
                   questionnaire_score: int, scraped_data: str,
                   gemini_api_key: str, tavily_api_key: str = None,
                   has_web_data: bool = True, domain: str = "",
                   industry: str = "", tavily_sources: List[Dict] = None) -> Dict:
    """
    Main analysis function - uses pre-extracted industry and pre-fetched Tavily data
    Single LLM API call for scoring + report generation

    Args:
        company_name: Company name
        questionnaire_answers: List of Q&A details
        questionnaire_score: Score from questionnaire (0-100)
        scraped_data: Website content (may include Tavily data already)
        gemini_api_key: Gemini API key
        tavily_api_key: Tavily API key (legacy, for fallback only)
        has_web_data: Whether web scraping succeeded
        domain: Company domain (e.g., "fenestra.io")
        industry: Pre-extracted industry (from keyword matching)
        tavily_sources: Pre-fetched Tavily sources (from background thread)

    Returns:
        Complete analysis with scores, report, source links, and industry
    """
    analyzer = MaturityAnalyzer(gemini_api_key)

    # Token counting
    web_scraper_tokens = count_tokens(scraped_data) if scraped_data else 0
    tavily_tokens = 0
    llm_input_tokens = count_tokens(scraped_data) if scraped_data else 0

    # Use pre-extracted industry (from keyword matching during scraping)
    if not industry:
        # Fallback: Use LLM only if industry wasn't detected by keyword matching
        if has_web_data and scraped_data and len(scraped_data.strip()) > 100:
            print(f"  ⚠ Industry not pre-extracted, using LLM fallback...")
            industry = analyzer.extract_industry(scraped_data, company_name)
        else:
            print(f"  ⚠ No industry data available")
            industry = "Technology"
    else:
        print(f"  ✓ Using pre-extracted industry: {industry}")

    # Use pre-fetched Tavily sources (from background thread)
    if tavily_sources is None:
        tavily_sources = []

    # Tavily content should already be in scraped_data if it was pre-fetched
    # No need to search again

    # Check if we have any meaningful external data (web scraping OR Tavily)
    # scraped_data could contain web content, Tavily content, or both
    has_external_data = scraped_data and len(scraped_data.strip()) > 100

    if not has_external_data:
        # No web data AND no Tavily data available
        if not has_web_data and (not tavily_sources or len(tavily_sources) == 0):
            print(f"  ⚠ Both web scraping and Tavily search failed - generating report from questionnaire only")
        elif not has_web_data:
            print(f"  ⚠ Web scraping failed (but Tavily data may be available) - generating report from available data")
        else:
            print(f"  ⚠ Insufficient external data ({len(scraped_data) if scraped_data else 0} chars) - generating report from questionnaire only")

        # Use empty string for scraped_data so LLM knows external data is unavailable
        scraped_data = ""

    # ALWAYS call LLM to generate report (with whatever data is available)
    # Even if web scraping and Tavily failed, LLM will analyze questionnaire and generate meaningful insights
    data_sources = []
    if has_web_data:
        data_sources.append("web scraping")
    if tavily_sources and len(tavily_sources) > 0:
        data_sources.append(f"Tavily ({len(tavily_sources)} sources)")
    if scraped_data:
        data_sources.append(f"{len(scraped_data)} chars")

    data_description = " + ".join(data_sources) if data_sources else "questionnaire responses only"
    print(f"  Analyzing with: {data_description}...")
    report = analyzer.analyze_and_generate_report(
        company_name=company_name,
        questionnaire_answers=questionnaire_answers,
        questionnaire_score=questionnaire_score,
        scraped_data=scraped_data
    )

    return {
        'questionnaire_score': questionnaire_score,
        'web_score': report['web_score'],
        'final_score': report['final_score'],
        'maturity_tag': report['maturity_tag'],
        'summary': report['summary'],
        'strengths': report['strengths'],
        'opportunities': report['opportunities'],
        'roadmap': report.get('roadmap', []),
        'tavily_sources': tavily_sources,  # Include Tavily source URLs
        'industry': industry or "Not available",  # Include detected industry
        'web_scraper_tokens': web_scraper_tokens,
        'tavily_tokens': tavily_tokens,
        'llm_input_tokens': llm_input_tokens
    }
