# Known Limitations

- All operational data is synthetic.
- The financial ledger is an educational simulation.
- Demonstration roles are UI views, not authentication.
- The assistant is rule-based.
- SAP OData support is a labeled mock unless a genuine free sandbox is later tested.
- Streamlit Community Cloud persistence is temporary; data can be regenerated deterministically.
- Graphviz rendering is optional; process graphs fall back to tables and Plotly charts.
- Model performance reflects synthetic patterns and must not be generalized to real suppliers or invoices.
- Community Cloud serves the Streamlit entrypoint. The FastAPI process is verified locally and in CI.
- On Community Cloud, generated files are written under `/tmp/enterpriseiq` and can be regenerated.
