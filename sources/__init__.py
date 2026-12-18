"""Where the agent gets shop data. Today: the data center. Later: a real shop, same interface."""

from .base import DataSource
from .data_center import DataCenterSource

__all__ = ["DataCenterSource", "DataSource"]
