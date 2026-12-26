"""LLM layer: report phrasing and labelling an assistant question ONLY.

Nothing in this package makes clinical decisions. The physician reads
and approves the report's wording before a patient does; a label only says what
a question asks. src/clinical, src/diet, and src/lifestyle never import this package
(enforced by tests/test_llm_isolation.py).
"""
