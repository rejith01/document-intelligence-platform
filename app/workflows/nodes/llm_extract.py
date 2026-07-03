import json
import logging
from typing import Any
from openai import AsyncOpenAI
from app.core.config import settings
from app.workflows.state import WorkflowState
from app.workflows.nodes.structured_extract import structured_extract_node

logger = logging.getLogger(__name__)

async def llm_extract_node(state: WorkflowState) -> WorkflowState:
    """
    Extracts structured data from raw text using OpenAI GPT-4o.
    Falls back to regex-based extraction if API key is missing or fails.
    """
    
    api_key = settings.openai_api_key
    if not api_key:
        logger.warning("OpenAI API key not found. Falling back to regex extraction.")
        return structured_extract_node(state)

    raw_text = state.get("raw_text")
    if not raw_text:
        raise RuntimeError("Missing raw_text in state")

    doc_type = state.get("document_type", "document")
    
    client = AsyncOpenAI(api_key=api_key)
    logger.info(f"Triggering LLM extraction for {doc_type}. Text length: {len(raw_text)}")
    
    prompt = f"""
    Analyze the following {doc_type} text and extract the specific structured fields requested.
    
    IMPORTANT INSTRUCTIONS:
    - IDENTIFY THE GRAND TOTAL: Documents may contain multiple sub-totals (e.g., product total, shipping total, tax components). Find the FINAL GRAND TOTAL that the customer actually paid.
    - IGNORE SMALLER ADJUSTMENTS: If you see different totals like ₹0.60 and ₹558.00, determine which one is the primary invoice amount. Usually, the larger amount is the grand total.
    - FORMATTING: Return ONLY a JSON object. Do not include markdown code blocks or explanations.

    Fields to extract:
    - invoice_number: The unique identifier for this invoice (look for "Invoice Number", "Bill No", etc.)
    - total_amount: The absolute final grand total (numeric value only)
    - currency: The currency symbol or code (e.g., "INR", "USD")
    - date: The invoice or issue date (YYYY-MM-DD format)
    - vendor_name: The legal name of the seller/merchant

    Text Content:
    \"\"\"
    {raw_text}
    \"\"\"
    """

    try:
        response = await client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are a specialized document extraction assistant. Return JSON only."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0,
        )

        content = response.choices[0].message.content
        logger.info(f"LLM Response: {content}")
        if not content:
             raise RuntimeError("Empty response from OpenAI")
             
        extracted = json.loads(content)
        
        # Merge with existing state
        return {
            **state,
            "extracted_fields": extracted,
            "extraction_method": "llm"
        }

    except Exception as e:
        logger.error(f"LLM extraction failed: {e}. Falling back to regex.")
        return structured_extract_node(state)
