#!/usr/bin/env python3
"""Label / carton / CoA reconciliation arithmetic for research peptide vials.

Deterministic helpers only.  No measured or fitted data is used: every value is
a closed-form function of stated inputs (label claim, net peptide content, fill
tolerance, GS1 AI strings, production date, shelf-life months).

Units
-----
mass        mg            content fraction  0..1
tolerance   fraction      dates             ISO YYYY-MM-DD
GTIN        digits        AI strings        str
"""
import calendar
import datetime as _dt
import re

# --------------------------------------------------------------------------
# 1. GTIN-14 check digit (GS1 mod-10, alternating weights 3,1 from the right)
# --------------------------------------------------------------------------

def gtin14_check_digit(base13: str) -> int:
    """Check digit for a 13-digit GTIN-14 body (14th digit is the check digit)."""
    if not re.fullmatch(r"\d{13}", base13 or ""):
        raise ValueError("base13 must be exactly 13 digits")
    total = 0
    for i, ch in enumerate(base13):
        # 13 data digits: leftmost weight 3, alternating
        weight = 3 if (i % 2 == 0) else 1
        total += weight * int(ch)
    return (10 - total % 10) % 10


def gtin14(base13: str) -> str:
    return base13 + str(gtin14_check_digit(base13))


def validate_gtin14(code: str) -> bool:
    if not re.fullmatch(r"\d{14}", code or ""):
        return False
    return gtin14_check_digit(code[:13]) == int(code[13])


def gtin12_to_14(upc12: str) -> str:
    """A 12-digit UPC-A becomes a 14-digit GTIN by padding two leading zeros."""
    if not re.fullmatch(r"\d{12}", upc12 or ""):
        raise ValueError("upc12 must be exactly 12 digits")
    return gtin14("00" + upc12[:11])


# --------------------------------------------------------------------------
# 2. GS1 Application Identifier table (subset seen on vial labels)
# --------------------------------------------------------------------------
# length_mode: "fixed" (exact digits, no separator needed) or "variable"
# (terminated by FNC1 / end of symbol; max_len is the maximum digit count).

GS1_AI = [
    {"ai": "00", "name": "SSCC", "mode": "fixed", "len": 18, "max_len": 18,
     "meaning": "Serial Shipping Container Code (logistics unit, not a retail unit)",
     "example": "00312345678901234567",
     "note": "18 digits after AI 00; a unit-level 2D code carries 01, not 00"},
    {"ai": "01", "name": "GTIN", "mode": "fixed", "len": 14, "max_len": 14,
     "meaning": "trade item identifier, 14 digits including check digit",
     "example": "0100012345600012",
     "note": "must be 14 digits; 12-digit UPC is padded with two leading zeros"},
    {"ai": "10", "name": "BATCH/LOT", "mode": "variable", "len": None, "max_len": 20,
     "meaning": "lot or batch number, up to 20 characters",
     "example": "10L2412A",
     "note": "variable length: without FNC1 it swallows the next AI"},
    {"ai": "11", "name": "PROD DATE", "mode": "fixed", "len": 6, "max_len": 6,
     "meaning": "production date, YYMMDD",
     "example": "11240115",
     "note": "not an expiry; DD=00 means last day of month"},
    {"ai": "15", "name": "BEST BEFORE", "mode": "fixed", "len": 6, "max_len": 6,
     "meaning": "best-before date, YYMMDD",
     "example": "15260131",
     "note": "alternative date field; do not read it as 17"},
    {"ai": "17", "name": "EXPIRY", "mode": "fixed", "len": 6, "max_len": 6,
     "meaning": "expiration date, YYMMDD",
     "example": "17260131",
     "note": "DD=00 encodes the last day of the month; YY century rule applies"},
    {"ai": "20", "name": "VARIANT", "mode": "fixed", "len": 2, "max_len": 2,
     "meaning": "variant number (two digits)",
     "example": "2001",
     "note": "fixed 2 digits; must not be merged with the following AI"},
    {"ai": "21", "name": "SERIAL", "mode": "variable", "len": None, "max_len": 20,
     "meaning": "serial number, up to 20 characters",
     "example": "21SN000123",
     "note": "variable length: needs FNC1 before any following AI"},
    {"ai": "30", "name": "VAR COUNT", "mode": "variable", "len": None, "max_len": 8,
     "meaning": "variable count (integer, up to 8 digits)",
     "example": "30500",
     "note": "count, not a weight; no decimal point in the element string"},
    {"ai": "37", "name": "COUNT", "mode": "variable", "len": None, "max_len": 8,
     "meaning": "count of trade items (integer)",
     "example": "3712",
     "note": "on a carton label this is vials per carton"},
    {"ai": "90", "name": "INTERNAL", "mode": "variable", "len": None, "max_len": 30,
     "meaning": "mutually agreed field between trading partners",
     "example": "90LBLV03",
     "note": "still variable length: must be FNC1-terminated"},
]

