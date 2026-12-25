"""Show how the pipeline fails loudly when the source changes its columns."""
import tempfile
from pathlib import Path

from extract.contracts import SchemaDriftError, check_ieso_demand
from tests.make_fixtures import make_ieso

with tempfile.TemporaryDirectory() as folder:
    text = (make_ieso(Path(folder)) / "PUB_Demand.csv").read_text(encoding="utf-8")

print("Good file: ", end="")
check_ieso_demand(text)
print("passed")

print("Column renamed by the source: ", end="")
try:
    check_ieso_demand(text.replace("Ontario Demand", "Ontario Load"))
except SchemaDriftError as error:
    print(f"REJECTED -> {error}")