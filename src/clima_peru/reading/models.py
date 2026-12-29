"""Which model does each part. None of them reviews its own work."""

READER = "gpt-6.2-sol"
JUDGE = "gpt-6.3-astra"
# It holds the explanations against the study, and catches what another writer added to them.
CHECKER = "gpt-6.1-sol"
# It looks for what the reader missed, when the readings are evaluated.
AUDITOR = "gpt-6.3-astra"