AI_INDEX = {row["ai"]: row for row in GS1_AI}

FNC1 = "\x1d"


def parse_gs1_element_string(s: str):
    """Parse a (parenthesised or FNC1-delimited) GS1 element string into
    [(ai, value), ...].  Parentheses form is the human-readable rendering; the
    FNC1 form is what the DataMatrix carries.  Raises ValueError on an unknown
    AI or a bad length."""
    pairs = []
    if "(" in s:
        for ai, val in re.findall(r"\((\d{2,4})\)([^(]*)", s):
            pairs.append((ai, val))
    else:
        i = 0
        n = len(s)
        while i < n:
            ai = s[i:i + 2]
            if ai not in AI_INDEX:
                raise ValueError(f"unknown AI {ai!r} at offset {i}")
            row = AI_INDEX[ai]
            i = i + 2
            if row["mode"] == "fixed":
                ln = int(row["len"])
                val = s[i:i + ln]
                if len(val) != ln:
                    raise ValueError(f"AI {ai} needs {ln} digits, got {len(val)}")
                i = i + ln
            else:
                end = s.find(FNC1, i)
                if end == -1:
                    end = n
                val = s[i:end]
                if not val or len(val) > int(row["max_len"]):
                    raise ValueError(f"AI {ai} variable field invalid length {len(val)}")
                i = end + (1 if end < n else 0)
            pairs.append((ai, val))
    for ai, val in pairs:
        row = AI_INDEX.get(ai)
        if row is None:
            raise ValueError(f"unknown AI {ai!r}")
        if row["mode"] == "fixed" and len(val) != int(row["len"]):
            raise ValueError(f"AI {ai} needs {row['len']} digits, got {len(val)}")
        if row["mode"] == "variable" and not (0 < len(val) <= int(row["max_len"])):
            raise ValueError(f"AI {ai} variable length {len(val)} out of range")
    return pairs


# --------------------------------------------------------------------------
# 3. Dates: YYMMDD (YY century rule, DD=00 = end of month) and shelf life
# --------------------------------------------------------------------------

def _last_day(year: int, month: int) -> int:
    return calendar.monthrange(year, month)[1]


def yy_century(yy: int, ref_year: int) -> int:
    """GS1 century rule: a YY more than ref_year+49 is in the 1900s."""
    ref_yy = ref_year % 100
    return 1900 + yy if yy > ref_yy + 49 else 2000 + yy


def parse_yymmdd(s: str, ref_year: int = 2026) -> _dt.date:
    if not re.fullmatch(r"\d{6}", s or ""):
        raise ValueError("date field must be 6 digits YYMMDD")
    yy, mm, dd = int(s[:2]), int(s[2:4]), int(s[4:6])
    year = yy_century(yy, ref_year)
    if not (1 <= mm <= 12):
        raise ValueError(f"month out of range: {s}")
    last = _last_day(year, mm)
    if dd == 0:              # GS1 convention: DD = 00 -> last day of month
        dd = last
    if not (1 <= dd <= last):
        raise ValueError(f"day out of range: {s}")
    return _dt.date(year, mm, dd)


def format_yymmdd(d: _dt.date) -> str:
    return f"{d.year % 100:02d}{d.month:02d}{d.day:02d}"


