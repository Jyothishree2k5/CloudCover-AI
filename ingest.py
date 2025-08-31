import time
import pandas as pd
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import os

# Folder to watch
WATCHED_FOLDER = "./watched_folder"
os.makedirs(WATCHED_FOLDER, exist_ok=True)

class FileIngestionHandler(FileSystemEventHandler):
    def on_created(self, event):
        if not event.is_directory:
            file_path = event.src_path
            print(f"[INFO] New file detected: {file_path}")

            try:
                if file_path.endswith('.csv'):
                    df = pd.read_csv(file_path)
                    print("[INFO] CSV Content:")
                    print(df.head())
                    self.pass_to_masking_engine(df)

                elif file_path.endswith('.json'):
                    df = pd.read_json(file_path)
                    print("[INFO] JSON Content:")
                    print(df.head())
                    self.pass_to_masking_engine(df)

                else:
                    print("[WARNING] Unsupported file format.")
            except Exception as e:
                print(f"[ERROR] Failed to process file: {e}")

    def pass_to_masking_engine(self, df):
        # from presidio_analyzer import AnalyzerEngine
        # from presidio_anonymizer import AnonymizerEngine
        # from presidio_anonymizer.entities import AnonymizerConfig

        print("[INFO] Passing data to masking engine...")

        # analyzer = AnalyzerEngine()
        # anonymizer = AnonymizerEngine()

        # # Columns you want to mask (edit based on your dataset)
        # columns_to_mask = ['name', 'email', 'phone']

        # def mask_text(text):
        #     if pd.isna(text):
        #         return text
        #     results = analyzer.analyze(text=text, language='en')
        #     if not results:
        #         return text
        #     anonymized_result = anonymizer.anonymize(
        #         text=text,
        #         analyzer_results=results,
        #         anonymizers_config={
        #             "DEFAULT": AnonymizerConfig("replace", {"new_value": "***"})
        #         }
        #     )
        #     return anonymized_result.text

        # # Apply masking
        # for col in columns_to_mask:
        #     if col in df.columns:
        #         df[col] = df[col].astype(str).apply(mask_text)

        # # Save the output to a new file
        # output_path = "watched_folder/masked_output.csv"
        # df.to_csv(output_path, index=False)
        # print(f"[SUCCESS] Masked data saved to {output_path}")

# Set up and start observer
event_handler = FileIngestionHandler()
observer = Observer()
observer.schedule(event_handler, path=WATCHED_FOLDER, recursive=False)

print(f"[INFO] Monitoring folder: {WATCHED_FOLDER}")
observer.start()

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    observer.stop()
observer.join()
