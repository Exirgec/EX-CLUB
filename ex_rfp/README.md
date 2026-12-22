# EX RFP — 0.1.0 (candidate)

Mission: EXIR-RFP-001. MIT; Python 3.10+ standard library, no subscriptions, no external API or model. Local sandbox only. The existing EX CLUB conductor is unchanged and must not pass confidential content to remote handlers.

## Run a synthetic demonstration

From repository root, on a local Linux/macOS machine:

```sh
python3 -m unittest discover -s ex_rfp -v
umask 077
demo="$(mktemp -d)"
printf '%s\n' '{"question":"Do you support exports?","answer":"Synthetic CSV example.","source":"DEMO-ONLY/spec","source_version":"1"}' > "$demo/record.json"
python3 ex_rfp/ex_rfp.py --db "$demo/bank.sqlite" add "$demo/record.json"
# Copy the returned answer id into the next command (synthetic approval only):
python3 ex_rfp/ex_rfp.py --db "$demo/bank.sqlite" approve ANSWER_ID --reviewer DEMO-REVIEWER --expires 2099-01-01
printf '%s\n' '1. Do you support exports?' '2. What is your price?' > "$demo/rfp.txt"
python3 ex_rfp/ex_rfp.py --db "$demo/bank.sqlite" draft "$demo/rfp.txt" --output "$demo/draft.json"
```

Expected: two extracted prompts, one exact approved candidate with unchanged answer, source and source version, one unanswered prompt. Every output is DRAFT_ONLY_NOT_AUTHORIZED_FOR_SUBMISSION. Revoke an entry with `revoke ANSWER_ID --reviewer DEMO-REVIEWER`.

## Controls and boundaries

- Approved, unexpired exact matches only; no fuzzy matching or invented answers. Unmatched items require review. Question normalization handles punctuation, case and common Persian/Arabic character variants.
- Answer registration starts in draft. Approval records named reviewer, time, expiration; revocation removes eligibility. SQLite records local approval/revocation events. Source/version strings are operator-supplied references, not independently verified evidence. Reviewers are not authenticated by this prototype.
- UTF-8 plain text/Markdown only, one question per line; numbered and bullet requests supported. No PDF/Word/OCR or semantic retrieval yet. Duplicate normalized questions are collapsed. Duplicate bank entries are rejected; superseding/revision workflow is future work.
- Store input, outputs and bank only in a private user-controlled directory outside any Git working tree. New bank and output files are mode 0600; existing file permissions, disk encryption, backups and access controls are the operator's responsibility. No network or telemetry. No customer data in this public repository, issues, PRs or Trello.
- Only synthetic local QA is documented. No production run, autonomous submission, customer commitment, or actual organization approval is performed. The four-role approval gate, Claudi/Groki audit, Gogoli source validation, Worki/Eighti adapters and EX Recovery integration remain prerequisites outside this candidate. No automatic production export is included.
- Errors return nonzero with generic stderr to avoid spilling confidential details; local audit history is not tamper-evident.
- Chapter 11 is the existing parent chapter per mission register; book updates require their own approved versioned process, no appendix.

