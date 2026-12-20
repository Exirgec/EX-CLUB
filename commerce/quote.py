"""EX COMMERCE: synthetic CAD cross-border quotes; no live tax or payment."""
from pos.store import tax

def quote(subtotal, shipping, duty_bps, tax_bps, fx_bps):
    for v in (subtotal, shipping, duty_bps, tax_bps, fx_bps):
        if type(v) is not int or v < 0 or v > 10**9:
            raise ValueError("Invalid integer input")
    if duty_bps > 10000 or tax_bps > 10000 or not 0 < fx_bps <= 100000:
        raise ValueError("Invalid demo rate")
    duty = tax(subtotal, duty_bps)
    levy = tax(subtotal + shipping + duty, tax_bps)
    total = subtotal + shipping + duty + levy
    return dict(mode="SYNTHETIC_ONLY", currency="CAD", subtotal=subtotal,
                shipping=shipping, duty=duty, tax=levy, total=total,
                usd_preview=tax(total, fx_bps))

def journal_preview(q):
    return [(a,n) for a,n in [
        ("demo_cash",q["total"]),("demo_revenue",-q["subtotal"]),
        ("demo_shipping",-q["shipping"]),("demo_duty",-q["duty"]),
        ("demo_tax",-q["tax"])] if n]
