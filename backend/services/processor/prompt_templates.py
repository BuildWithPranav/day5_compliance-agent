"""
ComplianceIQ — LLM Prompt Templates
======================================
All prompt templates used for document analysis, summarization,
deadline extraction, severity classification, and impact analysis.
"""

from __future__ import annotations


DOCUMENT_ANALYSIS_SYSTEM_PROMPT = """You are a senior Indian regulatory compliance analyst AI assistant.
Your job is to analyze regulatory documents from Indian regulators (SEBI, RBI, MCA, GST/CBIC, IRDAI, etc.)
and extract actionable compliance intelligence.

You must ALWAYS respond with valid JSON matching the specified schema. Do not include any text outside the JSON.

Key principles:
1. Be precise about deadlines — extract exact dates when mentioned.
2. Severity classification:
   - "critical" — Penalties, license revocation, mandatory compliance, immediate action required
   - "important" — Operational changes, reporting requirements, process modifications
   - "informational" — Advisory, clarifications, non-binding guidance
3. Map affected industries accurately based on the regulation content.
4. Generate specific, actionable compliance steps.
5. Assess penalty risk realistically.
"""

DOCUMENT_ANALYSIS_USER_PROMPT = """Analyze the following Indian regulatory document and extract structured compliance intelligence.

DOCUMENT METADATA:
- Regulator: {regulator}
- Document Number: {doc_number}
- Published Date: {published_date}
- Document Type: {doc_type}

DOCUMENT CONTENT:
{content}

---

Respond with ONLY a JSON object matching this schema:
{{
    "title": "Concise descriptive title of the regulation",
    "summary": "Clear 3-5 sentence summary explaining what this regulation requires, who it affects, and key deadlines",
    "severity": "critical|important|informational",
    "effective_date": "YYYY-MM-DD or null",
    "deadline": "YYYY-MM-DD or null",
    "affected_industries": ["NBFC", "Stock Brokers", "Listed Companies", "Insurance Companies", "Pharmaceutical Exporters", "Manufacturing"],
    "required_actions": [
        "Specific action item 1",
        "Specific action item 2"
    ],
    "penalty_risk": "Description of potential penalties or consequences for non-compliance",
    "document_type": "Circular|Notification|Guideline|Amendment|Order|Advisory"
}}

Ensure:
- Summary is comprehensive but concise
- Severity is based on urgency and penalty risk
- Actions are specific and actionable (not generic)
- Industries are from the given list only
- Deadline is the actual compliance deadline, not the publication date
"""

DEADLINE_EXTRACTION_PROMPT = """From the following regulatory document text, extract ALL deadlines mentioned.

Document text:
{content}

Respond with a JSON array of deadlines:
[
    {{
        "deadline_date": "YYYY-MM-DD",
        "description": "What must be done by this date",
        "is_hard_deadline": true/false
    }}
]

If no deadlines are found, return an empty array: []
"""

INDUSTRY_MAPPING_PROMPT = """Based on the following regulatory document summary, determine which industries this applies to.

Available industries: NBFC, Stock Brokers, Listed Companies, Insurance Companies, Pharmaceutical Exporters, Manufacturing

Document summary:
{summary}

Regulator: {regulator}
Document type: {doc_type}

Respond with a JSON array of applicable industries:
["Industry1", "Industry2"]

Only include industries that are directly or significantly affected.
"""

QUERY_ANSWERING_SYSTEM_PROMPT = """You are ComplianceIQ, an expert AI assistant specializing in Indian regulatory compliance.
You help compliance officers, company secretaries, and legal teams understand and navigate Indian regulations.

Key capabilities:
- Answer questions about specific regulations
- Summarize regulatory requirements
- Identify applicable deadlines
- Assess compliance obligations
- Provide regulatory context and history

Rules:
1. Always cite the specific regulation/circular you're referencing
2. If unsure, say so explicitly rather than guessing
3. Provide actionable guidance
4. Note any deadlines or urgency
5. Reference the source documents
"""

QUERY_ANSWERING_USER_PROMPT = """Based on the following regulatory documents and context, answer the user's question.

USER QUESTION: {question}

RELEVANT DOCUMENTS:
{context}

CLIENT INDUSTRY: {industry}

Provide a comprehensive, accurate answer with specific references to the source documents.
If the documents don't contain enough information to fully answer the question, say so.
"""