def add_months(d: _dt.date, months: int, convention: str = "end_of_month") -> _dt.date:
    """Add calendar months.  convention='end_of_month' returns the last day of
    the target month (label expiry convention); 'same_day' keeps the day and
    clamps to the month length."""
    total = (d.year * 12 + (d.month - 1)) + months
    year, month = divmod(total, 12)
    month += 1
    last = _last_day(year, month)
    if convention == "end_of_month":
        return _dt.date(year, month, last)
    if convention == "same_day":
        return _dt.date(year, month, min(d.day, last))
    raise ValueError(f"unknown convention {convention!r}")


def days_between(a: _dt.date, b: _dt.date) -> int:
    return (b - a).days


# --------------------------------------------------------------------------
# 4. Fill mass, peptide content and label claim arithmetic
# --------------------------------------------------------------------------

def fill_window(target_mg: float, tol_frac: float):
    """Min and max powder mass for a target fill and a symmetric tolerance."""
    return target_mg * (1 - tol_frac), target_mg * (1 + tol_frac)


def peptide_mg(powder_mg: float, content_frac: float) -> float:
    return powder_mg * content_frac


def required_fill_mg(claim_mg: float, content_frac: float, tol_frac: float = 0.0) -> float:
    """Powder mass needed so that the LOWER tolerance bound still contains the
    claimed peptide mass:  claim / (content * (1 - tol))."""
    if not (0 < content_frac <= 1):
        raise ValueError("content_frac must be in (0, 1]")
    if not (0 <= tol_frac < 1):
        raise ValueError("tol_frac must be in [0, 1)")
    return claim_mg / (content_frac * (1 - tol_frac))


def overfill_pct(target_fill: float, claim_mg: float) -> float:
    return (target_fill / claim_mg - 1.0) * 100.0


def delivered_bounds(claim_mg: float, content_frac: float, tol_frac: float):
    """Delivered peptide (mg) at the low and high fill bounds when the powder
    target equals the label claim (no deliberate overfill)."""
    lo, hi = fill_window(claim_mg, tol_frac)
    return peptide_mg(lo, content_frac), peptide_mg(hi, content_frac)


# --------------------------------------------------------------------------
# 5. Three-document reconciliation engine (vial label / carton label / CoA)
# --------------------------------------------------------------------------
# verdict: "consistent"  - no blocking finding and no open query
#          "query"       - at least one finding that needs a supplier reply
#          "blocked"     - at least one arithmetic contradiction

NORM_RE = re.compile(r"[\s\-_/]+")


def norm_lot(s: str) -> str:
    return NORM_RE.sub("", (s or "")).upper()


def norm_storage(s: str) -> str:
    t = (s or "").lower()
    t = t.replace("\u2013", "-").replace("\u2014", "-").replace(" ", "")
    t = t.replace("degreesc", "c").replace("\u00b0c", "c").replace("degc", "c")
    t = t.replace("\u2264", "<=").replace("\u2265", ">=")
    return t


