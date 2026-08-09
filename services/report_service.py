import json
import os
from datetime import datetime

from services.config import config


class ReportService:
    """
    Handles saving analysis reports.
    """

    def __init__(self):

        self.report_path = config.REPORT_PATH

        os.makedirs(
            self.report_path,
            exist_ok=True
        )

    def save_report(
        self,
        report: dict,
        file_name: str = None
    ):

        if file_name is None:

            file_name = (
                datetime.now()
                .strftime("%Y%m%d_%H%M%S")
            )

        output_path = os.path.join(
            self.report_path,
            f"{file_name}.json"
        )

        with open(
            output_path,
            "w",
            encoding="utf-8"
        ) as f:

            json.dump(
                report,
                f,
                indent=4,
                ensure_ascii=False
            )

        return output_path