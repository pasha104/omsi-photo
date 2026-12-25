"""Read-only parser for OMSI HOF files.

HOF variants differ. This module keeps every parsed section and uses cautious
heuristics for a first overview; it never writes back to the source file.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re


@dataclass
class HofDocument:
    path: str
    encoding: str
    sections: dict[str, list[list[str]]] = field(default_factory=dict)
    name: str = ""
    routes: list[str] = field(default_factory=list)
    terminuses: list[str] = field(default_factory=list)
    stops: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _decode(data: bytes) -> tuple[str, str]:
    for encoding in ("utf-8-sig", "cp1251", "cp1252", "latin-1"):
        try:
            return data.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace"), "utf-8-replacement"


def _unique_append(target: list[str], value: str) -> None:
    value = value.strip()
    if value and value not in target:
        target.append(value)


def parse_hof(path: str | Path) -> HofDocument:
    source = Path(path)
    text, encoding = _decode(source.read_bytes())
    document = HofDocument(path=str(source), encoding=encoding)

    current_section: str | None = None
    current_block: list[str] = []

    def save_block() -> None:
        if current_section is not None:
            document.sections.setdefault(current_section, []).append(current_block.copy())

    for line_number, raw_line in enumerate(text.splitlines(), 1):
        line = raw_line.strip().lstrip("\ufeff")
        if not line or line.startswith(("#", ";", "//")):
            continue
        match = re.fullmatch(r"\[([^\]]+)\]", line)
        if match:
            save_block()
            current_section = match.group(1).strip().casefold()
            current_block = []
        elif current_section is not None:
            current_block.append(line)
        else:
            document.warnings.append(
                f"Строка {line_number}: текст вне секции HOF"
            )
    save_block()

    name_blocks = document.sections.get("name", [])
    if name_blocks and name_blocks[0]:
        document.name = name_blocks[0][0]

    # Route-related section names found in common HOF variants.
    for section in ("servicetrip", "infosystem_trip", "trip", "route"):
        for block in document.sections.get(section, []):
            if block:
                _unique_append(document.routes, block[0])

    for block in document.sections.get("addterminus", []):
        if block:
            _unique_append(document.terminuses, block[0])

    # The standard bus-stop list may contain numeric IDs and display names.
    for block in document.sections.get("infosystem_busstop_list", []):
        for value in block:
            if not re.fullmatch(r"[-+]?\d+(?:[.,]\d+)?", value.strip()):
                _unique_append(document.stops, value)

    if not document.stops:
        for section in ("busstop", "busstops", "stoplist", "stop"):
            for block in document.sections.get(section, []):
                for value in block:
                    if not re.fullmatch(r"\d+", value.strip()):
                        _unique_append(document.stops, value)

    if not document.name:
        document.warnings.append("Секция [name] не найдена.")
    if not document.routes:
        document.warnings.append(
            "Маршруты не распознаны автоматически; проверьте список секций."
        )
    if not document.stops:
        document.warnings.append(
            "Остановки не распознаны автоматически; формат этого HOF может отличаться."
        )
    return document