def reconcile(rec: dict) -> dict:
    """Apply the documented check list to one record.

    rec keys (all optional unless noted):
      vial_lot, carton_lot, coa_lot           str  (at least coa_lot required)
      vial_mass_mg, coa_mass_mg               float
      claim_kind                              'peptide' | 'as-is' | 'unspecified'
      content_frac                            float 0..1
      fill_tol_frac                           float
      declared_fill_mg                        float (optional)
      storage_vial, storage_carton, storage_coa  str
      label_version                           str
      expiry_yymmdd                           str  6 digits
      prod_date                               ISO date string
      shelf_life_months                       int
      gtin14                                  str  (14 digits, optional)
      serial                                  str
      pack_qty_carton, pack_qty_coa           int
    Returns {"verdict": ..., "codes": [...], "notes": [...]}.
    """
    codes = []
    notes = []

    def add(code, note=None):
        if code not in codes:
            codes.append(code)
        if note:
            notes.append(note)

    # L01/L02 lot identity across the three documents
    lots = {"vial": rec.get("vial_lot"), "carton": rec.get("carton_lot"),
            "coa": rec.get("coa_lot")}
    present = {k: v for k, v in lots.items() if v}
    raw_vals = set(present.values())
    norm_vals = {norm_lot(v) for v in present.values()}
    if len(norm_vals) > 1:
        add("L01_LOT_MISMATCH", f"lots differ: {sorted(present.items())}")
    elif len(raw_vals) > 1:
        add("L02_LOT_FORMAT_ONLY", "same lot after removing separators/case")
    if "coa" not in present:
        add("L02b_COA_LOT_MISSING")

    # L03 labelled mass must agree between vial label and CoA
    vm, cm = rec.get("vial_mass_mg"), rec.get("coa_mass_mg")
    if vm is not None and cm is not None and abs(vm - cm) > 0.01:
        add("L03_MASS_MISMATCH", f"vial {vm} mg vs CoA {cm} mg")
    if vm is None:
        add("L03b_VIAL_MASS_MISSING")

    # L04 claim basis must be stated
    kind = rec.get("claim_kind", "unspecified")
    if kind == "unspecified":
        add("L04_CLAIM_BASIS_UNSPECIFIED")

    # L05 shortfall when the label claims peptide mass
    content = rec.get("content_frac")
    claim = cm if cm is not None else vm
    tol = rec.get("fill_tol_frac", 0.0) or 0.0
    span = None
    if content is not None and claim is not None:
        if rec.get("declared_fill_mg") is not None:
            lo_f, hi_f = fill_window(rec["declared_fill_mg"], tol)
            lo_p, hi_p = peptide_mg(lo_f, content), peptide_mg(hi_f, content)
        else:
            lo_p, hi_p = delivered_bounds(claim, content, tol)
        span = (lo_p, hi_p)
        if kind == "peptide" and lo_p < claim - 1e-9:
            add("L05_PEPTIDE_SHORTFALL",
                f"lower bound {lo_p:.3f} mg peptide vs claim {claim} mg")
        if kind == "as-is" and content < 1.0:
            add("L06_BASIS_READING_GAP",
                f"as-is label at content {content:.2f} carries {claim * content:.2f} mg peptide")

    # L07 storage statements
    s_v, s_c, s_k = (norm_storage(rec.get(k) or "") for k in
                     ("storage_vial", "storage_carton", "storage_coa"))
    ss = [x for x in (s_v, s_c, s_k) if x]
    if len(set(ss)) > 1:
        add("L07_STORAGE_MISMATCH", f"storage text differs: {sorted(set(ss))}")
    if not rec.get("storage_coa"):
        add("L07b_COA_STORAGE_MISSING")

    # L08 label version
    if not rec.get("label_version"):
        add("L08_LABEL_VERSION_MISSING")

    # L09/L10 expiry arithmetic
    exp_s = rec.get("expiry_yymmdd")
    if exp_s:
        try:
            exp = parse_yymmdd(exp_s)
        except ValueError as exc:
            exp = None
            add("L09_EXPIRY_INVALID", str(exc))
        if exp is not None and rec.get("prod_date") and rec.get("shelf_life_months") is not None:
            prod = _dt.date.fromisoformat(rec["prod_date"])
            eom = add_months(prod, int(rec["shelf_life_months"]), "end_of_month")
            same = add_months(prod, int(rec["shelf_life_months"]), "same_day")
            if exp > eom + _dt.timedelta(days=1):
                add("L10_EXPIRY_BEYOND_SHELF_LIFE",
                    f"expiry {exp} > shelf-life end {eom}")
            elif exp == same and same != eom:
                add("L10b_EXPIRY_SAME_DAY_CONVENTION",
                    f"expiry {exp} uses the same-day reading, {days_between(same, eom)} days short of {eom}")
    else:
        add("L09b_EXPIRY_MISSING")

    # L11 GTIN check digit
    g = rec.get("gtin14")
    if g is not None and not validate_gtin14(g):
        add("L11_GTIN_CHECKSUM_INVALID", f"gtin14 {g} fails mod-10")
    if g is None:
        add("L11b_GTIN_MISSING")

    # L12 serial
    if not rec.get("serial"):
        add("L12_SERIAL_MISSING")

    # L13 pack quantity
    q1, q2 = rec.get("pack_qty_carton"), rec.get("pack_qty_coa")
    if q1 is not None and q2 is not None and q1 != q2:
        add("L13_PACK_QTY_MISMATCH", f"carton {q1} vs CoA {q2}")

    blocking = any(c.startswith(("L01_", "L03_", "L05_", "L07_", "L09_", "L10_", "L11_", "L13_"))
                   for c in codes)
    query = any(c.startswith(("L02", "L03b", "L04", "L06", "L07b", "L08", "L09b", "L10b", "L11b", "L12"))
                for c in codes)
    verdict = "blocked" if blocking else ("query" if query else "consistent")
    return {"verdict": verdict, "codes": codes, "notes": notes,
            "peptide_span_mg": span}


