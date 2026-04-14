\# REPORT



\## Q1. How did writing the spec BEFORE code change the quality of the generated implementation?

Writing the spec first improved completeness, consistency, and traceability.



Defined clear requirements (REQ-SHORT-001 to 014)

Prevented missing edge cases (e.g., expiry, duplicate handling)

Enabled direct mapping from spec → code → tests



Overall, the implementation was more structured and required fewer reworks.



\## Q2. What was the value of using YAML prompt templates vs. typing prompts ad-hoc?



YAML templates provided:



Consistency across all Claude interactions

Reusability with input variables (e.g., {{ role }})

Structured outputs (YAML/JSON/Markdown)



Ad-hoc prompts were less reliable and produced inconsistent results.



\## Q3. Describe your self-critique loop in action.

Workflow used:



Generate → Review → Fix → Validate → Log

Initial code review identified 13 issues

Fixed high/medium issues (security, validation, rate limiting)

Logged each iteration in self-critique-log.md



This improved security, correctness, and spec alignment.







\## Q4. How complete was your traceability matrix?

Total requirements: 14

Fully implemented: 14

Fully tested: 14



Each requirement is linked to:



code files

test cases



Achieved 100% traceability coverage.







\## Q5. What role did visual specs (Mermaid diagrams) play in your process?

Mermaid diagrams helped:



visualize request flows (shorten, redirect, analytics)

understand data relationships (URL ↔ referrers)

model lifecycle (active → expired → deleted)



They made system behavior easier to reason about.



\## Q6. If your PM changed a requirement mid-sprint, how would your spec-driven process handle it?

Update spec (REQ-SHORT-XXX)

Update Gherkin scenarios

Update affected services and tests

Update traceability matrix



Traceability makes impact analysis fast and controlled.



\## Q7. Show your best YAML prompt template. Explain each field.

Example: spec-writer.yaml



name → prompt identifier

role → Claude’s role (e.g., product analyst)

task → high-level objective

input\_variables → dynamic inputs

output\_schema → defines structure

template → actual prompt logic



Enables reusable and structured prompting.













\## Q8. Show the JSON schema you used for enforcing structured output. What did the validated output look like?

Used JSON schema for code review output:



summary

findings (array with requirement\_id, file, severity, issue, recommendation)



Output was saved in:

docs/code-review-output.json



Ensured structured and machine-readable review results.





\## Q9. Show your traceability matrix. How many requirements had full coverage?

Total requirements: 14

Fully covered: 14



All requirements were:



implemented

tested

mapped in traceability-matrix.md



\## Q10. What percentage of auto-generated tests passed on the first run? What types of failures occurred?

Most tests passed initially

Final result: 100% passing (81 tests)



Failures were due to:



response format mismatches

status code inconsistencies

naming differences



\## Q11. Show a Gherkin scenario and the test code Claude generated from it.



Example Gherkin:



Given a valid URL

When I shorten it

Then I receive a short code



Test:



calls POST /shorten

verifies status code and response fields



Shows direct mapping from spec → test.



\## Q12. What was the total time breakdown across the 4 parts?

Spec \& prompts: 25%

Architecture: 15%

Implementation: 40%

Testing \& report: 20%



