#!/usr/bin/env python3
"""
Script to download roads for USA only from Bing Maps mined roads data.
Downloads Northern America region data, filters for USA, and saves each road
as a separate GeoJSON file in the output folder.
"""

import os
import sys
import requests
import zipfile
import json
import tempfile
from pathlib import Path
from tqdm import tqdm
import urllib3

# Disable SSL warnings (we'll handle SSL errors gracefully)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Ensure output is flushed immediately on Windows
sys.stdout.reconfigure(line_buffering=True)

# Configuration
NORTHERN_AMERICA_URL = "https://usaminedroads.z19.web.core.windows.net/drops/2025.04.28/Northern_America.zip"
COUNTRY_CODE = "USA"  # United States
OUTPUT_FOLDER = "USA_ROAD"

def download_file(url, output_path):
    """Download a file from URL with progress bar."""
    print(f"Downloading {url}...")
    # Try with SSL verification first, fall back to no verification if it fails
    # Note: Disabling verification is less secure but necessary in some environments
    response = None
    try:
        response = requests.get(url, stream=True, verify=True, timeout=60)
        response.raise_for_status()  # Raise an exception for bad status codes
    except (requests.exceptions.SSLError, requests.exceptions.RequestException) as e:
        if isinstance(e, requests.exceptions.SSLError):
            print("SSL certificate verification failed. Retrying with verification disabled...")
        else:
            print(f"Request failed: {e}. Retrying with SSL verification disabled...")
        try:
            response = requests.get(url, stream=True, verify=False, timeout=60)
            response.raise_for_status()
        except Exception as retry_error:
            print(f"Error downloading file: {retry_error}")
            raise
    
    if response is None:
        raise Exception("Failed to get response from server")
    
    total_size = int(response.headers.get('content-length', 0))
    
    with open(output_path, 'wb') as f, tqdm(
        desc="Downloading",
        total=total_size,
        unit='B',
        unit_scale=True,
        unit_divisor=1024,
    ) as bar:
        for chunk in response.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)
                bar.update(len(chunk))
    print(f"Downloaded to {output_path}")

def extract_zip(zip_path, extract_to):
    """Extract ZIP file to a directory."""
    print(f"Extracting {zip_path}...")
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(extract_to)
    print(f"Extracted to {extract_to}")

def process_usa_roads(tsv_file_path, output_folder):
    """Process TSV file and save USA roads one by one."""
    # Create output folder if it doesn't exist
    os.makedirs(output_folder, exist_ok=True)
    
    road_count = 0
    total_lines = 0
    
    # First pass: count total lines for progress bar
    print("Counting lines in TSV file...")
    with open(tsv_file_path, 'r', encoding='utf-8') as f:
        for _ in f:
            total_lines += 1
    
    print(f"Processing {total_lines} lines from TSV file...")
    print(f"Filtering for country: {COUNTRY_CODE}")
    
    # Second pass: process and save USA roads
    with open(tsv_file_path, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(tqdm(f, total=total_lines, desc="Processing roads"), 1):
            line = line.strip()
            if not line:
                continue
            
            # Split by TAB character
            parts = line.split('\t')
            if len(parts) < 2:
                continue
            
            alpha_code = parts[0].strip()
            geojson_str = '\t'.join(parts[1:])  # Join remaining parts in case TAB is in GeoJSON
            
            # Filter for USA only
            if alpha_code == COUNTRY_CODE:
                try:
                    # Parse GeoJSON to validate it
                    geojson_data = json.loads(geojson_str)
                    
                    # Save each road as a separate file
                    output_filename = f"USA_road_{road_count:08d}.geojson"
                    output_path = os.path.join(output_folder, output_filename)
                    
                    with open(output_path, 'w', encoding='utf-8') as out_file:
                        json.dump(geojson_data, out_file, indent=2, ensure_ascii=False)
                    
                    road_count += 1
                    
                    if road_count % 1000 == 0:
                        print(f"\nSaved {road_count} USA roads so far...")
                        
                except json.JSONDecodeError as e:
                    print(f"\nWarning: Invalid GeoJSON at line {line_num}: {e}")
                    continue
    
    print(f"\nCompleted! Saved {road_count} USA roads to {output_folder}/")
    return road_count

def main():
    """Main function to orchestrate the download and processing."""
    print("=" * 60)
    print("USA Roads Downloader")
    print("=" * 60)
    
    # Create temporary directory for download and extraction
    with tempfile.TemporaryDirectory() as temp_dir:
        zip_path = os.path.join(temp_dir, "Northern_America.zip")
        extract_dir = os.path.join(temp_dir, "extracted")
        os.makedirs(extract_dir, exist_ok=True)
        
        # Step 1: Download the Northern America ZIP file
        try:
            download_file(NORTHERN_AMERICA_URL, zip_path)
        except Exception as e:
            print(f"Error downloading file: {e}")
            return
        
        # Step 2: Extract the ZIP file
        try:
            extract_zip(zip_path, extract_dir)
        except Exception as e:
            print(f"Error extracting ZIP file: {e}")
            return
        
        # Step 3: Find the TSV file in extracted directory
        tsv_files = list(Path(extract_dir).rglob("*.tsv"))
        if not tsv_files:
            # Try .txt files as well
            tsv_files = list(Path(extract_dir).rglob("*.txt"))
        
        if not tsv_files:
            print("Error: Could not find TSV file in extracted archive")
            print(f"Files in extract directory: {list(Path(extract_dir).iterdir())}")
            return
        
        tsv_file_path = str(tsv_files[0])
        print(f"Found TSV file: {tsv_file_path}")
        
        # Step 4: Process and save USA roads
        try:
            road_count = process_usa_roads(tsv_file_path, OUTPUT_FOLDER)
            print(f"\n{'=' * 60}")
            print(f"Successfully processed {road_count} USA roads")
            print(f"Output folder: {os.path.abspath(OUTPUT_FOLDER)}")
            print(f"{'=' * 60}")
        except Exception as e:
            print(f"Error processing roads: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    main()

