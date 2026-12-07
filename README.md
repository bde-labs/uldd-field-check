# uldd-field-check

Find ULDD field format errors (identifiers, contact points, project codes) before a loan delivery file bounces.

[![Checks](https://github.com/bde-labs/uldd-field-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/uldd-field-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen) ![MIT License](https://img.shields.io/badge/license-MIT-green)

## Quickstart

Run directly with `uvx` or install with `pipx` (Python 3.9+, zero dependencies):

```sh
# Run without installing
uvx --from git+https://github.com/bde-labs/uldd-field-check uldd-field-check --gse fannie FILE

# Or install as a CLI command
pipx install git+https://github.com/bde-labs/uldd-field-check
uldd-field-check --gse fannie FILE

# Or clone the repository and run the module on the bundled synthetic samples
git clone https://github.com/bde-labs/uldd-field-check.git && cd uldd-field-check
python3 -B -m uldd_field_check --gse fannie samples/clean_fannie.xml
bash check
```

Output of `python3 -B -m uldd_field_check --gse fannie samples/bad_fannie.xml` (exit code 1):

```text
gse: fannie
delivery-date: none
finding: error identifier-format FNMCondominiumProjectManagerProjectIdentifier[1]: value "0123" starts with 0 (Fannie Mae Appendix D v5.3.0, Sort IDs 39, 49.1, 49.2)
finding: error identifier-format FNMCondominiumProjectManagerCertificationIdentifier[1]: value "12345678901" is not 1 to 10 digits (Fannie Mae Appendix D v5.3.0, Sort IDs 39, 49.1, 49.2)
finding: error identifier-format FNMCondominiumProjectManagerPhaseIdentifier[1]: value "4a" is not 1 to 10 digits (Fannie Mae Appendix D v5.3.0, Sort IDs 39, 49.1, 49.2)
finding: error identifier-format MICertificateIdentifier[1]: value "01234" starts with 0 (Fannie Mae Appendix D v5.3.0, Sort ID 412)
finding: error identifier-format MICertificateIdentifier[2]: value "ABCDEFGHIJK" is longer than 10 characters (Fannie Mae Appendix D v5.3.0, Sort ID 412)
finding: error email-format ContactPointEmailValue[1]: value "no-at-sign.example.test" does not contain exactly one @ (Fannie Mae Appendix D v5.3.0, Sort IDs 538.5 to 539.7; Freddie Mac Appendix D V.6.3.0, Sort IDs 538.5 to 543.7)
finding: error email-format ContactPointEmailValue[2]: value "a@b@example" does not contain exactly one @ (Fannie Mae Appendix D v5.3.0, Sort IDs 538.5 to 539.7; Freddie Mac Appendix D V.6.3.0, Sort IDs 538.5 to 543.7)
finding: error telephone-format ContactPointTelephoneValue[1]: value "555-0100" has a character that is not a digit (Fannie Mae Appendix D v5.3.0, Sort IDs 538.5 to 539.7; Freddie Mac Appendix D V.6.3.0, Sort IDs 538.5 to 543.7)
...
note: this checks only the listed format rules, not whether a loan is eligible, deliverable or accepted; a clean result is not an acceptance by Loan Delivery or Loan Selling Advisor
```

This reads one made-up loan-delivery XML file in the Fannie Mae / Freddie Mac "ULDD" shape and checks a short fixed list of format rules that both lenders' own documents state clearly. It prints each problem with the element name and a plain reason. It checks only the listed format rules, not whether a loan is eligible, deliverable or accepted. Fannie Mae and Freddie Mac rules can differ from each other and from their own release notes. A clean result is not an acceptance by Loan Delivery or Loan Selling Advisor. The UMDP disclaimer and limitation on liability on both lenders' ULDD pages apply to the specifications. It never connects to any service, never reads a real loan file and never executes input. All names and values in `samples/` are invented.

The rules are written in our own words from Fannie Mae ULDD Phase 5 version 5.3.0 (Appendix D and the Nov 10, 2026 release notes), the Fannie Mae May 26, 2026 release notes, and Freddie Mac Appendix D V.6.3.0 with its Nov 10, 2026 announcement. Each finding names the document and Sort ID it comes from. No spreadsheet or sample text is copied.

## Use

    python3 -B -m uldd_field_check.cli [--gse fannie|freddie] [--delivery-date YYYY-MM-DD] XML_FILE|-
    bash check

`--gse` defaults to `fannie`. `--delivery-date` is a real calendar date and selects the date-dependent Freddie Mac rule. `-` reads standard input. Exit codes: 1 if any finding is an error, 0 if there are none or only warnings, 2 for bad usage or unusable input.

## Input

One XML file of at most 1,000,000 bytes. Elements are matched by local name only: namespaces and parent paths are ignored. A DOCTYPE is refused (`dtd-not-allowed`) so no entity can expand, and text that is not well formed is `not-well-formed`. Values are compared exactly as written, with no trimming.

## Rules

- `identifier-format`: `FNMCondominiumProjectManagerProjectIdentifier`, `FNMCondominiumProjectManagerCertificationIdentifier` and `FNMCondominiumProjectManagerPhaseIdentifier` must be 1 to 10 ASCII digits with no leading 0 (Fannie Mae Sort IDs 39, 49.1, 49.2). `MICertificateIdentifier` must be at most 10 characters with no leading 0 (Sort ID 412); an empty value is not reported.
- Contact rules apply only to elements inside an `INDIVIDUAL` element (the nearest one is the borrower): `email-format` (at most 100 characters and exactly one `@`), `telephone-format` (digits only, at most 10), `telephone-short` (a warning when there are fewer than 10 digits, because the documents do not say whether "Numeric 10" means exactly 10), `contact-role` (Home, Mobile or Work) and `contact-preference` (true or false). With `--gse fannie`, more than 3 email values or more than 3 telephone values in one `INDIVIDUAL` is `too-many-email` or `too-many-telephone`. Freddie Mac's limits were not found, so none are applied with `--gse freddie`.
- `project-classification`: `ProjectClassificationIdentifier` must be one of E, F, G, R, S, T, U, V, 1, 2. The value `Q` is `retired-or-date-limited`: the May 26, 2026 notes allow Q only for application dates before Aug 3, 2026 and Appendix D 5.3.0 no longer lists it.
- `cost-line-cardinality` (only with `--gse freddie`): the closing-cost group count is the largest of the numbers of `ClosingCostFundsType`, `ClosingCostSourceType` and `ClosingCostContributionAmount` elements; the down-payment group count is the number of `DOWN_PAYMENT` elements. More than 4 is an error for a delivery date before 2027-11-08 and more than 12 on or after it. If more than 4 are found and no `--delivery-date` is given, the tool exits 2.

## Not checked

Eligibility, pricing or LTV math; MISMO schema validation; the application dataset; credit scores; whether Freddie Mac limits email or phone counts; how Fannie Mae enforces the Note Date and current date rules (Sort IDs 225 and 686.2). Local names the rules do not list are ignored.

## Contributing

Bug reports, new rule ideas and pull requests are welcome. Open an issue at https://github.com/bde-labs/uldd-field-check/issues or start a conversation at https://github.com/bde-labs/uldd-field-check/discussions. Please use invented data only in issues, samples and tests. Run `bash check` before you open a pull request.
