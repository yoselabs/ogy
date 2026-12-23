"""One member of a `put` batch, as the check rules and the writers read it."""

from __future__ import annotations

from dataclasses import dataclass

lazy from ogy.entries.field_fills import FieldFill
lazy from ogy.entries.values import Value


@dataclass(frozen=True)
class BatchMember:
    address: str
    operation: str
    patch: dict[str, Value]
    supplied: tuple[FieldFill, ...] = ()
    reason: str = ""

    def data(self) -> Value:
        fields: Value = {"reason": self.reason} if self.operation == "withdraw" else self.patch
        result: dict[str, Value] = {"address": self.address, self.operation: fields}
        if self.reason and self.operation != "withdraw":
            result["reason"] = self.reason
        return result
