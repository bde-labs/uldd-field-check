import contextlib
import io
import os
import sys
import unittest
from typing import List, Optional, Tuple, Union

from uldd_field_check import rules
from uldd_field_check.checks import Finding, run_checks
from uldd_field_check.cli import main
from uldd_field_check.model import parse_date, parse_xml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def xml(*parts: str) -> bytes:
    return ("<MESSAGE>" + "".join(parts) + "</MESSAGE>").encode("ascii")


def person(*parts: str) -> str:
    return "<INDIVIDUAL>" + "".join(parts) + "</INDIVIDUAL>"


def el(name: str, value: str) -> str:
    return "<%s>%s</%s>" % (name, value, name)


def findings(blob: bytes, gse: str = "fannie", date: Optional[Tuple[int, int, int]] = None) -> List[Finding]:
    nodes, problem = parse_xml(blob)
    assert nodes is not None, problem
    return run_checks(nodes, gse, date)


def codes(blob: bytes, gse: str = "fannie", date: Optional[Tuple[int, int, int]] = None) -> List[str]:
    return [f.code for f in findings(blob, gse, date)]


def run(args: List[str], stdin: Optional[Union[str, bytes]] = None) -> List[object]:
    out, err = io.StringIO(), io.StringIO()
    saved = sys.stdin
    if stdin is not None:
        raw = stdin if isinstance(stdin, bytes) else stdin.encode("ascii")
        sys.stdin = io.TextIOWrapper(io.BytesIO(raw), encoding="ascii")
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(args)
    finally:
        sys.stdin = saved
    return [code, out.getvalue(), err.getvalue()]


def sample(name: str) -> str:
    return os.path.join(ROOT, "samples", name)


