import os
import requests
from pathlib import Path
import time
import json
from tqdm import tqdm
import logging
from datetime import datetime

# Configuration
API_URL = "https://onesource.viithiisyserp.com/api/workflows/upload"
BEARER_TOKEN = ""  # Replace with your token
FILES_DIRECTORY = "IE - Prosthetics"  # Replace with your files directory
DELAY_BETWEEN_REQUESTS = 0.5  # Seconds between requests
MAX_RETRIES = 1  # Number of retries for failed uploads
TIMEOUT = 30  # Request timeout in seconds

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'upload_log_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler()
    ]
)

# Headers
headers = {
    'Authorization': f'Bearer {BEARER_TOKEN}'
}

def upload_file_with_retry(file_path, max_retries=MAX_RETRIES):
    """Upload a file with retry logic"""
    for attempt in range(max_retries + 1):
        try:
            with open(file_path, 'rb') as file:
                # Prepare form data - exactly as your API expects
                files = {
                    'file': (os.path.basename(file_path), file, 'application/octet-stream')
                }

                # API requires only 'name' field with constant value
                data = {
                    'name': 'IE - Prosthetics'
                }

                response = requests.post(
                    API_URL,
                    headers=headers,
                    files=files,
                    data=data,
                    timeout=TIMEOUT
                )

                if response.status_code in [200, 201]:
                    logging.info(f"Successfully uploaded: {os.path.basename(file_path)}")
                    return True, response.json() if response.text else {}
                else:
                    error_msg = f"HTTP {response.status_code}: {response.text}"
                    if attempt < max_retries:
                        logging.warning(f"Attempt {attempt + 1} failed for {os.path.basename(file_path)}: {error_msg}. Retrying...")
                        time.sleep(2 ** attempt)  # Exponential backoff
                        continue
                    else:
                        logging.error(f"All attempts failed for {os.path.basename(file_path)}: {error_msg}")
                        return False, error_msg

        except Exception as e:
            error_msg = str(e)
            if attempt < max_retries:
                logging.warning(f"Attempt {attempt + 1} failed for {os.path.basename(file_path)}: {error_msg}. Retrying...")
                time.sleep(2 ** attempt)
                continue
            else:
                logging.error(f"All attempts failed for {os.path.basename(file_path)}: {error_msg}")
                return False, error_msg

    return False, "Max retries exceeded"

def get_files_to_upload(directory, extensions=None):
    """Get all files from directory, optionally filtered by extensions"""
    files = []

    if extensions is None:
        # Common file extensions (customize as needed)
        extensions = ['.jpg', '.jpeg', '.png', '.pdf', '.txt', '.doc', '.docx', '.mp4', '.avi']

    for file_path in Path(directory).rglob('*'):
        if file_path.is_file():
            if any(file_path.suffix.lower() == ext for ext in extensions):
                files.append(file_path)

    return files

def save_results(results, filename="upload_results.json"):
    """Save upload results to JSON file"""
    with open(filename, 'w') as f:
        json.dump(results, f, indent=2, default=str)

def main():
    """Main function with progress bar and detailed logging"""
    print("🚀 Starting bulk file upload...")
    logging.info("Starting bulk file upload process")

    # Check directory
    if not os.path.exists(FILES_DIRECTORY):
        print(f"❌ Directory {FILES_DIRECTORY} does not exist!")
        return

    # Get files to upload
    files_to_upload = get_files_to_upload(FILES_DIRECTORY)

    if len(files_to_upload) == 0:
        print("❌ No files found in the directory!")
        return

    print(f"📁 Found {len(files_to_upload)} files to upload")

    # Track results
    results = {
        'start_time': datetime.now().isoformat(),
        'total_files': len(files_to_upload),
        'successful_uploads': [],
        'failed_uploads': [],
        'summary': {}
    }

    # Upload files with progress bar
    with tqdm(total=len(files_to_upload), desc="Uploading files") as pbar:
        for file_path in files_to_upload:
            pbar.set_description(f"Uploading: {os.path.basename(file_path)[:20]}...")

            success, response_data = upload_file_with_retry(file_path)

            if success:
                results['successful_uploads'].append({
                    'filename': str(file_path),
                    'response': response_data,
                    'timestamp': datetime.now().isoformat()
                })
            else:
                results['failed_uploads'].append({
                    'filename': str(file_path),
                    'error': response_data,
                    'timestamp': datetime.now().isoformat()
                })

            pbar.update(1)

            # Delay between requests
            if DELAY_BETWEEN_REQUESTS > 0:
                time.sleep(DELAY_BETWEEN_REQUESTS)

    # Calculate final results
    results['end_time'] = datetime.now().isoformat()
    results['summary'] = {
        'successful_count': len(results['successful_uploads']),
        'failed_count': len(results['failed_uploads']),
        'success_rate': len(results['successful_uploads']) / len(files_to_upload) * 100
    }

    # Save results
    save_results(results)

    # Print summary
    print("\n" + "="*60)
    print("📊 UPLOAD SUMMARY")
    print("="*60)
    print(f"Total files processed: {results['total_files']}")
    print(f"Successful uploads: {results['summary']['successful_count']}")
    print(f"Failed uploads: {results['summary']['failed_count']}")
    print(f"Success rate: {results['summary']['success_rate']:.1f}%")
    print("Results saved to: upload_results.json")
    print("="*60)

    logging.info(f"Upload process completed. Success rate: {results['summary']['success_rate']:.1f}%")

if __name__ == "__main__":
    main()
