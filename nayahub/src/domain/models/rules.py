# src/domain/rules/hadh_myad.py
from datetime import datetime, timezone, timedelta
from typing import Tuple
from src.domain.models.enums import UrgencyLevel

class HadhMyadEngine:
    """Pure domain rule engine calculating Nepalese legal statute of limitations."""

    @staticmethod
    def calculate_remaining_days(
        incident_date: datetime, 
        statutory_limit_days: int,
        current_time: datetime = None
    ) -> Tuple[int, UrgencyLevel]:
        """
        Calculates exact remaining days to file a lawsuit and maps an operational urgency tier.

        Args:
            incident_date: Datetime when the breach or action occurred.
            statutory_limit_days: The legal window permitted by Nepalese law (e.g., 90 days for contracts).
            current_time: Override parameter for unit testing, defaults to UTC now.

        Returns:
            Tuple[int, UrgencyLevel]: Remaining days count and evaluated urgency classification.
        """
        if current_time is None:
            current_time = datetime.now(timezone.utc)
            
        # Ensure incident_date has timezone awareness
        if incident_date.tzinfo is None:
            incident_date = incident_date.replace(tzinfo=timezone.utc)

        elapsed_time: timedelta = current_time - incident_date
        elapsed_days: int = elapsed_time.days
        remaining_days: int = statutory_limit_days - elapsed_days

        if remaining_days <= 0:
            return 0, UrgencyLevel.LOW  # Expired, legal remedy barred

        if remaining_days <= 7:
            return remaining_days, UrgencyLevel.CRITICAL
        elif remaining_days <= 30:
            return remaining_days, UrgencyLevel.HIGH
        elif remaining_days <= 60:
            return remaining_days, UrgencyLevel.MEDIUM
        
        return remaining_days, UrgencyLevel.LOW