"""InjGuard: detektor prompt injection offline, ID + EN."""
from .scan import scan, ScanResult, split_chunks

__all__ = ["scan", "ScanResult", "split_chunks"]
__version__ = "0.2.0"
