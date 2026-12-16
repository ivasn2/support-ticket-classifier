# Applying the ticket-classifier changes

This bundle contains only files that were added or modified relative to the supplied Repomix snapshot.

1. Extract the archive into the root of your actual project repository, preserving the `backend/`, `prod/`, and `docs/` folders. Allow files to be overwritten.
2. From `prod/`, run `python -m unittest -v test_prioritization` and `python evaluate_priority.py`.
3. For the sentiment accuracy report, create `prod/sentiment_test.csv` with independently human-labelled columns `translated_text` and `true_sentiment`, then run `python evaluate_sentiment.py` from `prod/`.
4. From `backend/`, run `.\mvnw.cmd test` in PowerShell (or `mvn test` if Maven is installed), then start the application and verify it against PostgreSQL and the ML API.

The original upload was a Repomix snapshot, not a writable checkout. The archive is therefore a set of replacement/additional files; it does not overwrite your remote repository by itself.
