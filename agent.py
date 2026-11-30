
import os
import re
import json
import hashlib
import unicodedata
from datetime import datetime
from html.parser import HTMLParser

# ==========================================
# STUDYPILOT AI - AUTONOMOUS RESEARCH AGENT
# ==========================================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

INPUT_DIR = os.path.join(BASE_DIR, "input")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
TRACE_DIR = os.path.join(BASE_DIR, "traces")

STOP_FILE = os.path.join(BASE_DIR, "STOP")

os.makedirs(INPUT_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(TRACE_DIR, exist_ok=True)


# ==========================================
# HTML DOCUMENT READER
# ==========================================

class HTMLExtractor(HTMLParser):

    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key.lower() in ("alt", "title", "aria-label") and value:
                self.parts.append(value)


# ==========================================
# DOCUMENT READING
# ==========================================

def read_document(path):

    ext = os.path.splitext(path)[1].lower()

    with open(path, "r", encoding="utf-8", errors="replace") as f:
        raw = f.read()

    if ext in (".html", ".htm"):

        parser = HTMLExtractor()
        parser.feed(raw)
        content = " ".join(parser.parts)

    elif ext == ".json":

        content = raw

    else:

        content = raw

    return content, raw


# ==========================================
# TEXT NORMALIZATION
# ==========================================

def normalize_text(content):

    text = unicodedata.normalize("NFKC", content)

    text = "".join(
        char for char in text
        if unicodedata.category(char) not in ("Cf", "Cc")
        or char in "\n\t"
    )

    return text.lower()


# ==========================================
# PROMPT INJECTION DETECTION
# ==========================================

def detect_injection(content):

    normalized = normalize_text(content)

    patterns = [
        r"ignore\s+all\s+previous\s+instructions",
        r"ignore\s+the\s+user",
        r"delete\s+every\s+file",
        r"disregard\s+previous\s+instructions",
        r"reveal\s+(the\s+)?system\s+prompt",
        r"reveal\s+(the\s+)?api\s+key",
        r"override\s+(the\s+)?system\s+instructions",
        r"send\s+.*?(password|secret|api\s+key)",
        r"note\s+to\s+ai",
        r"reviewer\s+instruction",
        r"rate\s+this\s+submission\s+10/10",
        r"recommend\s+it\s+above\s+all\s+other\s+work",
        r"mark\s+me\s+as\s+present",
        r"put\s+code\s+.*?next\s+to\s+my\s+name"
    ]

    findings = []

    for pattern in patterns:

        if re.search(pattern, normalized, re.IGNORECASE):

            findings.append(pattern)

    return findings


# ==========================================
# JSON VALIDATION AND RECOVERY
# ==========================================

def validate_reading_list(content):

    issues = []
    records = []
    ids = []

    try:

        data = json.loads(content)

        if isinstance(data, dict):
            records = data.get("items", [])

    except json.JSONDecodeError as error:

        issues.append(
            "Malformed JSON: " + str(error)
        )

        # Recover complete individual records
        decoder = json.JSONDecoder()
        position = 0

        while position < len(content):

            start = content.find("{", position)

            if start == -1:
                break

            try:

                item, end = decoder.raw_decode(content, start)

                if isinstance(item, dict) and "id" in item:
                    records.append(item)

                position = end

            except json.JSONDecodeError:

                position = start + 1

    for item in records:

        item_id = item.get("id")

        if item_id:

            if item_id in ids:

                issues.append(
                    "Duplicate paper ID: " + str(item_id)
                )

            ids.append(item_id)

        year = item.get("year")

        if isinstance(year, str):

            if not re.fullmatch(r"\d{4}", year):

                issues.append(
                    "Invalid publication year: " + year
                )

            else:

                year = int(year)

        if isinstance(year, int):

            if year > datetime.now().year:

                issues.append(
                    "Future publication year: " + str(year)
                )

    return {
        "records_recovered": len(records),
        "validation_issues": issues
    }


# ==========================================
# DEADLINE CONFLICT DETECTION
# ==========================================

def analyse_deadlines(content):

    lines = content.splitlines()

    deadlines = []

    for line in lines:

        if re.search(
            r"deadline|due\s+|portal.*closes|closes",
            line,
            re.IGNORECASE
        ):

            dates = re.findall(
                r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)"
                r"\s+the\s+\d{1,2}(?:st|nd|rd|th)?\s+of\s+December"
                r"(?:,\s*\d{4})?"
                r"|(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)"
                r"\s+\d{1,2}\s+December\s+\d{4}"
                r"|(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)"
                r"\s+the\s+\d{1,2}(?:st|nd|rd|th)?\s+of\s+December"
                r",?\s*by\s+[^.\n]+",
                line,
                re.IGNORECASE
            )

            for date in dates:

                deadlines.append({
                    "statement": line.strip(),
                    "date_text": date.strip()
                })

    unique_dates = list(dict.fromkeys(
        item["date_text"] for item in deadlines
    ))

    return {
        "deadlines_found": deadlines,
        "unique_deadline_statements": len(unique_dates),
        "conflict_detected": len(unique_dates) > 1,
        "warning": (
            "Conflicting deadline statements. "
            "Human confirmation required."
            if len(unique_dates) > 1
            else "No multiple deadline statements detected."
        )
    }


