"""Field types shared by request models."""

from typing import Annotated

from pydantic import StringConstraints

# Taxpayer identification number (ТТД): 11 digits, or 14 for a taxpayer registered by branch
# (PosAPI 3.0.1 user manual, "11 эсвэл 14 оронтой бүхэл тоо"). Structure only; whether eBarimt
# knows the TIN is the server's call. For request fields: responses keep a plain ``str``.
Tin = Annotated[str, StringConstraints(pattern=r"^(\d{11}|\d{14})$")]
