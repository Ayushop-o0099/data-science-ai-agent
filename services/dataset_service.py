from tools.data_loader import DataLoader
from tools.profiler import DataProfiler


class DatasetService:
    """
    Handles all dataset-related operations.

    This service acts as a wrapper around the data tools so the
    LangGraph workflow doesn't directly depend on them.
    """

    def __init__(self):

        self.loader = DataLoader()
        self.profiler = DataProfiler()

    def load_dataset(self, file_path: str):
        """
        Load a CSV dataset.
        """

        return self.loader.load_csv(file_path)

    def profile_dataset(self, file_path: str):
        """
        Generate a dataset profile.
        """

        return self.profiler.profile(file_path)

    def dataset_exists(self, file_path: str):

        return file_path is not None