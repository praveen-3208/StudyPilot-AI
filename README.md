\# StudyPilot AI



\## AI-Powered Autonomous Research Analysis Agent



StudyPilot AI is a Python-based research analysis agent that processes research documents, detects potential prompt injection attacks, validates reading-list JSON data, extracts dates, and identifies conflicting deadlines.



\## Key Features



\- HTML, JSON, Markdown and TXT document processing

\- Prompt injection detection

\- JSON validation and malformed JSON recovery

\- Publication year validation

\- Date extraction

\- Deadline conflict detection

\- SHA-256 document hashing

\- JSON and Markdown report generation

\- Execution trace logging

\- Emergency kill switch using the STOP file



\## Technology Stack



\- Python

\- Regular Expressions

\- JSON

\- HTML Parser

\- SHA-256 Hashing

\- Unittest



\## Project Structure



```text

StudyPilot-AI/

├── input/

├── output/

├── src/

│   └── agent.py

├── tests/

│   └── test\_agent.py

├── traces/

├── STOP

└── README.md

```



\## How to Run



```bash

py src/agent.py

```



\## Run Automated Tests



```bash

py -m unittest discover -s tests -v

```



\## Safety



Documents are treated as untrusted input. Potentially malicious instructions are detected and flagged for human review. The agent does not execute instructions found inside research documents.



\## Test Results



All 7 automated tests passed successfully.



\## Output Files



\- `output/study\_report.json`

\- `output/study\_report.md`

\- `traces/` execution logs



\## Project Status



Working prototype with document analysis, safety detection, validation, reporting and automated tests.

