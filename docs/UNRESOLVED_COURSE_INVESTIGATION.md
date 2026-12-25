# AURA — unresolved course investigation register

This register records online research for course codes found in OCR output. It is an evidence log, not a credit approval or a substitute for the student's official curriculum, course registration, or final marksheet. No unverified title, credit, semester, or GPA eligibility may be inferred from search snippets or third-party uploads.

## Investigation results

| OCR code | Current finding | Evidence quality | AURA action |
|---|---|---|---|
| `SBB015` | The user's April/May 2026 Anna University result screenshot visibly displays `SBB015` (Semester 6, grade O, PASS). The earlier `SB8015` fixture value was a transcription error and has been corrected. No matching course entry was found in the official Anna University Centre for Academic Courses sources searched. | Displayed result code visually confirmed; curriculum metadata remains unverified. The result page labels results provisional. | Record the displayed code as `SBB015`. Keep title, credits, semester applicability, and GPA/CGPA eligibility unresolved until authoritative curriculum/registration evidence is found. |
| `NM1020` | No authoritative Anna University syllabus/catalogue source confirming its title, credits, semester, or GPA eligibility was found. A third-party college progress-report transcription shows the code in a student's result list, but that does not establish curriculum metadata. | Unresolved; secondary transcription only. | Keep code unresolved. Request official programme syllabus/course registration or final marksheet with the course title. |
| `NM1074` | Third-party copies of Anna University practical-exam material identify it as “EBPL (Data Science, Data Analytics, Devops)” / “Experience Based Project Learning” under R2021, including a Semester IV practical examination. No matching official CAC curriculum entry was located in the search. | Partial identity corroboration; not authoritative credit evidence. | Do not populate title/credits/GPA eligibility in the verified catalogue. Require the official syllabus page or college-approved course offering and the student's registration. |

## Sources checked

1. Anna University Centre for Academic Courses (official regulations and curriculum index): https://cac.annauniv.edu/
2. R2021 B.Tech. Information Technology curriculum hosted by St. Xavier's Catholic College of Engineering. It independently confirms the mandatory-course table and zero-credit footnote for MX3084/MX3089, but it is not the AI & DS curriculum: https://www.sxcce.edu.in/web2/assets/images/B.Tech_.IT-2021-regulation.pdf (printed page 9).
3. Third-party NM1074 practical examination material (not an official CAC publication): https://www.studocu.com/in/document/anna-university/information-technology/end-semester-exam-qp-set-nm1074-ebpl-data-science-2025/129151382
4. Third-party NM1074 registration preview / student-submitted document (not authoritative curriculum evidence): https://www.scribd.com/document/921155003/Doc
5. Third-party college progress-report transcription containing NM1020 (not authoritative course catalogue evidence): https://www.studocu.com/in/document/anna-university/computer-science/23691-university-report/171094393

## Confirmed zero-credit mandatory courses

The official R2021 B.Tech. AI & DS curriculum catalogue used by AURA records:

- `MX3084` — Disaster Risk Reduction and Management — 0 credits — `mandatory_non_credit` — `eligible_for_gpa: false` — source section “Mandatory Courses I”, printed page 9.
- `MX3089` — Industrial Safety — 0 credits — `mandatory_non_credit` — `eligible_for_gpa: false` — source section “Mandatory Courses II”, printed page 9.

The catalogue's source notes state that Mandatory Courses I and II are non-credit. The corresponding R2021 catalogue entries must remain excluded from GPA/CGPA. The verifier rejects an explicitly GPA-ineligible course; the calculator rejects zero or negative credits rather than treating a zero-credit course as an eligible weighted-average row. Do not change these flags to true.

## Required evidence to close an unresolved item

- Official Anna University syllabus/curriculum PDF, with page and programme/regulation scope.
- Official college-issued course registration or approved elective/EBPL offering for the student's cohort.
- Official final marksheet/result record showing the exact code and title.
- Verified credit value and regulation-specific GPA/CGPA eligibility.

A code appearing in an exam question paper, registration preview, third-party notes site, OCR transcript, or another programme's syllabus is not enough to approve a credit or unlock calculation.

## Safety status

All three OCR codes remain unresolved in the R2021 AI & DS catalogue. No course metadata has been invented or promoted to verified status. CGPA calculation remains locked pending complete academic validation and second-person review.
