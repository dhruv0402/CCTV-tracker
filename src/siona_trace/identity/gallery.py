"""Gallery interface and implementations for enrolled face templates."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from uuid import UUID

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class GalleryTemplate:
    """An enrolled face template."""

    template_id: UUID
    person_id: UUID
    embedding: NDArray[np.float32]
    model_version: str
    quality: float


class Gallery(ABC):
    """Interface for querying and managing enrolled face templates."""

    @abstractmethod
    def add_template(self, template: GalleryTemplate) -> None:
        """Add an enrolled template."""

    @abstractmethod
    def remove_person(self, person_id: UUID) -> int:
        """Remove all templates for a person; return count removed."""

    @abstractmethod
    def all_templates(self) -> list[GalleryTemplate]:
        """Return all active templates."""


class InMemoryGallery(Gallery):
    """In-memory gallery for unit tests and CPU simulation."""

    def __init__(self) -> None:
        self._templates: list[GalleryTemplate] = []

    def add_template(self, template: GalleryTemplate) -> None:
        self._templates.append(template)

    def remove_person(self, person_id: UUID) -> int:
        before = len(self._templates)
        self._templates = [t for t in self._templates if t.person_id != person_id]
        return before - len(self._templates)

    def all_templates(self) -> list[GalleryTemplate]:
        return list(self._templates)
