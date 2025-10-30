# apps/ai_integration/ai_integration/api.py
import frappe
import requests
import json 
import logging

logger = logging.getLogger("ai_integration")

API_KEY = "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"

@frappe.whitelist()
def fetch_org_info(company_name):
    """
    Fetches detailed organization information using OpenRouter (Gemini 2.5 Flash)
    and returns formatted HTML text with multi-paragraph structure.
    """
    company_name = (company_name or "").strip()
    if not company_name:
        return {"success": False, "error": "company_name is empty"}

    if not API_KEY:
        return {"success": False, "error": "OpenRouter API key is missing"}

    endpoint = "https://openrouter.ai/api/v1/chat/completions"
    model = "google/gemini-2.5-flash"

    # 🧠 Enhanced Prompt — request a more complete and in-depth company profile
    prompt = (
        f"You are an expert company research assistant. Provide a comprehensive and well-structured company profile for:\n"
        f"\"{company_name}\".\n\n"
        f"Include the following sections clearly, written in multiple descriptive paragraphs:\n"
        f"1️⃣ **Overview:** Brief introduction, type of company, and what it does.\n"
        f"2️⃣ **History & Founding:** When and how it was founded, key milestones, founders, and parent organization if any.\n"
        f"3️⃣ **Headquarters & Global Presence:** Headquarters location, key offices or regions of operation, and global reach.\n"
        f"4️⃣ **Leadership & Management:** Key people (CEO, Chairman, Founders, etc.) with short descriptions.\n"
        f"5️⃣ **Products & Services:** Details about core offerings, solutions, and notable products.\n"
        f"6️⃣ **Industries & Clients:** Main sectors and major clients served.\n"
        f"7️⃣ **Financial & Workforce Info:** Revenue, employee count, stock info, or ownership (if public or private).\n"
        f"8️⃣ **Awards & Achievements:** Recognitions, certifications, rankings, or industry achievements.\n"
        f"9️⃣ **Contact & Links:** Official website, LinkedIn page, corporate email, and phone number (if publicly available).\n"
        f"🔟 **Recent Developments:** Latest news, initiatives, or innovations.\n\n"
        f"Write in professional business language, using paragraphs and subheadings for readability. "
        f"Do NOT use markdown or JSON — only plain text formatted as readable paragraphs."
    )

    payload = {
        "model": model,
        "messages": [
            {"role": "user", "content": [{"type": "text", "text": prompt}]}
        ],
        "temperature": 0.2,  # slight creativity for natural prose
        "max_tokens": 1600  # allow long, detailed response
    }

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    try:
        resp = requests.post(endpoint, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
    except Exception as e:
        try:
            logger.exception("AI Integration: OpenRouter request failed")
        except Exception:
            pass
        return {"success": False, "error": f"Request failed: {str(e)}"}

    try:
        data = resp.json()
    except Exception:
        try:
            logger.error("AI Integration - Raw Response (non-json): %s", resp.text[:4000])
        except Exception:
            pass
        return {"success": False, "error": "Invalid JSON from OpenRouter", "raw": resp.text}

    try:
        logger.error("AI Integration - Raw Response (truncated): %s", json.dumps(data)[:4000])
    except Exception:
        pass

    # Extract main content
    def extract_text(obj):
        if isinstance(obj, str):
            return obj
        if isinstance(obj, dict):
            if "text" in obj and isinstance(obj["text"], str):
                return obj["text"]
            for key in ("content", "message", "output"):
                if key in obj:
                    val = extract_text(obj[key])
                    if val:
                        return val
            for v in obj.values():
                val = extract_text(v)
                if val:
                    return val
        if isinstance(obj, list):
            texts = []
            for i in obj:
                val = extract_text(i)
                if val:
                    texts.append(val)
            return "\n\n".join(texts)
        return None

    text_content = ""
    try:
        choices = data.get("choices")
        if isinstance(choices, list) and choices:
            ch = choices[0]
            msg = ch.get("message") or ch
            cont = msg.get("content") if isinstance(msg, dict) else None
            text_content = extract_text(cont) or ""
    except Exception:
        text_content = ""

    if not text_content:
        return {"success": False, "error": "No usable content returned from model", "raw": data}

    # Format paragraphs into HTML
    paragraphs = [p.strip() for p in text_content.split("\n") if p.strip()]
    html_parts = []
    for p in paragraphs:
        safe_p = frappe.utils.escape_html(p)
        safe_p = safe_p.replace("**", "").replace("__", "")
        html_parts.append(f"<p>{safe_p}</p>")
    html_output = "<div>" + "\n".join(html_parts) + "</div>"

    return {"success": True, "content": html_output, "raw_text": text_content}

