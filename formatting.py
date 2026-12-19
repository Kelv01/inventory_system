from __future__ import annotations

from decimal import Decimal, InvalidOperation

from inventory_management.models import ValidationError

CURRENCY_PREFIX = "$"
MINOR_UNITS_FACTOR = 100


def require_non_empty_text(value: str | None, field_label: str, field_key: str | None = None) -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        raise ValidationError(f"{field_label} is required and cannot be empty.", field=field_key)
    return cleaned


def parse_price_to_minor(raw_value: str | int | Decimal, field_label: str = "Price") -> int:
    if isinstance(raw_value, bool):
        raise ValidationError(f"{field_label} must be a valid non-negative number.", field="price")

    if isinstance(raw_value, int):
        if raw_value < 0:
            raise ValidationError(f"{field_label} cannot be negative.", field="price")
        return raw_value * MINOR_UNITS_FACTOR

    if isinstance(raw_value, Decimal):
        dec = raw_value
    else:
        cleaned = str(raw_value).strip().replace(",", "")
        if cleaned.startswith("$"):
            cleaned = cleaned[1:].strip()
        elif cleaned.lower().startswith("usd"):
            cleaned = cleaned[3:].strip()
        if not cleaned:
            raise ValidationError(f"{field_label} is required and cannot be empty.", field="price")
        try:
            dec = Decimal(cleaned)
        except InvalidOperation as exc:
            raise ValidationError(
                f"{field_label} must be a valid number (for example, 1500 or 250.50).",
                field="price",
            ) from exc

    if not dec.is_finite():
        raise ValidationError(f"{field_label} must be a finite number.", field="price")

    if dec < 0:
        raise ValidationError(f"{field_label} cannot be negative.", field="price")

    scaled = dec * MINOR_UNITS_FACTOR
    if scaled != scaled.to_integral_value():
        raise ValidationError(
            f"{field_label} can have at most two decimal places (for example, 250.50).",
            field="price",
        )

    return int(scaled)


def parse_whole_number(
    raw_value: str | int,
    field_label: str,
    *,
    allow_zero: bool = True,
    field_key: str | None = None,
) -> int:
    if isinstance(raw_value, bool):
        raise ValidationError(f"{field_label} must be a whole number.", field=field_key)

    if isinstance(raw_value, int):
        value = raw_value
    else:
        cleaned = str(raw_value).strip()
        if not cleaned:
            raise ValidationError(f"{field_label} is required and cannot be empty.", field=field_key)
        if "." in cleaned or "," in cleaned:
            raise ValidationError(f"{field_label} must be a whole number.", field=field_key)
        try:
            value = int(cleaned)
        except ValueError as exc:
            raise ValidationError(f"{field_label} must be a whole number.", field=field_key) from exc

    if allow_zero:
        if value < 0:
            raise ValidationError(f"{field_label} cannot be negative.", field=field_key)
    else:
        if value <= 0:
            raise ValidationError(f"{field_label} must be a whole number greater than zero.", field=field_key)

    return value


def format_currency(amount_minor: int, include_prefix: bool = True) -> str:
    sign = "-" if amount_minor < 0 else ""
    abs_minor = abs(int(amount_minor))
    whole, cents = divmod(abs_minor, MINOR_UNITS_FACTOR)
    if cents == 0:
        number = f"{whole:,}"
    else:
        number = f"{whole:,}.{cents:02d}"
    prefix = CURRENCY_PREFIX if include_prefix else ""
    return f"{sign}{prefix}{number}"


def format_price_for_input(amount_minor: int) -> str:
    whole, cents = divmod(int(amount_minor), MINOR_UNITS_FACTOR)
    if cents == 0:
        return str(whole)
    return f"{whole}.{cents:02d}"


def format_sale_code(sale_id: int) -> str:
    return f"SLS-{int(sale_id):03d}"
