"""Demo seed script: process PDFs in data/ and add them as notes."""
from modules import db
from modules import ocr
import os


def seed():
    db.init_db()
    data_dir = os.path.join(os.path.dirname(__file__), "data")
    files = [f for f in os.listdir(data_dir) if f.lower().endswith(('.pdf','.png','.jpg','.jpeg'))]
    for f in files:
        path = os.path.join(data_dir, f)
        print("Processing", path)
        text, images = ocr.extract_text_and_images(path, dest_dir=os.path.join(os.path.dirname(__file__), 'uploads'))
        nid = db.insert_note(uploader="seed", subject="Demo", topic="Seed", orig_filename=f, file_path=path, extracted_text=text, images_json=images)
        print("Inserted note", nid)


if __name__ == '__main__':
    seed()
