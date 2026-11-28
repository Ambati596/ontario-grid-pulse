"""Expected shape of each source file. Change these only when a source contract changes."""

IESO_DEMAND_HEADER_LINES = 3
IESO_DEMAND_COLUMNS = ["Date", "Hour", "Market Demand", "Ontario Demand"]


class SchemaDriftError(Exception):
    """Raised when a downloaded file does not match its source contract."""


def check_ieso_demand(text):
    """Validate the raw CSV text of the IESO demand file."""
    lines = text.splitlines()
    header_index = IESO_DEMAND_HEADER_LINES
    if len(lines) < header_index + 2:
        raise SchemaDriftError(f"IESO demand file is too short: {len(lines)} lines")

    found = [name.strip() for name in lines[header_index].split(",")]
    if found != IESO_DEMAND_COLUMNS:
        raise SchemaDriftError(
            f"IESO demand header changed. Expected {IESO_DEMAND_COLUMNS} "
            f"on line {header_index + 1}, found {found}"
        )

    first_row = lines[header_index + 1].split(",")
    if len(first_row) != len(IESO_DEMAND_COLUMNS):
        raise SchemaDriftError(
            f"First data row has {len(first_row)} fields, expected {len(IESO_DEMAND_COLUMNS)}"
        )