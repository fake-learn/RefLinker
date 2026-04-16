"""Single-file CLI tool for adding bibliography links to numeric PDF citations."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import os
from pathlib import Path
import re
import tempfile

import fitz

# Match visible numeric citation groups such as [1], [1, 2], [1-5], or [1]-[5].
CITATION_PATTERN = re.compile(
    r"\[\s*\d+(?:\s*(?:,\s*|[-–]\s*)\d+)*\s*\](?:\s*[-–]\s*\[\s*\d+\s*\])?"
)
REFERENCE_HEADING_PATTERN = re.compile(r"(?im)^(references|bibliography)\s*$")
REFERENCE_ENTRY_PATTERN = re.compile(r"(?m)^\[(\d+)\]\s")
ASSIGNMENT_CONTEXT_PATTERN = re.compile(
    r"(?:\[[A-Za-z][^\]\n]{0,80}\]|\b[A-Za-z][A-Za-z0-9_]{0,40})\s*=\s*$"
)


@dataclass(frozen=True)
class BlockChar:
    """A character with optional geometry and line identity."""

    char: str
    bbox: fitz.Rect | None
    line_id: int | None


@dataclass(frozen=True)
class TextBlock:
    """Extracted text block with per-character geometry."""

    page_index: int
    order: int
    bbox: fitz.Rect
    text: str
    chars: tuple[BlockChar, ...]


@dataclass(frozen=True)
class ReferenceTarget:
    """A numbered bibliography entry target."""

    number: int
    page_index: int
    point: fitz.Point
    rect: fitz.Rect


@dataclass(frozen=True)
class ProcessingSummary:
    """Summary of PDF processing results."""

    input_path: Path
    output_path: Path
    references_found: int
    links_added: int
    appendix_links_added: int
    highlights_added: int


def iter_citation_matches(text: str):
    """Yield numeric citation expression matches from the provided text."""
    return CITATION_PATTERN.finditer(text)


def extract_visible_reference_numbers(citation_text: str) -> list[int]:
    """Return the visible reference numbers contained in one citation string."""
    return [int(number) for number in re.findall(r"\d+", citation_text)]


def should_link_citation_group(
    visible_numbers: list[int], reference_numbers: set[int]
) -> bool:
    """Return whether a matched citation group should be treated as references."""
    if not visible_numbers:
        return False
    if len(set(visible_numbers)) != len(visible_numbers):
        return False
    return all(number in reference_numbers for number in visible_numbers)


def should_link_citation_text(
    citation_text: str, prefix_text: str, reference_numbers: set[int]
) -> bool:
    """Return whether one citation occurrence should receive PDF links."""
    visible_numbers = extract_visible_reference_numbers(citation_text)
    if not should_link_citation_group(visible_numbers, reference_numbers):
        return False

    return ASSIGNMENT_CONTEXT_PATTERN.search(prefix_text[-120:].rstrip()) is None


def build_output_path(input_path: Path, output_path: Path | None = None) -> Path:
    """Return the destination path for a processed PDF."""
    if output_path is not None:
        return output_path

    candidate = input_path.with_name(f"{input_path.stem}.linked{input_path.suffix}")
    index = 1
    while candidate.exists():
        candidate = input_path.with_name(f"{input_path.stem}.linked-{index}{input_path.suffix}")
        index += 1
    return candidate


def discover_pdf_inputs(input_dir: Path) -> list[Path]:
    """Return all PDF files under one directory, recursively, in stable order."""
    input_dir = Path(input_dir)
    if not input_dir.exists():
        raise FileNotFoundError(f"Input directory not found: {input_dir}")
    if not input_dir.is_dir():
        raise NotADirectoryError(f"Input path is not a directory: {input_dir}")

    return sorted(
        (
            path
            for path in input_dir.rglob("*")
            if path.is_file() and path.suffix.lower() == ".pdf"
        ),
        key=lambda path: str(path.relative_to(input_dir)).lower(),
    )


def build_default_output_dir(input_dir: Path) -> Path:
    """Return the default output directory for one batch input directory."""
    input_dir = Path(input_dir)
    return input_dir.with_name(f"{input_dir.name}-linked")


def build_batch_output_path(input_path: Path, input_dir: Path, output_dir: Path) -> Path:
    """Return one batch output path while preserving relative directory structure."""
    input_path = Path(input_path)
    input_dir = Path(input_dir)
    output_dir = Path(output_dir)

    relative_path = input_path.relative_to(input_dir)
    return output_dir / relative_path.with_name(
        f"{relative_path.stem}.linked{relative_path.suffix}"
    )


def _normalize_path_for_comparison(path: Path) -> str:
    """Return a normalized absolute path string for equality checks."""
    return os.path.normcase(os.path.abspath(path))


def _validate_process_paths(input_path: Path, output_path: Path) -> None:
    """Validate input and output paths before touching the PDF."""
    if not input_path.exists():
        raise FileNotFoundError(f"Input PDF not found: {input_path}")
    if not input_path.is_file():
        raise IsADirectoryError(f"Input PDF path is not a file: {input_path}")
    if _normalize_path_for_comparison(input_path) == _normalize_path_for_comparison(output_path):
        raise ValueError("Output PDF path must be different from input PDF path.")


def process_pdf(
    input_path: Path, output_path: Path | None = None, highlight: bool = False
) -> ProcessingSummary:
    """Add bibliography links to one PDF and write a new file."""
    input_path = Path(input_path)
    destination = build_output_path(input_path, output_path=output_path)
    _validate_process_paths(input_path, destination)

    document = fitz.open(input_path)
    try:
        blocks = _extract_text_blocks(document)
        references = _find_reference_targets(blocks)
        if not references:
            raise ValueError("No numbered bibliography entries were detected.")

        exclusion_regions = _group_reference_rects_by_page(references)
        reference_numbers = set(references)
        last_reference_page = max(target.page_index for target in references.values())
        links_added = 0
        appendix_links_added = 0
        highlights_added = 0

        for block in blocks:
            page = document[block.page_index]
            for match in iter_citation_matches(block.text):
                prefix_text = block.text[max(0, match.start() - 120) : match.start()]
                if not should_link_citation_text(
                    match.group(0), prefix_text, reference_numbers
                ):
                    continue

                for number_match in re.finditer(r"\d+", match.group(0)):
                    number = int(number_match.group(0))
                    target = references[number]

                    block_start = match.start() + number_match.start()
                    block_end = match.start() + number_match.end()
                    rects = _rects_for_char_range(block, block_start, block_end)
                    rects = [
                        rect
                        for rect in rects
                        if not _rect_intersects_any(rect, exclusion_regions.get(block.page_index, ()))
                    ]
                    if not rects:
                        continue

                    if highlight:
                        highlight_annot = page.add_highlight_annot(
                            rects[0] if len(rects) == 1 else rects
                        )
                        highlight_annot.set_colors(stroke=(1.0, 1.0, 0.0))
                        highlight_annot.update()
                        highlights_added += 1
                    for rect in rects:
                        page.insert_link(
                            {
                                "kind": fitz.LINK_GOTO,
                                "page": target.page_index,
                                "from": rect,
                                "to": fitz.Point(target.point.x, target.point.y),
                                "zoom": 0.0,
                            }
                        )
                        links_added += 1
                        if block.page_index > last_reference_page:
                            appendix_links_added += 1

        _save_document_safely(document, destination)
    finally:
        document.close()

    return ProcessingSummary(
        input_path=input_path,
        output_path=destination,
        references_found=len(references),
        links_added=links_added,
        appendix_links_added=appendix_links_added,
        highlights_added=highlights_added,
    )


def _extract_text_blocks(document: fitz.Document) -> list[TextBlock]:
    """Extract all text blocks with per-character geometry."""
    blocks: list[TextBlock] = []
    order = 0
    for page_index, page in enumerate(document):
        raw = page.get_text("rawdict", sort=True)
        for block in raw.get("blocks", []):
            if block.get("type") != 0:
                continue

            chars: list[BlockChar] = []
            text_parts: list[str] = []
            line_id = 0
            for line in block.get("lines", []):
                line_chars: list[dict] = []
                for span in line.get("spans", []):
                    line_chars.extend(span.get("chars", []))

                if not line_chars:
                    continue

                if text_parts:
                    text_parts.append("\n")
                    chars.append(BlockChar(char="\n", bbox=None, line_id=None))

                for char in line_chars:
                    bbox = fitz.Rect(char["bbox"]) if char.get("bbox") else None
                    text_parts.append(char["c"])
                    chars.append(BlockChar(char=char["c"], bbox=bbox, line_id=line_id))

                line_id += 1

            text = "".join(text_parts)
            if not text.strip():
                continue

            blocks.append(
                TextBlock(
                    page_index=page_index,
                    order=order,
                    bbox=fitz.Rect(block["bbox"]),
                    text=text,
                    chars=tuple(chars),
                )
            )
            order += 1
    return blocks


def _find_reference_targets(blocks: list[TextBlock]) -> dict[int, ReferenceTarget]:
    """Locate bibliography entry targets in extracted text blocks."""
    heading_block, heading_offset = _find_reference_heading(blocks)
    if heading_block is None:
        heading_block, heading_offset = _fallback_reference_start(blocks)
        if heading_block is None:
            return {}

    targets: dict[int, ReferenceTarget] = {}
    for block in blocks:
        if block.order < heading_block.order:
            continue

        search_start = heading_offset if block.order == heading_block.order else 0
        matches = [
            match
            for match in REFERENCE_ENTRY_PATTERN.finditer(block.text, pos=search_start)
        ]
        for index, match in enumerate(matches):
            number = int(match.group(1))
            entry_end = matches[index + 1].start() if index + 1 < len(matches) else len(block.text)
            rect = _rect_for_char_range(block, match.start(), entry_end)
            if rect is None:
                continue
            point = fitz.Point(rect.x0, rect.y0)
            targets.setdefault(
                number,
                ReferenceTarget(
                    number=number,
                    page_index=block.page_index,
                    point=point,
                    rect=rect,
                ),
            )
    return targets


def _find_reference_heading(blocks: list[TextBlock]) -> tuple[TextBlock | None, int]:
    """Return the bibliography heading block and the offset after the heading."""
    for block in blocks:
        match = REFERENCE_HEADING_PATTERN.search(block.text)
        if match:
            return block, match.end()
    return None, 0


def _fallback_reference_start(blocks: list[TextBlock]) -> tuple[TextBlock | None, int]:
    """Try to find a plausible numbered reference block when no heading exists."""
    midpoint = len(blocks) // 2
    for block_index, block in enumerate(blocks[midpoint:], start=midpoint):
        match = REFERENCE_ENTRY_PATTERN.search(block.text)
        if (
            match
            and match.group(1) == "1"
            and _has_plausible_reference_run(blocks, block_index, match.start())
        ):
            return block, match.start()
    return None, 0


def _has_plausible_reference_run(
    blocks: list[TextBlock],
    start_index: int,
    start_offset: int,
    minimum_run: int = 3,
    maximum_matches: int = 12,
) -> bool:
    """Return whether the candidate start yields a short ascending reference sequence."""
    expected_number = 1
    matches_seen = 0
    for block_number, block in enumerate(blocks[start_index:], start=start_index):
        search_start = start_offset if block_number == start_index else 0
        for match in REFERENCE_ENTRY_PATTERN.finditer(block.text, pos=search_start):
            matches_seen += 1
            if int(match.group(1)) == expected_number:
                expected_number += 1
                if expected_number > minimum_run:
                    return True
            if matches_seen >= maximum_matches:
                return False
    return False


def _group_reference_rects_by_page(
    references: dict[int, ReferenceTarget]
) -> dict[int, tuple[fitz.Rect, ...]]:
    grouped: dict[int, list[fitz.Rect]] = {}
    for target in references.values():
        grouped.setdefault(target.page_index, []).append(target.rect)
    return {page_index: tuple(rects) for page_index, rects in grouped.items()}


def _rects_for_char_range(block: TextBlock, start: int, end: int) -> list[fitz.Rect]:
    """Return one rectangle per line for the given character range."""
    grouped: dict[int, fitz.Rect] = {}
    for char in block.chars[start:end]:
        if char.bbox is None or char.line_id is None:
            continue
        line_rect = grouped.get(char.line_id)
        grouped[char.line_id] = fitz.Rect(char.bbox) if line_rect is None else line_rect | char.bbox
    return [grouped[line_id] for line_id in sorted(grouped)]


def _rect_for_char_range(block: TextBlock, start: int, end: int) -> fitz.Rect | None:
    """Return the union rectangle for the given character range."""
    rects = _rects_for_char_range(block, start, end)
    if not rects:
        return None

    rect = rects[0]
    for other in rects[1:]:
        rect |= other
    return rect


def _rect_intersects_any(rect: fitz.Rect, rects: tuple[fitz.Rect, ...]) -> bool:
    """Return whether the rectangle overlaps any exclusion region."""
    return any(rect.intersects(other) for other in rects)


def _save_document_safely(document: fitz.Document, destination: Path) -> None:
    """Write the output PDF via a temporary file so failed saves do not delete older output."""
    file_descriptor, temp_name = tempfile.mkstemp(
        prefix=f".{destination.stem}.",
        suffix=destination.suffix,
        dir=destination.parent,
    )
    os.close(file_descriptor)
    temp_path = Path(temp_name)
    try:
        document.save(temp_path)
        os.replace(temp_path, destination)
    finally:
        if temp_path.exists():
            temp_path.unlink()


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI parser."""
    parser = argparse.ArgumentParser(
        prog="RefLinker",
        description="RefLinker adds internal bibliography links to numeric PDF citations.",
    )
    parser.add_argument("inputs", nargs="*", help="One or more input PDF files.")
    parser.add_argument(
        "-o",
        "--output",
        help="Output PDF path. Only valid when processing exactly one input file.",
    )
    parser.add_argument(
        "--input-dir",
        help="Recursively process all PDF files under one input directory.",
    )
    parser.add_argument(
        "--output-dir",
        help="Destination directory for batch mode. Only valid with --input-dir.",
    )
    parser.add_argument(
        "--highlight",
        action="store_true",
        help="Highlight linked citation numbers with default yellow annotations.",
    )
    return parser


