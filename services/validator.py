import pandas as pd
import re


# ==========================================
# LOAD DATA
# ==========================================

def load_data(file_path):

    # Keep identity fields as strings, including leading zeroes. Limit work
    # before validation. Treat whitespace-only values as missing.
    df = pd.read_csv(file_path, dtype=str, nrows=10001, encoding="utf-8-sig")
    if len(df) > 10000 or len(df.columns) > 100 or not len(df):
        raise ValueError("CSV must contain 1–10000 rows and at most 100 columns")
    df.columns = df.columns.str.strip().str.lower().str.replace(r"\s+", "_", regex=True)
    if df.columns.duplicated().any():
        raise ValueError("Duplicate normalized column names")
    return df.replace(r"^\s*$", pd.NA, regex=True)


# ==========================================
# EMAIL VALIDATION
# ==========================================

def is_valid_email(email):

    if not email:
        return False

    email = str(email).strip()

    pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

    return bool(
        re.match(pattern, email)
    )


# ==========================================
# VALIDATE DATASET
# ==========================================

def is_valid_phone(value):
    """Validate Indian 10-digit phone format, allowing common separators."""
    if pd.isna(value):
        return False
    value = str(value).strip()
    if not re.fullmatch(r"\+?[0-9()\s-]+", value):
        return False
    digits = re.sub(r"\D", "", value)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    return len(digits) == 10


def validate_data(df):

    results = {

        "total_records": len(df),

        "missing_values": 0,

        "invalid_emails": 0,

        "invalid_phones": 0,

        "invalid_names": 0,

        "invalid_cities": 0
    }


    # ======================================
    # MISSING VALUES
    # ======================================

    results["missing_values"] = int(
        df.replace(r"^\s*$", pd.NA, regex=True).isnull().sum().sum()
    )


    # ======================================
    # EMAIL VALIDATION
    # ======================================

    if "email" in df.columns:

        emails = (
            df["email"]
            .fillna("")
            .astype(str)
            .str.strip()
        )

        invalid_emails = ~emails.apply(
            is_valid_email
        )

        # Do not count empty emails twice
        invalid_emails = (
            invalid_emails &
            emails.ne("")
        )

        results["invalid_emails"] = int(
            invalid_emails.sum()
        )


    # ======================================
    # PHONE VALIDATION
    # ======================================

    if "phone" in df.columns:

        phones = (
            df["phone"]
            .fillna("")
            .astype(str)
            .str.strip()
        )

        invalid_phones = (
            phones.ne("") &
            (~phones.apply(is_valid_phone))
        )

        results["invalid_phones"] = int(
            invalid_phones.sum()
        )


    # ======================================
    # NAME VALIDATION
    # ======================================

    if "name" in df.columns:

        names = (
            df["name"]
            .fillna("")
            .astype(str)
        )

        invalid_names = (
            names.str.strip() == ""
        )

        results["invalid_names"] = int(
            invalid_names.sum()
        )


    # ======================================
    # CITY VALIDATION
    # ======================================

    if "city" in df.columns:

        cities = (
            df["city"]
            .fillna("")
            .astype(str)
        )

        invalid_cities = (
            cities.str.strip() == ""
        )

        results["invalid_cities"] = int(
            invalid_cities.sum()
        )


    return results