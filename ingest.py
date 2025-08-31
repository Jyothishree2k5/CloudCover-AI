import time
import pandas as pd
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import os
import re
from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine

# Folders
WATCHED_FOLDER = "./watched_folder"
OUTPUT_FOLDER = "./masked_output"

os.makedirs(WATCHED_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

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
                    self.pass_to_masking_engine(df, file_path)

                elif file_path.endswith('.json'):
                    df = pd.read_json(file_path)
                    print("[INFO] JSON Content:")
                    print(df.head())
                    self.pass_to_masking_engine(df, file_path)

                elif file_path.endswith('.txt'):
                    with open(file_path, "r", encoding="utf-8") as f:
                        text_content = f.read()
                    print("[INFO] TXT Content:")
                    print(text_content[:200], "...")  # Preview first 200 chars
                    self.mask_text_file(text_content, file_path)

                else:
                    print("[WARNING] Unsupported file format.")
            except Exception as e:
                print(f"[ERROR] Failed to process file: {e}")

    def pass_to_masking_engine(self, df, file_path):
        print("[INFO] Passing data to masking engine...")

        analyzer = AnalyzerEngine()
        anonymizer = AnonymizerEngine()

        # Columns you want to mask (edit based on your dataset)
        columns_to_mask = ['name', 'email', 'phone', 'aadhaar']

        # Helper function: length-preserving redaction
        def mask_text(text):
            if pd.isna(text):
                return text

            results = analyzer.analyze(text=text, language='en')
            masked_text = text
            for r in sorted(results, key=lambda x: x.start, reverse=True):
                original_value = text[r.start:r.end]
                masked_value = '*' * len(original_value)
                masked_text = masked_text[:r.start] + masked_value + masked_text[r.end:]

            # Aadhaar + phone regex cleanup
            masked_text = re.sub(r'\d{4}\s\d{4}\s\d{4}', lambda x: '*' * len(x.group()), masked_text)
            masked_text = re.sub(r'\b\d{10}\b', lambda x: '*' * len(x.group()), masked_text)

            return masked_text

        for col in columns_to_mask:
            if col in df.columns:
                df[col] = df[col].astype(str).apply(mask_text)

        # Save in masked_output folder with same filename
        filename = os.path.basename(file_path).replace(".csv", "_masked.csv").replace(".json", "_masked.csv")
        output_path = os.path.join(OUTPUT_FOLDER, filename)
        df.to_csv(output_path, index=False)
        print(f"[SUCCESS] Masked data saved to {output_path}")

    def mask_text_file(self, text_content, file_path):
        print("[INFO] Masking TXT file...")

        analyzer = AnalyzerEngine()

        results = analyzer.analyze(text=text_content, language='en')
        masked_text = text_content
        for r in sorted(results, key=lambda x: x.start, reverse=True):
            original_value = text_content[r.start:r.end]
            masked_value = '*' * len(original_value)
            masked_text = masked_text[:r.start] + masked_value + masked_text[r.end:]

        # Aadhaar & phone regex masking
        masked_text = re.sub(r'\d{4}\s\d{4}\s\d{4}', lambda x: '*' * len(x.group()), masked_text)
        masked_text = re.sub(r'\b\d{10}\b', lambda x: '*' * len(x.group()), masked_text)

        # Save in masked_output folder
        filename = os.path.basename(file_path).replace(".txt", "_masked.txt")
        output_path = os.path.join(OUTPUT_FOLDER, filename)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(masked_text)

        print(f"[SUCCESS] Masked TXT file saved to {output_path}")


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
