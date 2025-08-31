import time
import pandas as pd
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import os
import re
from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine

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
        print("[INFO] Passing data to masking engine...")

        analyzer = AnalyzerEngine()
        anonymizer = AnonymizerEngine()

        # Columns you want to mask (edit based on your dataset)
        columns_to_mask = ['name', 'email', 'phone', 'aadhaar']

        # Helper function: length-preserving redaction
        def mask_text(text):
            if pd.isna(text):
                return text

            # Step 1: Presidio entity detection
            results = analyzer.analyze(text=text, language='en')

            # Step 2: Replace detected entities with '*' (length preserved)
            masked_text = text
            for r in sorted(results, key=lambda x: x.start, reverse=True):
                original_value = text[r.start:r.end]
                masked_value = '*' * len(original_value)
                masked_text = masked_text[:r.start] + masked_value + masked_text[r.end:]

            # Step 3: Extra regex for Aadhaar and phone patterns
            masked_text = re.sub(r'\d{4}\s\d{4}\s\d{4}', lambda x: '*' * len(x.group()), masked_text)
            masked_text = re.sub(r'\b\d{10}\b', lambda x: '*' * len(x.group()), masked_text)

            return masked_text

        # Apply masking column-wise
        for col in columns_to_mask:
            if col in df.columns:
                df[col] = df[col].astype(str).apply(mask_text)

        # Save the output to a new file
        output_path = "watched_folder/masked_output.csv"
        df.to_csv(output_path, index=False)
        print(f"[SUCCESS] Masked data saved to {output_path}")

   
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
