"""Shared adapter for verbs declaring RECORDS_ANSWERS; no speaker policy lives here."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.speaker import CHOICES, FLAG, hint, resolve

if TYPE_CHECKING:
    import argparse


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(FLAG, choices=CHOICES, help="explicit answer speaker; omission records the agent")


def prepare(args: argparse.Namespace) -> str:
    message = hint(args.by)
    args.by = resolve(args.by)
    return message
