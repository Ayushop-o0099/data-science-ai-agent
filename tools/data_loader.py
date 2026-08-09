from services.csv_reader import CSVReader


class DataLoader:

    def load_csv(self, file_path):

        return CSVReader.read(file_path)