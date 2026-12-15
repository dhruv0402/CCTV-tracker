"""PostgreSQL + pgvector Gallery implementation."""

from uuid import UUID

import numpy as np
from sqlalchemy import create_engine, text

from siona_trace.identity.gallery import Gallery, GalleryTemplate


class PgVectorGallery(Gallery):
    """Production pgvector-backed gallery."""

    def __init__(self, database_sync_url: str) -> None:
        self._engine = create_engine(database_sync_url, pool_pre_ping=True)

    def add_template(self, template: GalleryTemplate) -> None:
        vec_str = "[" + ",".join(f"{x:.6f}" for x in template.embedding.tolist()) + "]"
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO face_templates "
                    "(template_id, person_id, embedding, model_version, quality) "
                    "VALUES (:tid, :pid, CAST(:emb AS vector), :mv, :q)"
                ),
                {
                    "tid": str(template.template_id),
                    "pid": str(template.person_id),
                    "emb": vec_str,
                    "mv": template.model_version,
                    "q": template.quality,
                },
            )

    def remove_person(self, person_id: UUID) -> int:
        with self._engine.begin() as conn:
            res = conn.execute(
                text("DELETE FROM face_templates WHERE person_id = :pid"),
                {"pid": str(person_id)},
            )
            return int(res.rowcount or 0)

    def all_templates(self) -> list[GalleryTemplate]:
        with self._engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT template_id, person_id, embedding::text, "
                    "model_version, quality FROM face_templates"
                )
            ).fetchall()
        out: list[GalleryTemplate] = []
        for tid, pid, emb_text, mv, q in rows:
            vals = [float(v) for v in str(emb_text).strip("[]").split(",")]
            out.append(
                GalleryTemplate(
                    template_id=UUID(str(tid)),
                    person_id=UUID(str(pid)),
                    embedding=np.array(vals, dtype=np.float32),
                    model_version=str(mv),
                    quality=float(str(q)),
                )
            )
        return out