class UlddTests(unittest.TestCase):
    def test_digit_identifiers(self) -> None:
        name = rules.DIGIT_IDS[0]
        for good in ("1", "9", "1234567890", "10"):
            self.assertEqual(codes(xml(el(name, good))), [], good)
        for bad in ("", "0", "012", "12345678901", "12a", " 12", "1.5"):
            self.assertEqual(codes(xml(el(name, bad))), ["identifier-format"], bad)
        for other in rules.DIGIT_IDS[1:]:
            self.assertEqual(codes(xml(el(other, "01"))), ["identifier-format"])
        found = findings(xml(el(name, "07")))
        self.assertEqual(found[0].label, name + "[1]")
        self.assertEqual(found[0].source, rules.SRC_IDS)

    def test_mi_certificate_identifier(self) -> None:
        for good in ("", "A", "ABCDEFGHIJ", "1234567890"):
            self.assertEqual(codes(xml(el(rules.MI_ID, good))), [], good)
        for bad in ("ABCDEFGHIJK", "0", "0AB"):
            self.assertEqual(codes(xml(el(rules.MI_ID, bad))), ["identifier-format"], bad)
        self.assertEqual(findings(xml(el(rules.MI_ID, "0")))[0].source, rules.SRC_MI)

    def test_names_match_by_local_name_ignoring_namespace_and_path(self) -> None:
        wrapped = b'<a:Root xmlns:a="urn:x" xmlns="urn:y"><b><c><a:' + rules.MI_ID.encode("ascii") + b">01</a:" + rules.MI_ID.encode("ascii") + b"></c></b></a:Root>"
        self.assertEqual(codes(wrapped), ["identifier-format"])
        self.assertEqual(codes(xml(el(rules.MI_ID.lower(), "01"))), [])

    def test_email_rules(self) -> None:
        ok = person(el(rules.EMAIL, "a@b"))
        self.assertEqual(codes(xml(ok)), [])
        self.assertEqual(codes(xml(person(el(rules.EMAIL, "a" * 98 + "@b")))), [])
        self.assertEqual(codes(xml(person(el(rules.EMAIL, "a" * 99 + "@b")))), ["email-format"])
        for bad in ("", "ab", "a@b@c"):
            self.assertEqual(codes(xml(person(el(rules.EMAIL, bad)))), ["email-format"], bad)
        self.assertEqual(codes(xml(el(rules.EMAIL, "ab"))), [])

    def test_telephone_rules_and_warning(self) -> None:
        self.assertEqual(codes(xml(person(el(rules.PHONE, "5550100123")))), [])
        for bad in ("555-0100123", "55501001234", "5550100x23", "+15550100123"):
            self.assertEqual(codes(xml(person(el(rules.PHONE, bad)))), ["telephone-format"], bad)
        for short in ("", "1", "555010012"):
            got = findings(xml(person(el(rules.PHONE, short))))
            self.assertEqual([f.severity for f in got], ["warning"], short)
            self.assertEqual([f.code for f in got], ["telephone-short"])

    def test_role_and_preference(self) -> None:
        for role in rules.ROLES:
            self.assertEqual(codes(xml(person(el(rules.ROLE, role)))), [])
        for bad in ("home", "Cell", ""):
            self.assertEqual(codes(xml(person(el(rules.ROLE, bad)))), ["contact-role"], bad)
        for good in ("true", "false"):
            self.assertEqual(codes(xml(person(el(rules.PREFERENCE, good)))), [])
        for bad in ("True", "yes", ""):
            self.assertEqual(codes(xml(person(el(rules.PREFERENCE, bad)))), ["contact-preference"], bad)

    def test_fannie_contact_counts_are_per_individual(self) -> None:
        four = person(*[el(rules.EMAIL, "a@b")] * 4)
        three = person(*[el(rules.EMAIL, "a@b")] * 3, *[el(rules.PHONE, "5550100123")] * 3)
        self.assertEqual(codes(xml(four)), ["too-many-email"])
        self.assertEqual(codes(xml(four), "freddie"), [])
        self.assertEqual(codes(xml(three, three)), [])
        self.assertEqual(codes(xml(person(*[el(rules.PHONE, "5550100123")] * 4))), ["too-many-telephone"])
        self.assertEqual(findings(xml(three, four))[0].label, "INDIVIDUAL[2]")

    def test_contacts_outside_an_individual_are_not_checked(self) -> None:
        self.assertEqual(codes(xml("<LEGAL_ENTITY>" + el(rules.EMAIL, "bad") + el(rules.ROLE, "x") + "</LEGAL_ENTITY>")), [])

    def test_project_classification(self) -> None:
        for good in rules.CLASSES:
            self.assertEqual(codes(xml(el(rules.CLASSIFICATION, good))), [], good)
        got = findings(xml(el(rules.CLASSIFICATION, "Q")))
        self.assertEqual([f.code for f in got], ["retired-or-date-limited"])
        self.assertIn("Aug 3, 2026", got[0].reason)
        for bad in ("X", "q", "", "12", "A"):
            self.assertEqual(codes(xml(el(rules.CLASSIFICATION, bad))), ["project-classification"], bad)

    def test_cost_line_cardinality_and_dates(self) -> None:
        def costs(n: int) -> bytes:
            return xml(*[el("ClosingCostFundsType", "x")] * n)

        def downs(n: int) -> bytes:
            return xml(*["<DOWN_PAYMENT/>"] * n)

        before, after = (2027, 11, 7), (2027, 11, 8)
        for build in (costs, downs):
            self.assertEqual(codes(build(4), "freddie", before), [])
            self.assertEqual(codes(build(5), "freddie", before), ["cost-line-cardinality"])
            self.assertEqual(codes(build(5), "freddie", after), [])
            self.assertEqual(codes(build(12), "freddie", after), [])
            self.assertEqual(codes(build(13), "freddie", after), ["cost-line-cardinality"])
            self.assertEqual(codes(build(13), "fannie", after), [])
        mixed = xml(*[el("ClosingCostFundsType", "x")] * 3, *[el("ClosingCostSourceType", "x")] * 5)
        self.assertEqual(findings(mixed, "freddie", before)[0].label, "closing-cost")

    def test_dates_and_missing_delivery_date(self) -> None:
        self.assertEqual(parse_date("2027-11-08"), (2027, 11, 8))
        self.assertEqual(parse_date("2028-02-29"), (2028, 2, 29))
        for bad in ("2027-02-29", "2027-13-01", "2027-1-01", "20271108", "2027-11-08x", "2027-00-10", "abcd-ef-gh", ""):
            self.assertIsNone(parse_date(bad), bad)
        blob = xml(*["<DOWN_PAYMENT/>"] * 5).decode("ascii")
        want = [2, "", "error: --delivery-date is required when more than 4 closing-cost or down-payment groups are found (--gse freddie)" + chr(10)]
        self.assertEqual(run(["--gse", "freddie", "-"], blob), want)
        self.assertEqual(run(["--gse", "freddie", "--delivery-date", "2027-11-08", "-"], blob)[0], 0)
        self.assertEqual(run(["-"], blob)[0], 0)
        got = run(["--delivery-date", "2027-02-30", "-"], blob)
        self.assertEqual(got, [2, "", "error: --delivery-date: expected a real date written YYYY-MM-DD" + chr(10)])

    def test_unreadable_xml_exits_two(self) -> None:
        self.assertEqual(run(["-"], "<MESSAGE>"), [2, "", "error: -: not-well-formed" + chr(10)])
        self.assertEqual(run(["-"], ""), [2, "", "error: -: not-well-formed" + chr(10)])
        self.assertEqual(run(["-"], "<a/><b/>"), [2, "", "error: -: not-well-formed" + chr(10)])
        doctype = '<!DOCTYPE a [<!ENTITY e "x">]><a>&e;</a>'
        self.assertEqual(run(["-"], doctype), [2, "", "error: -: dtd-not-allowed (a DOCTYPE could expand entities)" + chr(10)])
        self.assertEqual(run(["-"], b"<a>" + bytes(rules.MAX_BYTES) + b"</a>")[0], 2)
        code, out, err = run(["missing.xml"])
        self.assertEqual([code, out, err], [2, "", "error: missing.xml: cannot read the file" + chr(10)])

    def test_usage_errors_exit_two(self) -> None:
        usage = rules.USAGE + chr(10)
        for args in ([], ["--gse"], ["--gse", "fannie"], ["--gse", "ginnie", "-"], ["-", "-"], ["--bogus", "-"], [""],
                     ["--gse", "fannie", "--gse", "freddie", "-"], ["--delivery-date", "-"], ["--delivery-date", "2027-11-08"]):
            self.assertEqual(run(args, "<a/>"), [2, "", usage], args)

    def test_samples_outputs_and_exit_codes(self) -> None:
        for name, gse in (("clean_fannie.xml", "fannie"), ("clean_freddie.xml", "freddie")):
            code, out, err = run(["--gse", gse, sample(name)])
            self.assertEqual([code, err], [0, ""])
            self.assertEqual(out, chr(10).join(["gse: " + gse, "delivery-date: none", "findings: 0 errors, 0 warnings", rules.NOTE]) + chr(10))
        code, out, err = run(["--gse", "fannie", sample("bad_fannie.xml")])
        self.assertEqual(code, 1)
        self.assertIn("findings: 14 errors, 0 warnings" + chr(10), out)
        code, out, err = run([sample("phone_short.xml")])
        self.assertEqual(code, 0)
        self.assertIn("findings: 0 errors, 1 warnings" + chr(10), out)
        self.assertEqual(run(["--gse", "freddie", "--delivery-date", "2027-11-07", sample("cost_5.xml")])[0], 1)
        self.assertEqual(run(["--gse", "freddie", "--delivery-date", "2027-11-08", sample("cost_5.xml")])[0], 0)
        self.assertEqual(run(["--gse", "freddie", "--delivery-date", "2027-11-08", sample("cost_13.xml")])[0], 1)
        self.assertEqual(run(["--gse", "freddie", sample("cost_13.xml")])[0], 2)
        self.assertEqual(run([sample("not_well_formed.xml")])[0], 2)
        self.assertEqual(run([sample("with_doctype.xml")])[0], 2)


if __name__ == "__main__":
    unittest.main()
