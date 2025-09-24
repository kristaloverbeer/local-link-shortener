from abc import ABC, abstractmethod
from typing import Any, Dict
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class BaseCommand(BaseModel, ABC):
    """Base class for all commands"""

    id: UUID = Field(default_factory=uuid4)
    command_type: str

    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """Convert command to dictionary for serialization"""
        pass

    @classmethod
    @abstractmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BaseCommand":
        """Create command from dictionary"""
        pass


class CommandHandlerInterface(ABC):
    """Interface for command handlers"""

    @abstractmethod
    async def handle(self, command: BaseCommand) -> Dict[str, Any]:
        """Handle the command and return result"""
        pass

    @abstractmethod
    def get_command_type(self) -> str:
        """Get the command type this handler processes"""
        pass
