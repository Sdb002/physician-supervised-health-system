"""Phone numbers as sign-in names.

Many patients have a mobile number and no email address. A Bangladeshi
mobile number is written many ways (01712-345678, +880 1712 345678,
8801712345678); every one of them is kept as +8801712345678, so a patient
signs in with the number however they type it. A number from another
country has to be written with its country code (+44 7911 123456).
"""

import re

# 01 then the operator digit (3-9) then eight more: the 11-digit national form
_BD_MOBILE = re.compile(r"^(?:\+?880|0)?(1[3-9]\d{8})$")
_INTERNATIONAL = re.compile(r"^\+[1-9]\d{7,14}$")
_SEPARATORS = re.compile(r"[\s\-().]")


def normalize_phone(text: str) -> str | None:
    """The number in its one stored form, or None when it is not a phone
    number this app can use."""
    number = _SEPARATORS.sub("", text.strip())
    bangladeshi = _BD_MOBILE.match(number)
    if bangladeshi:
        return "+880" + bangladeshi.group(1)
    if _INTERNATIONAL.match(number):
        return number
    return None


def looks_like_email(text: str) -> bool:
    return "@" in text