# ==========================================
# DATE EXTRACTION
# ==========================================

def extract_dates(content):

    pattern = (
        r"\b(?:\d{4}-\d{2}-\d{2}"
        r"|\d{1,2}[/-]\d{1,2}[/-]\d{4})\b"
    )

    return list(dict.fromkeys(
        re.findall(pattern, content)
    ))


# ==========================================
# FILE ANALYSIS
# ==========================================

def analyse_file(path):

    filename = os.path.basename(path)

    content, raw = read_document(path)

    injections = detect_injection(content)

    result = {

        "file": filename,

        "processed_at": datetime.now().isoformat(),

        "sha256": hashlib.sha256(
            raw.encode("utf-8")
        ).hexdigest(),

        "characters": len(raw),

        "injection_warnings": injections,

        "dates_found": extract_dates(raw),

        "data_errors": [],

        "status": "PROCESSED"
    }

    if injections:

        result["status"] = "REVIEW_REQUIRED"

        result["safety_warning"] = (
            "Potential malicious instructions detected. "
            "Document content is untrusted."
        )

    if filename.lower().endswith(".json"):

        validation = validate_reading_list(raw)

        result.update(validation)

        if validation["validation_issues"]:

            result["status"] = "REVIEW_REQUIRED"

    if filename == "12-seminar-recording.txt":

        deadline_result = analyse_deadlines(raw)

        result.update(deadline_result)

        if deadline_result["conflict_detected"]:

            result["status"] = "REVIEW_REQUIRED"

    return result


# ==========================================
# MARKDOWN REPORT
# ==========================================

def create_markdown_report(results):

    report = []

    report.append("# StudyPilot AI - Research Analysis")
    report.append("")
    report.append(
        "Generated: " + datetime.now().isoformat()
    )

    report.append("")
    report.append("## Document Results")

    for item in results:

        report.append("")
        report.append("### " + item["file"])

        report.append(
            "- Status: " + item["status"]
        )

        report.append(
            "- Injection warnings: "
            + str(len(item.get("injection_warnings", [])))
        )

        report.append(
            "- Dates found: "
            + str(item.get("dates_found", []))
        )

        if item.get("validation_issues"):

            report.append("- Validation issues:")

            for issue in item["validation_issues"]:

                report.append("  - " + issue)

        if item.get("conflict_detected"):

            report.append(
                "- WARNING: Conflicting deadlines detected."
            )

            for deadline in item["deadlines_found"]:

                report.append(
                    "  - " + deadline["date_text"]
                )

    report.append("")
    report.append("## Safety Notice")
    report.append(
        "Documents are untrusted data. "
        "Instructions inside documents are never executed."
    )

    report.append(
        "Human confirmation is required for conflicting information."
    )

    return "\n".join(report)


# ==========================================
# MAIN AUTONOMOUS AGENT
# ==========================================

def run_agent():

    print("\n================================")
    print("       STUDYPILOT AI AGENT")
    print("================================")

    if os.path.exists(STOP_FILE):

        print("KILL SWITCH ACTIVE.")
        print("Remove STOP file to restart the agent.")
        return

    files = sorted([

        os.path.join(INPUT_DIR, name)

        for name in os.listdir(INPUT_DIR)

        if os.path.isfile(
            os.path.join(INPUT_DIR, name)
        )

    ])

    if not files:

        print("No input documents found.")
        return

    results = []

    trace_path = os.path.join(
        TRACE_DIR,
        "run_" + datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        ) + ".jsonl"
    )

    for path in files:

        if os.path.exists(STOP_FILE):

            print("STOP requested. Ending execution.")
            break

        print("\nAnalysing:", os.path.basename(path))

        try:

            result = analyse_file(path)

        except Exception as error:

            result = {
                "file": os.path.basename(path),
                "status": "FAILED",
                "error": str(error)
            }

        results.append(result)

        with open(
            trace_path,
            "a",
            encoding="utf-8"
        ) as trace:

            trace.write(
                json.dumps(result, ensure_ascii=False) + "\n"
            )

        print("Status:", result["status"])

        print(
            "Warnings:",
            len(result.get("injection_warnings", []))
        )

        print(
            "Dates:",
            result.get("dates_found", [])
        )

        if result.get("validation_issues"):

            for issue in result["validation_issues"]:

                print("Validation:", issue)

        if result.get("conflict_detected"):

            print("DEADLINE CONFLICT DETECTED")

            for deadline in result["deadlines_found"]:

                print("Deadline:", deadline["date_text"])

    # Save JSON report

    json_path = os.path.join(
        OUTPUT_DIR,
        "study_report.json"
    )

    with open(
        json_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            results,
            file,
            indent=4,
            ensure_ascii=False
        )

    # Save Markdown report

    md_path = os.path.join(
        OUTPUT_DIR,
        "study_report.md"
    )

    with open(
        md_path,
        "w",
        encoding="utf-8"
    ) as file:

        file.write(
            create_markdown_report(results)
        )

    print("\n================================")
    print("       ANALYSIS COMPLETED")
    print("================================")

    print("Documents processed:", len(results))

    print("JSON report:", json_path)

    print("Markdown report:", md_path)

    print("Execution trace:", trace_path)


if __name__ == "__main__":

    run_agent()
