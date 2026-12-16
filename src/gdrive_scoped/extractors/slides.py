"""PPTX extraction that keeps slide and speaker-note boundaries."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from io import BytesIO

from pptx import Presentation
from pptx.shapes.autoshape import Shape
from pptx.shapes.base import BaseShape
from pptx.shapes.graphfrm import GraphicFrame
from pptx.shapes.group import GroupShape

from gdrive_scoped.extractors.models import ExtractedDocument, TextBlock


def extract_presentation(content: bytes) -> ExtractedDocument:
    presentation = Presentation(BytesIO(content))
    blocks: list[TextBlock] = []
    for slide_number, slide in enumerate(presentation.slides, start=1):
        lines = list(_shape_texts(slide.shapes))

        notes_frame = slide.notes_slide.notes_text_frame if slide.has_notes_slide else None
        notes = notes_frame.text.strip() if notes_frame is not None else ""
        if notes:
            lines.extend(("Speaker notes:", notes))

        blocks.append(TextBlock(location=f"slide {slide_number}", text="\n".join(lines)))
    return ExtractedDocument(tuple(blocks))


def _shape_texts(shapes: Iterable[BaseShape]) -> Iterator[str]:
    """The text of each shape that has any, in slide order.

    Only a plain shape has a text frame. A table keeps its text in cells and a group
    in its members, so both have to be opened or their text is silently lost.
    """

    for shape in shapes:
        if isinstance(shape, GroupShape):
            yield from _shape_texts(shape.shapes)
        elif isinstance(shape, GraphicFrame) and shape.has_table:
            for row in shape.table.rows:
                yield "\t".join(cell.text.strip() for cell in row.cells)
        elif isinstance(shape, Shape) and (text := shape.text_frame.text.strip()):
            yield text
