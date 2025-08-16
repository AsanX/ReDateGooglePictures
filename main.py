import os
import json
import piexif
import pywintypes
import win32file
import win32con
from PIL import Image
from datetime import datetime, timezone

folder_path = "."  # set to your images folder

for filename in os.listdir(folder_path):
    if filename.endswith(".json"):
        json_path = os.path.join(folder_path, filename)

        with open(json_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)

        image_filename = metadata.get("title")
        taken_timestamp = metadata.get("photoTakenTime", {}).get("timestamp")

        if not image_filename or not taken_timestamp:
            print(f"Skipping {filename} — missing data")
            continue

        image_path = os.path.join(folder_path, image_filename)

        if not os.path.exists(image_path):
            print(f"⚠️ Image not found: {image_filename}")
            continue

        try:
            # Convert timestamp to EXIF-compliant format
            dt = datetime.fromtimestamp(int(taken_timestamp), timezone.utc)
            exif_time_str = dt.strftime("%Y:%m:%d %H:%M:%S")

            # Load or create EXIF data
            exif_dict = piexif.load(image_path)
            exif_dict["Exif"][piexif.ExifIFD.DateTimeOriginal] = exif_time_str.encode()
            exif_dict["Exif"][piexif.ExifIFD.DateTimeDigitized] = exif_time_str.encode()
            exif_dict["0th"][piexif.ImageIFD.DateTime] = exif_time_str.encode()

            # Dump and save
            exif_bytes = piexif.dump(exif_dict)
            image = Image.open(image_path)
            piexif.insert(exif_bytes, image_path)

            print(f"✅ Updated EXIF for: {image_filename} — {exif_time_str}")

        except Exception as e:
            print(f"❌ Failed to update {image_filename}: {e}")

# UNIX timestamp to FILETIME for Windows (100-nanosecond intervals since Jan 1, 1601)
def set_file_times(filepath, timestamp):
    wintime = pywintypes.Time(timestamp)

    # Open file handle
    handle = win32file.CreateFile(
        filepath,
        win32con.GENERIC_WRITE,
        win32con.FILE_SHARE_READ | win32con.FILE_SHARE_WRITE | win32con.FILE_SHARE_DELETE,
        None,
        win32con.OPEN_EXISTING,
        win32con.FILE_ATTRIBUTE_NORMAL,
        None
    )

    # Set creation, access, and modification times
    win32file.SetFileTime(handle, wintime, wintime, wintime)
    handle.close()
    print(f"🕒 Set file timestamps for: {os.path.basename(filepath)}")

# Call this after saving EXIF
set_file_times(image_path, int(taken_timestamp))