def _validate_cli_args(
    parser: argparse.ArgumentParser, args: argparse.Namespace
) -> tuple[str, Path | None]:
    """Validate CLI combinations and return the selected processing mode."""
    has_inputs = bool(args.inputs)
    has_input_dir = bool(args.input_dir)

    if has_inputs and has_input_dir:
        parser.error("positional inputs and --input-dir cannot be used together.")
    if not has_inputs and not has_input_dir:
        parser.error("provide input PDF files or use --input-dir.")
    if args.output_dir and not has_input_dir:
        parser.error("--output-dir can only be used with --input-dir.")
    if args.output and has_input_dir:
        parser.error("--output cannot be used with --input-dir.")
    if args.output and len(args.inputs) != 1:
        parser.error("--output can only be used with a single input PDF.")

    if has_input_dir:
        input_dir = Path(args.input_dir)
        if not input_dir.exists():
            parser.error(f"input directory not found: {input_dir}")
        if not input_dir.is_dir():
            parser.error(f"input path is not a directory: {input_dir}")
        return "batch", input_dir

    return "files", None


def main(argv: list[str] | None = None) -> int:
    """Run the CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)
    mode, input_dir = _validate_cli_args(parser, args)

    exit_code = 0
    if mode == "batch":
        assert input_dir is not None
        output_dir = Path(args.output_dir) if args.output_dir else build_default_output_dir(input_dir)
        input_paths = discover_pdf_inputs(input_dir)
        if not input_paths:
            print(f"{input_dir}: error: no PDF files were found.")
            return 1
    else:
        output_dir = None
        input_paths = [Path(input_name) for input_name in args.inputs]

    for input_path in input_paths:
        if mode == "batch":
            assert input_dir is not None
            assert output_dir is not None
            output_path = build_batch_output_path(input_path, input_dir, output_dir)
            output_path.parent.mkdir(parents=True, exist_ok=True)
        else:
            output_path = Path(args.output) if args.output else None
        try:
            summary = process_pdf(
                input_path, output_path=output_path, highlight=args.highlight
            )
        except Exception as exc:  # pragma: no cover - exercised via manual use
            print(f"{input_path}: error: {exc}")
            exit_code = 1
            continue

        parts = [
            f"{input_path} -> {summary.output_path} | "
            f"references={summary.references_found} "
            f"links={summary.links_added} "
            f"appendix_links={summary.appendix_links_added}"
        ]
        if args.highlight:
            parts.append(f"highlights={summary.highlights_added}")
        print(" ".join(parts))

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
