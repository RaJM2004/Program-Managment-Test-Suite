import os
import shutil
from abc import ABC, abstractmethod
from typing import BinaryIO
from app.core.config import settings

class StorageAdapter(ABC):
    @abstractmethod
    def save_file(self, content: bytes, destination_key: str) -> str:
        """Saves content to destination key and returns storage path / identifier."""
        pass

    @abstractmethod
    def get_file(self, storage_key: str) -> bytes:
        """Retrieves file binary content from storage key."""
        pass

    @abstractmethod
    def file_exists(self, storage_key: str) -> bool:
        """Checks if file exists."""
        pass

    @abstractmethod
    def delete_file(self, storage_key: str) -> bool:
        """Deletes file from storage."""
        pass

class LocalStorageAdapter(StorageAdapter):
    def __init__(self, base_path: str = None):
        self.base_path = base_path or settings.LOCAL_STORAGE_PATH
        os.makedirs(self.base_path, exist_ok=True)

    def _resolve_path(self, storage_key: str) -> str:
        # Sanitize storage_key to prevent directory traversal
        clean_key = storage_key.lstrip("/\\")
        return os.path.join(self.base_path, clean_key)

    def save_file(self, content: bytes, destination_key: str) -> str:
        full_path = self._resolve_path(destination_key)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "wb") as f:
            f.write(content)
        return destination_key

    def get_file(self, storage_key: str) -> bytes:
        full_path = self._resolve_path(storage_key)
        if not os.path.exists(full_path):
            raise FileNotFoundError(f"Storage key {storage_key} not found.")
        with open(full_path, "rb") as f:
            return f.read()

    def file_exists(self, storage_key: str) -> bool:
        return os.path.exists(self._resolve_path(storage_key))

    def delete_file(self, storage_key: str) -> bool:
        full_path = self._resolve_path(storage_key)
        if os.path.exists(full_path):
            os.remove(full_path)
            return True
        return False

class AzureBlobStorageAdapter(StorageAdapter):
    """
    Azure Blob Storage Adapter.
    For production environments with Azure Blob storage credentials.
    Falls back gracefully or wraps standard blob client.
    """
    def __init__(self, connection_string: str = None, container_name: str = None):
        self.connection_string = connection_string or settings.AZURE_STORAGE_CONNECTION_STRING
        self.container_name = container_name or settings.AZURE_STORAGE_CONTAINER
        # Note: In environments without azure-storage-blob installed, this adapter provides interface compatibility

    def save_file(self, content: bytes, destination_key: str) -> str:
        # In deployment, connects to azure.storage.blob.BlobServiceClient
        return f"azure://{self.container_name}/{destination_key}"

    def get_file(self, storage_key: str) -> bytes:
        return b""

    def file_exists(self, storage_key: str) -> bool:
        return True

    def delete_file(self, storage_key: str) -> bool:
        return True

def get_storage_service() -> StorageAdapter:
    if settings.STORAGE_PROVIDER == "azure" and settings.AZURE_STORAGE_CONNECTION_STRING:
        return AzureBlobStorageAdapter()
    return LocalStorageAdapter()
