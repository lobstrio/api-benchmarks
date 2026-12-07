"""Miami, FL, recently sold, the vendor's first page: how many homes, and how many with their sale price and their
sale date: results/sold.json and a table. A sale price is a number (OpenWeb Ninja's soldPrice "$470,000" is text,
its unformattedPrice the number); a date is any non-empty sale date or timestamp."""
import json
from common import ROOT, homes
from parse_get import number, filled

PRICE = ("unformattedPrice", "lastSoldPrice", "price")
DATE = ("dateSold", "lastSoldDate", "date_sold", "soldDate")


def sale(h):
    s = h.get("sold") if isinstance(h.get("sold"), dict) else None
    if s:  # lobstr.io: sold {price, date}
        return isinstance(s.get("price"), (int, float)), bool(s.get("date"))
    objs = [h.get(k) for k in ("price", "listingSoldPrice") if isinstance(h.get(k), dict)]  # RealtyAPI, Apify
    return number(h, PRICE) or any(number(o, ("value", "amount")) for o in objs), filled(h, DATE)


if __name__ == "__main__":
    out = {}
    for vdir in sorted((ROOT / "raw").iterdir()):
        f = vdir / "sold" / "miami-0.json"
        if not f.exists():
            continue
        a = json.loads(f.read_text())
        hs = homes(a["json"]) if a["status"] in (200, 201) else []
        ps = [sale(h) for h in hs]
        out[vdir.name] = {"status": a["status"], "seconds": a["seconds"], "homes": len(hs),
                          "sale_price": sum(p for p, _ in ps), "sale_date": sum(d for _, d in ps)}
    (ROOT / "results" / "sold.json").write_text(json.dumps(out, indent=1))
    for v, r in out.items():
        print(v.ljust(14), r)
