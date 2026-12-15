"""Evidence export service with SHA-256 manifest and Ed25519 asymmetric signature."""

import hashlib
import json
from dataclasses import dataclass
from uuid import UUID, uuid4

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
)

from siona_trace.core.config import Settings
from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditLog
from siona_trace.store.sightings import SightingStore


@dataclass(frozen=True)
class ExportPackage:
    export_id: UUID
    case_id: UUID
    manifest_json: str
    manifest_sha256: str
    signature_hex: str
    public_key_hex: str
    includes_unverified: bool


class ExportService:
    """Build hash-verified, Ed25519-signed evidence manifests for a case."""

    def __init__(self, store: SightingStore, audit: AuditLog, signing_key: str) -> None:
        self._store = store
        self._audit = audit
        seed = hashlib.sha256(signing_key.encode("utf-8")).digest()
        self._private_key = Ed25519PrivateKey.from_private_bytes(seed)
        self._public_key_hex = (
            self._private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
        )

    def export_case_evidence(
        self,
        *,
        case_id: UUID,
        sighting_ids: list[str],
        exported_by: UUID,
        actor_role: str,
        file_bytes_map: dict[str, bytes] | None = None,
    ) -> ExportPackage:
        files_meta: list[dict[str, str]] = []
        includes_unverified = False

        for sid in sighting_ids:
            s = self._store.get(sid)
            if s is None:
                continue
            if s.verification_state != "VERIFIED_BY_HUMAN":
                includes_unverified = True
            payload_bytes = (file_bytes_map or {}).get(sid, sid.encode("utf-8"))
            file_hash = hashlib.sha256(payload_bytes).hexdigest()
            files_meta.append(
                {
                    "sighting_id": sid,
                    "verification_state": s.verification_state,
                    "sha256": file_hash,
                }
            )

        export_id = uuid4()
        manifest = {
            "export_id": str(export_id),
            "case_id": str(case_id),
            "exported_by": str(exported_by),
            "exported_at": now_utc().isoformat(),
            "includes_unverified": includes_unverified,
            "key_id": hashlib.sha256(bytes.fromhex(self._public_key_hex)).hexdigest()[:16],
            "public_key_hex": self._public_key_hex,
            "files": files_meta,
        }
        manifest_json = json.dumps(manifest, sort_keys=True, separators=(",", ":"))
        manifest_bytes = manifest_json.encode("utf-8")
        manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
        signature_hex = self._private_key.sign(manifest_bytes).hex()

        self._audit.record(
            actor_id=exported_by,
            actor_role=actor_role,
            action="evidence.exported",
            target_type="export",
            target_id=str(export_id),
            case_id=case_id,
            detail={"manifest_sha256": manifest_sha256, "includes_unverified": includes_unverified},
        )
        return ExportPackage(
            export_id=export_id,
            case_id=case_id,
            manifest_json=manifest_json,
            manifest_sha256=manifest_sha256,
            signature_hex=signature_hex,
            public_key_hex=self._public_key_hex,
            includes_unverified=includes_unverified,
        )


def verify_export_package(
    manifest_json: str, signature_hex: str, trusted_public_key_hex: str
) -> bool:
    """Verify an export manifest using an externally trusted Ed25519 public key."""
    pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(trusted_public_key_hex))
    pub.verify(bytes.fromhex(signature_hex), manifest_json.encode("utf-8"))
    return True


def verify_export_from_settings(manifest_json: str, signature_hex: str, settings: Settings) -> bool:
    """Verify an export manifest using the trusted key derived from Settings/SecretStore."""
    seed = hashlib.sha256(settings.jwt_secret.encode("utf-8")).digest()
    trusted_pub_hex = (
        Ed25519PrivateKey.from_private_bytes(seed)
        .public_key()
        .public_bytes(Encoding.Raw, PublicFormat.Raw)
        .hex()
    )
    return verify_export_package(manifest_json, signature_hex, trusted_pub_hex)


def verify_export_with_keyring(
    manifest_json: str, signature_hex: str, trusted_keyring: dict[str, str]
) -> bool:
    """Verify an export manifest by looking up key_id in an external trusted keyring."""
    data = json.loads(manifest_json)
    key_id = str(data.get("key_id", ""))
    trusted_pub = trusted_keyring.get(key_id)
    if trusted_pub is None:
        raise KeyError(f"Untrusted or unknown export key_id: {key_id}")
    return verify_export_package(manifest_json, signature_hex, trusted_pub)
