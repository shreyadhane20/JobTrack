import re
from email.utils import parseaddr
from html import unescape


STATUS_RULES = [
    ("Rejected", [
        "unfortunately", "not moving forward",
        "regret to inform", "not selected", "rejection"
    ]),
    ("Offer", [
        "offer letter", "pleased to offer",
        "job offer", "employment offer"
    ]),
    ("Interview", [
        "interview", "schedule a call",
        "technical round", "interviewing"
    ]),
    ("Assessment", [
        "assessment", "coding test",
        "online test", "hackerrank"
    ]),
    ("Selected", [
        "shortlisted", "selected",
        "next steps for onboarding"
    ]),
    ("Applied", [
        "application received",
        "thank you for applying",
        "application submitted",
        "we have received your application"
    ])
]


def clean_text(text):
    text = re.sub(r"<style.*?</style>", " ", text or "",
                  flags=re.I | re.S)
    text = re.sub(r"<script.*?</script>", " ", text,
                  flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def get_company(email):
    address = parseaddr(email or "")[1]
    domain = address.split("@")[-1].lower() if "@" in address else ""

    common_domains = {
        "gmail.com", "yahoo.com", "outlook.com",
        "hotmail.com", "icloud.com"
    }

    if not domain or domain in common_domains:
        return ""

    root = domain.split(".")[0]
    return root.replace("-", " ").title()


def parse_job_email(subject, sender, body, snippet="",
                    recipient="", direction="received"):

    clean_body = clean_text(body)

    text = (
        f"{subject or ''} "
        f"{sender or ''} "
        f"{recipient or ''} "
        f"{clean_body} "
        f"{snippet or ''}"
    ).lower()

    suggested_status = None

    for status, phrases in STATUS_RULES:
        if any(phrase in text for phrase in phrases):
            suggested_status = status
            break

    # Identify emails personally sent to recruiters.
    if direction == "sent" and not suggested_status:
        application_words = [
            "job application", "applying for",
            "interested in the position",
            "interested in the role",
            "job opportunity", "resume attached",
            "cv attached", "please find my resume",
            "application for", "software developer",
            "python developer", "job vacancy"
        ]

        if any(word in text for word in application_words):
            suggested_status = "Applied"

    # For sent emails, identify the recipient's company.
    if direction == "sent":
        company = get_company(recipient)
    else:
        company = get_company(sender)

    # Extract an explicitly labelled job role.
    role = ""

    match = re.search(
        r"(?:job title|position|job role|role)\s*[:\-]\s*([^,\n;]{3,80})",
        clean_body,
        re.I
    )

    if match:
        role = match.group(1).strip()

    # Extract explicit interview date.
    interview_date = ""

    match = re.search(
        r"\b(20\d{2}-\d{2}-\d{2})\b",
        clean_body
    )

    if match and suggested_status == "Interview":
        interview_date = match.group(1)

    return {
        "status": suggested_status,
        "company": company,
        "role": role,
        "interview_date": interview_date
    }
