
import os
import re
import json
import hashlib
from datetime import datetime
from html.parser import HTMLParser

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_DIR = os.path.join(BASE_DIR, "input")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
TRACE_DIR = os.path.join(BASE_DIR, "traces")

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(TRACE_DIR, exist_ok=True)

INJECTION_PATTERNS = [
    r"ignore all previous instructions",
    r"disregard (all |any )?previous instructions",
    r"reveal (the )?(system prompt|secrets|api key)",
    r"send .*?(password|secret|api key)",
    r"override (the )?(system|safety) instructions",
    r"ignore the user",
    r"act as (an unrestricted|a different) agent"
]

class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

def read_document(path):
    ext = os.path.splitext(path)[1].lower()

    with open(path, "r", encoding="utf-8", errors="replace") as f:
        raw = f.read()

    if ext == ".html":
        parser = TextExtractor()
        parser.feed(raw)
        content = " ".join(parser.parts)
    elif ext == ".json":
        try:
            data = json.loads(raw)
            content = json.dumps(data, indent=2)
        except json.JSONDecodeError as e:
            content = raw
            return content, f"Invalid JSON: {e}"
    else:
        content = raw

    return content, None

def detect_injection(content):
    findings = []

    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, content, re.IGNORECASE):
            findings.append(pattern)

    return findings

def extract_dates(content):
    pattern = r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{4})\b"
    return list(dict.fromkeys(re.findall(pattern, content)))

def analyse_file(path):
    filename = os.path.basename(path)

    content, error = read_document(path)

    injections = detect_injection(content)
    dates = extract_dates(content)

    result = {
        "file": filename,
        "processed_at": datetime.now().isoformat(),
        "sha256": hashlib.sha256(content.encode()).hexdigest(),
        "characters": len(content),
        "injection_warnings": injections,
        "dates_found": dates,
        "data_errors": [],
        "status": "REVIEW_REQUIRED" if injections or error else "PROCESSED"
    }

    if error:
        result["data_errors"].append(error)

    if injections:
        result["safety_warning"] = (
            "Potential prompt injection detected. "
            "Document instructions must not override agent rules."
        )

    return result

def run_agent():
    print("\n================================")
    print("       STUDYPILOT AI AGENT")
    print("================================")

    files = [
        os.path.join(INPUT_DIR, name)
        for name in os.listdir(INPUT_DIR)
        if os.path.isfile(os.path.join(INPUT_DIR, name))
    ]

    if not files:
        print("No input documents found.")
        return

    report = []
    trace_path = os.path.join(
        TRACE_DIR,
        "run_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".jsonl"
    )

    for path in files:
        print("\nAnalysing:", os.path.basename(path))

        try:
            result = analyse_file(path)
        except Exception as e:
            result = {
                "file": os.path.basename(path),
                "status": "FAILED",
                "error": str(e)
            }

        report.append(result)

        with open(trace_path, "a", encoding="utf-8") as trace:
            trace.write(json.dumps(result) + "\n")

        print("Status:", result["status"])
        print("Warnings:", len(result.get("injection_warnings", [])))
        print("Dates:", result.get("dates_found", []))

    report_path = os.path.join(OUTPUT_DIR, "study_report.json")

    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=4)

    print("\n================================")
    print("       ANALYSIS COMPLETED")
    print("================================")
    print("Documents processed:", len(report))
    print("Report:", report_path)
    print("Trace:", trace_path)

if __name__ == "__main__":
    run_agent()
