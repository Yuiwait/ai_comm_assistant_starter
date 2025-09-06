import os, textwrap, toml

TEMPLATE = """Subject: Re: {subject}

Hi {name},

Thanks for reaching out. {empathy}

{kb_context}

Here’s what we can do next:
{actions}

If anything is urgent or you need more help, just reply to this email and we’ll prioritize it.

Best regards,
Support Team
"""

def _empathy_tone(sentiment):
    if sentiment == "negative":
        return "I’m sorry for the trouble you’ve experienced, and I appreciate your patience."
    elif sentiment == "positive":
        return "Great to hear your feedback—thanks for sharing!"
    else:
        return "Thanks for contacting us."

def _actions_from_category(subject_lower):
    # Simple routing based on subject
    if "billing" in subject_lower or "invoice" in subject_lower or "overcharge" in subject_lower:
        return "- I’ll review your invoice and our ledger for discrepancies and follow up with the findings.\n- If an overcharge is confirmed, we’ll issue a refund within 3–5 business days."
    if "cannot access" in subject_lower or "login" in subject_lower or "credential mismatch" in subject_lower:
        return "- We’ll verify your account status and assist with a secure password reset.\n- If MFA/SSO is enabled, we’ll guide you through resetting those factors."
    if "android" in subject_lower and "crash" in subject_lower:
        return "- Please update the app to the latest version.\n- If the issue persists, we’ll collect logs and device details to escalate a fix."
    if "request" in subject_lower or "feature" in subject_lower:
        return "- I’ve recorded your request for our product team.\n- We’ll update you on feasibility and timelines; meanwhile we’ll suggest any available workarounds."
    return "- We’ll investigate the issue and get back to you with next steps."

def generate_draft(email_obj, sentiment, kb_snippets):
    name = (email_obj.get("from") or "").split("@")[0]
    empathy = _empathy_tone(sentiment)
    subject = email_obj.get("subject") or "(no subject)"
    subject_lower = subject.lower()

    kb_lines = []
    for i, sn in enumerate(kb_snippets, 1):
        kb_lines.append(f"- From **{sn['source']}**: {sn['text'][:280].strip()}")
    kb_context = "Relevant info:\n" + "\n".join(kb_lines) if kb_lines else "I’m referencing our internal knowledge base for precise guidance."

    actions = _actions_from_category(subject_lower)
    body = TEMPLATE.format(subject=subject, name=name, empathy=empathy, kb_context=kb_context, actions=actions)
    return textwrap.dedent(body)

# (Optional) OpenAI integration (disabled by default)
def generate_with_openai(prompt, cfg):
    provider = cfg.get("llm", {}).get("provider", "none")
    if provider != "openai":
        return None
    api_key_env = cfg.get("llm", {}).get("api_key_env", "OPENAI_API_KEY")
    api_key = os.environ.get(api_key_env)
    if not api_key:
        return None
    # Place-holder to avoid mandatory dependency on openai package
    # Users can add official SDK calls here.
    return None
