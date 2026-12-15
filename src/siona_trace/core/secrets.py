"""SecretStore interface and environment-backed implementation."""

import os
from abc import ABC, abstractmethod


class SecretStore(ABC):
    @abstractmethod
    def get_secret(self, name: str) -> str:
        """Retrieve a secret by name."""


class EnvSecretStore(SecretStore):
    """Dev/container secret store reading from environment variables."""

    def get_secret(self, name: str) -> str:
        val = os.environ.get(name)
        if not val:
            raise KeyError(f"Secret not found in environment: {name}")
        return val
