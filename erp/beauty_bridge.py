"""EX ERP: local synthetic POS-to-ledger integration, no remote writes."""
from collections import Counter
from sqlite3 import IntegrityError
from pos.store import demo_id

PREFIX = "DEMO-EXIR-BEAUTY-POS:"
ACCOUNTS = ("demo_cash", "demo_revenue", "demo_tax_payable")

def journal_lines(receipt):
    if receipt["mode"] != "SYNTHETIC_ONLY" or receipt["currency"] != "CAD" or receipt["payment"] != "SIMULATED":
        raise ValueError("Only synthetic CAD receipts")
    if receipt["kind"] not in ("SALE", "REFUND"):
        raise ValueError("Unknown event type")
    demo_id(receipt["id"]); demo_id(receipt["pod"])
    sub, tax, total = (receipt[k] for k in ("subtotal_minor", "tax_minor", "total_minor"))
    if any(type(n) is not int or n < 0 for n in (sub,tax,total)) or total != sub+tax:
        raise ValueError("Invalid totals")
    sign = 1 if receipt["kind"] == "SALE" else -1
    return [(a,sign*n) for a,n in zip(ACCOUNTS,(total,-sub,-tax)) if n]

def sync(pos, ledger, pod):
    """Replay committed events; exact duplicates are safe, conflicts fail closed.
    Use an isolated ledger per POS source/POD; no concurrent POS mutations during
    reconciliation. Zero-value receipts are counted but create no journal.
    """
    demo_id(pod)
    ids = [r[0] for r in pos.db.execute(
        "SELECT id FROM pos_events WHERE pod=? ORDER BY rowid",(pod,))]
    namespace = PREFIX+pod+":"
    if ledger.db.execute("SELECT 1 FROM journals WHERE substr(id,1,?) != ? LIMIT 1",(len(namespace),namespace)).fetchone():
        raise ValueError("Use a dedicated ledger for this source/POD; no aggregate postings")
    expected = {}
    zero = 0
    for key in ids:
        lines = journal_lines(pos.receipt(key))
        if lines:
            expected[namespace+key] = sorted(lines)
        else:
            zero += 1
    existing = dict()
    for key, in ledger.db.execute("SELECT id FROM journals WHERE substr(id,1,?) = ?",(len(namespace),namespace)):
        existing[key] = sorted(ledger.db.execute(
            "SELECT account,amount FROM lines WHERE journal=?",(key,)).fetchall())
    if set(existing)-set(expected) or any(existing[k]!=expected[k] for k in existing):
        raise ValueError("Ledger/source conflict; manual audit required")
    posted=0
    for key, lines in expected.items():
        if key in existing:
            continue
        try:
            ledger.post(key,lines)
            posted+=1
        except IntegrityError:
            actual=sorted(ledger.db.execute("SELECT account,amount FROM lines WHERE journal=?",(key,)).fetchall())
            if actual!=lines:
                raise ValueError("Conflicting journal")
    observed = Counter()
    for account, amount in ledger.db.execute(
        "SELECT account,amount FROM lines WHERE substr(journal,1,?) = ?",(len(namespace),namespace)):
        observed[account] += amount
    observed = {a:n for a,n in observed.items() if n}
    report=pos.report(pod)
    if observed != report["erp_preview"]:
        raise ValueError("Reconciliation failed; stop and investigate")
    return {"mode":"SYNTHETIC_ONLY","pod":pod,"events":len(ids),
            "new_journals":posted,"zero_events":zero,"balances":observed,
            "reconciled":True}

def frappe_preview(receipt, company, account_mapping):
    """Offline Journal Entry candidate (not submitted; no API or credentials).
    Explicit account mapping required; amounts are exact decimal CAD strings.
    """
    if not isinstance(company,str) or not company.startswith("DEMO-"):
        raise ValueError("Synthetic company required")
    if set(account_mapping)!=set(ACCOUNTS) or len(set(account_mapping.values()))!=3 or any(not isinstance(a,str) or not a.startswith("DEMO-") for a in account_mapping.values()):
        raise ValueError("Explicit distinct synthetic account mapping required")
    def cad(n):
        return f"{n//100}.{n%100:02d}"
    lines=journal_lines(receipt)
    if not lines:
        raise ValueError("Zero receipt requires no journal")
    return {"doctype":"Journal Entry","company":company,"voucher_type":"Journal Entry",
            "user_remark":PREFIX+receipt["pod"]+":"+receipt["id"],"docstatus":0,
            "accounts":[{"account":account_mapping[a],
                         "debit_in_account_currency":cad(max(n,0)),
                         "credit_in_account_currency":cad(max(-n,0))} for a,n in lines]}
