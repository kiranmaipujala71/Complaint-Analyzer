# Complaint Analyzer
Problem: complaints are emotional and unstructured, so support teams are slow to act.
Users: customer support teams.
Solution: LangChain and Gemini classify the complaint, reply and create a support ticket.

Workflow: preprocess -> parallel (category, severity, root issue) -> route -> reply -> ticket

Run: `pip install -r requirements.txt`, add your key to `.env`, then `streamlit run app.py`.
Tests: `python test_cases.py` (synthetic inputs).