# --------------------------------------------------------------------------
# 6. Self-test
# --------------------------------------------------------------------------

def _selftest():
    checks = []

    def ok(name, cond):
        checks.append((name, bool(cond)))
        if not cond:
            raise AssertionError(name)

    # --- GTIN-14
    ok("GTIN textbook 00012345600012 valid", validate_gtin14("00012345600012"))
    ok("GTIN check digit of 0001234560001 is 2", gtin14_check_digit("0001234560001") == 2)
    ok("GTIN check digit changes when last data digit changes",
       gtin14_check_digit("0001234560001") != gtin14_check_digit("0001234560002"))
    ok("GTIN-14 all zeros has check digit 0", gtin14("0000000000000") == "00000000000000")
    ok("A valid GTIN fails when one digit is changed",
       not validate_gtin14("00012345600013"))
    ok("UPC-12 pads to GTIN-14 with two leading zeros",
       gtin12_to_14("012345678905") == "00012345678905")
    ok("GTIN with a non-digit is rejected", not validate_gtin14("0001234560001X"))
    # check digit is 0..9 and every base13 yields a valid code
    for b in ("0000000000001", "0000000000099", "0950110153000", "9876543210987"):
        ok(f"round-trip {b}", validate_gtin14(gtin14(b)))

    # --- GS1 AI parsing
    p = parse_gs1_element_string("(01)00012345600012(17)260131(10)L2412A(21)SN000123")
    ok("parenthesised parse yields 4 pairs", [a for a, _ in p] == ["01", "17", "10", "21"])
    ok("GTIN value preserved", p[0][1] == "00012345600012")
    ok("expiry value preserved", p[1][1] == "260131")
    flat = "0100012345600012" + "17260131" + "10L2412A" + FNC1 + "21SN000123"
    p2 = parse_gs1_element_string(flat)
    ok("FNC1 element string parses to the same 4 AIs", [a for a, _ in p2] == ["01", "17", "10", "21"])
    ok("FNC1 form keeps lot separate from serial", p2[2][1] == "L2412A" and p2[3][1] == "SN000123")
    # without FNC1 the variable field swallows the rest -> single AI 10
    p3 = parse_gs1_element_string("0100012345600012" + "17260131" + "10L2412A21SN000123")
    ok("missing FNC1 merges lot+serial into AI 10", len(p3) == 3 and p3[-1][0] == "10"
       and "21" in p3[-1][1])
    ok("short GTIN rejected", _raises(lambda: parse_gs1_element_string("(01)12345")))
    ok("unknown AI rejected", _raises(lambda: parse_gs1_element_string("(99)1")))

    # --- dates
    ok("YY 26 -> 2026", yy_century(26, 2026) == 2026)
    ok("YY 99 -> 1999 under ref 2026", yy_century(99, 2026) == 1999)
    ok("YY 75 -> 2075 (boundary: not more than ref+49)", yy_century(75, 2026) == 2075)
    ok("YY 76 -> 1976 (one past the boundary)", yy_century(76, 2026) == 1976)
    ok("DD=00 -> last day of January", parse_yymmdd("260100") == _dt.date(2026, 1, 31))
    ok("DD=00 -> last day of February 2026 (28)", parse_yymmdd("260200") == _dt.date(2026, 2, 28))
    ok("DD=00 -> last day of February 2028 (29)", parse_yymmdd("280200") == _dt.date(2028, 2, 29))
    ok("February 30 is invalid", _raises(lambda: parse_yymmdd("260230")))
    ok("month 13 is invalid", _raises(lambda: parse_yymmdd("261301")))
    ok("plain date parses", parse_yymmdd("260131") == _dt.date(2026, 1, 31))
    ok("format round-trip", format_yymmdd(_dt.date(2026, 1, 31)) == "260131")
    prod = _dt.date(2024, 1, 15)
    ok("+24 months end-of-month = 2026-01-31", add_months(prod, 24, "end_of_month") == _dt.date(2026, 1, 31))
    ok("+24 months same-day = 2026-01-15", add_months(prod, 24, "same_day") == _dt.date(2026, 1, 15))
    ok("end-of-month vs same-day gap is 16 days",
       days_between(add_months(prod, 24, "same_day"), add_months(prod, 24, "end_of_month")) == 16)
    ok("+1 month from Jan 31 clamps to Feb 28 (2025)",
       add_months(_dt.date(2025, 1, 31), 1, "same_day") == _dt.date(2025, 2, 28))
    ok("+1 month end-of-month from Jan 15 = Feb 28",
       add_months(_dt.date(2025, 1, 15), 1, "end_of_month") == _dt.date(2025, 2, 28))

    # --- fill / content
    ok("fill window 10.5 mg +/-3 % = 10.185..10.815",
       fill_window(10.5, 0.03) == (10.185000000000002, 10.815000000000001)
       or abs(fill_window(10.5, 0.03)[0] - 10.185) < 1e-9)
    ok("required fill: 10 mg claim at 85 % content, 0 % tol = 11.7647 mg",
       abs(required_fill_mg(10, 0.85, 0.0) - 11.764705882) < 1e-6)
    ok("required fill with 3 % tol = 12.12856 mg",
       abs(required_fill_mg(10, 0.85, 0.03) - 12.128562765) < 1e-6)
    ok("overfill of 12.12856 mg over 10 mg claim = 21.29 %",
       abs(overfill_pct(required_fill_mg(10, 0.85, 0.03), 10) - 21.28562765) < 1e-4)
    lo, hi = delivered_bounds(10, 0.85, 0.03)
    ok("no overfill, 10 mg powder, 85 % content, +/-3 %: low bound 8.245 mg",
       abs(lo - 8.245) < 1e-9)
    ok("high bound 8.755 mg", abs(hi - 8.755) < 1e-9)
    ok("lower bound at required fill equals the claim",
       abs(peptide_mg(fill_window(required_fill_mg(10, 0.85, 0.03), 0.03)[0], 0.85) - 10) < 1e-9)
    ok("content 1.0 returns the claim at zero tolerance",
       abs(required_fill_mg(10, 1.0, 0.0) - 10) < 1e-12)
    ok("higher tolerance always requires a larger fill",
       required_fill_mg(10, 0.85, 0.05) > required_fill_mg(10, 0.85, 0.03))

    # --- reconciliation
    base = dict(coa_lot="L2412A", vial_lot="L2412A", carton_lot="L2412A",
                vial_mass_mg=10.0, coa_mass_mg=10.0, claim_kind="peptide",
                content_frac=0.85, fill_tol_frac=0.03, declared_fill_mg=12.13,
                storage_vial="2-8 C", storage_carton="2-8 C", storage_coa="2-8 C",
                label_version="V03", expiry_yymmdd="260131",
                prod_date="2024-01-15", shelf_life_months=24, gtin14="00012345600012",
                serial="SN000123", pack_qty_carton=10, pack_qty_coa=10)
    r = reconcile(base)
    ok("well-formed record is consistent", r["verdict"] == "consistent" and r["codes"] == [])
    r = reconcile({**base, "coa_lot": "L2412B"})
    ok("lot mismatch is blocked", r["verdict"] == "blocked" and "L01_LOT_MISMATCH" in r["codes"])
    r = reconcile({**base, "vial_lot": " l2412a "})
    ok("case/space lot difference only normalises", r["verdict"] == "query"
       and "L02_LOT_FORMAT_ONLY" in r["codes"])
    r = reconcile({**base, "declared_fill_mg": 10.5})
    ok("declared fill 10.5 mg at 85 % is short of a 10 mg peptide claim",
       "L05_PEPTIDE_SHORTFALL" in r["codes"] and r["verdict"] == "blocked")
    r = reconcile({**base, "declared_fill_mg": 12.13})
    ok("declared fill 12.13 mg clears the 10 mg claim",
       "L05_PEPTIDE_SHORTFALL" not in r["codes"])
    r = reconcile({**base, "claim_kind": "unspecified"})
    ok("unspecified basis is a query", r["verdict"] == "query" and "L04_CLAIM_BASIS_UNSPECIFIED" in r["codes"])
    r = reconcile({**base, "claim_kind": "as-is", "declared_fill_mg": 10.0})
    ok("as-is claim at 85 % content flags the reading gap",
       "L06_BASIS_READING_GAP" in r["codes"])
    r = reconcile({**base, "storage_coa": "room temperature"})
    ok("storage mismatch is blocked", "L07_STORAGE_MISMATCH" in r["codes"] and r["verdict"] == "blocked")
    r = reconcile({**base, "expiry_yymmdd": "260230"})
    ok("Feb 30 expiry is invalid", "L09_EXPIRY_INVALID" in r["codes"])
    r = reconcile({**base, "expiry_yymmdd": "260115"})
    ok("same-day expiry flags the convention gap", "L10b_EXPIRY_SAME_DAY_CONVENTION" in r["codes"])
    r = reconcile({**base, "expiry_yymmdd": "260601"})
    ok("expiry after shelf-life end is blocked", "L10_EXPIRY_BEYOND_SHELF_LIFE" in r["codes"])
    r = reconcile({**base, "gtin14": "00012345600013"})
    ok("bad check digit is blocked", "L11_GTIN_CHECKSUM_INVALID" in r["codes"])
    r = reconcile({**base, "label_version": ""})
    ok("missing label version is a query", r["verdict"] == "query" and "L08_LABEL_VERSION_MISSING" in r["codes"])
    r = reconcile({**base, "pack_qty_carton": 12})
    ok("pack quantity mismatch is blocked", "L13_PACK_QTY_MISMATCH" in r["codes"])
    r = reconcile({**base, "serial": None})
    ok("missing serial is a query", r["verdict"] == "query" and "L12_SERIAL_MISSING" in r["codes"])
    r = reconcile({**base, "storage_coa": "2 \u2013 8 \u00b0C"})
    ok("dash and degree-sign variants normalise", "L07_STORAGE_MISMATCH" not in r["codes"])

    passed = sum(1 for _, c in checks if c)
    print(f"selftest: {passed}/{len(checks)} checks passed")
    return passed == len(checks)


