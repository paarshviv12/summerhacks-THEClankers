import logging
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


def parse_report(file_path: str) -> List[Dict[str, Any]]:
    logger.warning("Report parser stub invoked", extra={"file_path": file_path})
    return []
