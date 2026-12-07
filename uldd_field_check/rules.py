from typing import Tuple

GSES = ("fannie", "freddie")
MAX_BYTES = 1000000
USAGE = "error: expected [--gse fannie|freddie] [--delivery-date YYYY-MM-DD] XML_FILE|-"
DIGITS = "0123456789"

SRC_IDS = "Fannie Mae Appendix D v5.3.0, Sort IDs 39, 49.1, 49.2"
SRC_MI = "Fannie Mae Appendix D v5.3.0, Sort ID 412"
SRC_CONTACT = "Fannie Mae Appendix D v5.3.0, Sort IDs 538.5 to 539.7; Freddie Mac Appendix D V.6.3.0, Sort IDs 538.5 to 543.7"
SRC_COUNT = "Fannie Mae ULDD Phase 5 (5.3.0) release notes, Nov 10, 2026"
SRC_CLASS = "Fannie Mae Appendix D v5.3.0, Sort ID 42"
SRC_Q = "Fannie Mae Phase 5 (5.2.0) release notes, May 26, 2026; Appendix D v5.3.0, Sort ID 42"
SRC_CARD = "Freddie Mac Appendix D V.6.3.0 Revision Log, Sort IDs 151 to 155 and 172 to 176"

DIGIT_IDS = (
    "FNMCondominiumProjectManagerProjectIdentifier",
    "FNMCondominiumProjectManagerCertificationIdentifier",
    "FNMCondominiumProjectManagerPhaseIdentifier",
)
MI_ID = "MICertificateIdentifier"
EMAIL = "ContactPointEmailValue"
PHONE = "ContactPointTelephoneValue"
ROLE = "ContactPointRoleType"
PREFERENCE = "ContactPointPreferenceIndicator"
INDIVIDUAL = "INDIVIDUAL"
CLASSIFICATION = "ProjectClassificationIdentifier"
CLOSING_COST_NAMES = ("ClosingCostFundsType", "ClosingCostSourceType", "ClosingCostContributionAmount")
DOWN_PAYMENT = "DOWN_PAYMENT"

ROLES = ("Home", "Mobile", "Work")
PREFERENCES = ("true", "false")
CLASSES = ("E", "F", "G", "R", "S", "T", "U", "V", "1", "2")
MAX_EMAIL = 100
PHONE_DIGITS = 10
MAX_ID_DIGITS = 10
FANNIE_MAX_CONTACTS = 3
OLD_LIMIT = 4
NEW_LIMIT = 12
CUTOVER: Tuple[int, int, int] = (2027, 11, 8)

Q_TEXT = "May 26, 2026 notes allow Q only for application dates before Aug 3, 2026; Appendix D 5.3.0 no longer lists it"
NOTE = "note: this checks only the listed format rules, not whether a loan is eligible, deliverable or accepted; a clean result is not an acceptance by Loan Delivery or Loan Selling Advisor"
