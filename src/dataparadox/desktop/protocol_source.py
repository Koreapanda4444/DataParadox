from pydantic import Field
from dataparadox.contracts import Contract
from dataparadox.data import ParseOptions


class SourceReference(Contract):
    source_path: str
    input_fingerprint: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    parse_options: ParseOptions = Field(default_factory=ParseOptions)