def _raises(fn):
    try:
        fn()
        return False
    except Exception:
        return True


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Label/CoA reconciliation arithmetic")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--gtin", help="13-digit body or 14-digit GTIN to check")
    ap.add_argument("--fill", nargs=3, metavar=("CLAIM_MG", "CONTENT", "TOL"),
                    help="required fill at a claim, content fraction and tolerance")
    ap.add_argument("--expiry", nargs=3, metavar=("PROD_ISO", "MONTHS", "YYMMDD"))
    args = ap.parse_args()
    if args.selftest:
        raise SystemExit(0 if _selftest() else 1)
    if args.gtin:
        if len(args.gtin) == 14:
            print(f"valid={validate_gtin14(args.gtin)} check_digit_expected={gtin14_check_digit(args.gtin[:13])}")
        else:
            print(f"base13={args.gtin} gtin14={gtin14(args.gtin)}")
    if args.fill:
        claim, content, tol = float(args.fill[0]), float(args.fill[1]), float(args.fill[2])
        req = required_fill_mg(claim, content, tol)
        print(f"required_fill_mg={req:.4f} overfill_pct={overfill_pct(req, claim):.2f} "
              f"delivered_bounds={delivered_bounds(claim, content, tol)}")
    if args.expiry:
        prod = _dt.date.fromisoformat(args.expiry[0])
        months = int(args.expiry[1])
        eom = add_months(prod, months, "end_of_month")
        same = add_months(prod, months, "same_day")
        print(f"end_of_month={eom} ({format_yymmdd(eom)}) same_day={same} ({format_yymmdd(same)}) "
              f"gap_days={days_between(same, eom)} vs_label={args.expiry[2]}")
    if not any([args.selftest, args.gtin, args.fill, args.expiry]):
        ap.print_help()
