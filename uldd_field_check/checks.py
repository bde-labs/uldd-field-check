from typing import Dict, List, NamedTuple, Optional, Tuple

from . import rules
from .model import Node


class Finding(NamedTuple):
    severity: str
    code: str
    label: str
    reason: str
    source: str


def show(text: str) -> str:
    out = "".join(c if " " <= c <= "~" else "?" for c in text)
    return out if len(out) <= 40 else out[:40] + "..."


def label(node: Node) -> str:
    return "%s[%d]" % (node.name, node.nth)


def all_digits(text: str) -> bool:
    return all(c in rules.DIGITS for c in text)


def check_identifiers(nodes: List[Node]) -> List[Finding]:
    found: List[Finding] = []
    for node in nodes:
        value = node.text
        if node.name in rules.DIGIT_IDS:
            if not (1 <= len(value) <= rules.MAX_ID_DIGITS and all_digits(value)):
                reason = 'value "%s" is not 1 to 10 digits' % show(value)
            elif value.startswith("0"):
                reason = 'value "%s" starts with 0' % show(value)
            else:
                continue
            found.append(Finding("error", "identifier-format", label(node), reason, rules.SRC_IDS))
        elif node.name == rules.MI_ID:
            if len(value) > rules.MAX_ID_DIGITS:
                reason = 'value "%s" is longer than 10 characters' % show(value)
            elif value.startswith("0"):
                reason = 'value "%s" starts with 0' % show(value)
            else:
                continue
            found.append(Finding("error", "identifier-format", label(node), reason, rules.SRC_MI))
    return found


def nearest_individual(nodes: List[Node], index: int) -> Optional[int]:
    at = nodes[index].parent
    while at >= 0:
        if nodes[at].name == rules.INDIVIDUAL:
            return at
        at = nodes[at].parent
    return None


def check_contacts(nodes: List[Node], gse: str) -> List[Finding]:
    found: List[Finding] = []
    emails: Dict[int, int] = {}
    phones: Dict[int, int] = {}
    for i, node in enumerate(nodes):
        if node.name not in (rules.EMAIL, rules.PHONE, rules.ROLE, rules.PREFERENCE):
            continue
        person = nearest_individual(nodes, i)
        if person is None:
            continue
        value = node.text
        src = rules.SRC_CONTACT
        if node.name == rules.EMAIL:
            emails[person] = emails.get(person, 0) + 1
            if len(value) > rules.MAX_EMAIL:
                found.append(Finding("error", "email-format", label(node), "value is longer than 100 characters (%d)" % len(value), src))
            elif value.count("@") != 1:
                found.append(Finding("error", "email-format", label(node), 'value "%s" does not contain exactly one @' % show(value), src))
        elif node.name == rules.PHONE:
            phones[person] = phones.get(person, 0) + 1
            if not all_digits(value):
                found.append(Finding("error", "telephone-format", label(node), 'value "%s" has a character that is not a digit' % show(value), src))
            elif len(value) > rules.PHONE_DIGITS:
                found.append(Finding("error", "telephone-format", label(node), "value has more than 10 digits (%d)" % len(value), src))
            elif len(value) < rules.PHONE_DIGITS:
                found.append(Finding("warning", "telephone-short", label(node), "value has %d digits; the documents do not say whether Numeric 10 means exactly 10" % len(value), src))
        elif node.name == rules.ROLE:
            if value not in rules.ROLES:
                found.append(Finding("error", "contact-role", label(node), 'value "%s" is not Home, Mobile or Work' % show(value), src))
        elif value not in rules.PREFERENCES:
            found.append(Finding("error", "contact-preference", label(node), 'value "%s" is not true or false' % show(value), src))
    if gse == "fannie":
        for person in sorted(set(emails) | set(phones)):
            for what, counts in (("email", emails), ("telephone", phones)):
                if counts.get(person, 0) > rules.FANNIE_MAX_CONTACTS:
                    found.append(Finding("error", "too-many-" + what, label(nodes[person]), "%d %s values; Fannie Mae allows up to 3" % (counts[person], what), rules.SRC_COUNT))
    return found


def check_classification(nodes: List[Node]) -> List[Finding]:
    found: List[Finding] = []
    for node in nodes:
        if node.name != rules.CLASSIFICATION or node.text in rules.CLASSES:
            continue
        if node.text == "Q":
            found.append(Finding("error", "retired-or-date-limited", label(node), 'value "Q": ' + rules.Q_TEXT, rules.SRC_Q))
        else:
            found.append(Finding("error", "project-classification", label(node), 'value "%s" is not one of E, F, G, R, S, T, U, V, 1, 2' % show(node.text), rules.SRC_CLASS))
    return found


def cost_counts(nodes: List[Node]) -> Tuple[int, int]:
    closing = max(sum(1 for n in nodes if n.name == name) for name in rules.CLOSING_COST_NAMES)
    down = sum(1 for n in nodes if n.name == rules.DOWN_PAYMENT)
    return closing, down


def check_cardinality(nodes: List[Node], date: Optional[Tuple[int, int, int]]) -> List[Finding]:
    closing, down = cost_counts(nodes)
    limit = rules.NEW_LIMIT if date is not None and date >= rules.CUTOVER else rules.OLD_LIMIT
    found: List[Finding] = []
    for what, count in (("closing-cost", closing), ("down-payment", down)):
        if count > limit:
            found.append(Finding("error", "cost-line-cardinality", what, "%d groups; the limit is %d for this delivery date" % (count, limit), rules.SRC_CARD))
    return found


def needs_date(nodes: List[Node]) -> bool:
    return max(cost_counts(nodes)) > rules.OLD_LIMIT


def run_checks(nodes: List[Node], gse: str, date: Optional[Tuple[int, int, int]]) -> List[Finding]:
    found = check_identifiers(nodes) + check_contacts(nodes, gse) + check_classification(nodes)
    if gse == "freddie":
        found += check_cardinality(nodes, date)
    return found


def has_errors(found: List[Finding]) -> bool:
    return any(f.severity == "error" for f in found)


def render(gse: str, date_text: str, found: List[Finding]) -> str:
    lines = ["gse: " + gse, "delivery-date: " + date_text]
    for f in found:
        lines.append("finding: %s %s %s: %s (%s)" % (f.severity, f.code, f.label, f.reason, f.source))
    errors = sum(1 for f in found if f.severity == "error")
    lines.append("findings: %d errors, %d warnings" % (errors, len(found) - errors))
    lines.append(rules.NOTE)
    return "".join(x + chr(10) for x in lines)
