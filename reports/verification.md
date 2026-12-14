# Verification record — 15 December 2026 (Asia/Kolkata)

- `python -m pytest -q`: **12 passed**. Tests cover actual NAV endpoints, factor units/MF definition, missing-month handling, independent metrics, least-squares estimates, HAC covariance and p-values, common-period continuity, numeric validator rejection, export equality, all dashboard views, missing-key behavior, and report approval/tampering gates.
- Final notebook: **28 cells, 20 executed code cells, zero error outputs**. All thirty regressions also receive independent coefficient and covariance checks inside the notebook.
- Standalone portability: setup and M1 executed in an isolated temporary directory with no project source present. Embedded source and real datasets extracted successfully; all eleven schemes verified. A hosted Google Colab session itself was not accessed.
- Dashboard: all eight views and empty fund selection pass Streamlit AppTest. Browser inspection performed at desktop and 390px mobile width. No horizontal document overflow; header spacing corrected. Screenshots are included.
- Source authenticity: the user-supplied factor CSV is byte-identical to the official IIMA December 2025 CSV fetched during this session. Original user download date is unknown; import and verification times are recorded separately.
- Deliverables: **17 processed CSV files**, **22 chart files** (eight EDA PNG/SVG pairs, interactive growth HTML, three residual/ACF panels and two rolling panels).
- 21st CLI review reported zero scanned files: it does not validate Python Streamlit UI. Actual UI verification used browser inspection and Streamlit testing.
- AI: OpenAI integration and verification controls tested with a transport stub using actual calculated facts. No real API key was configured. A stub test is not model-response evidence. No actual AI report or human approval is claimed.

The conclusions describe this reproducible historical snapshot. No error-free guarantee, future-performance guarantee or academic mark is asserted.
