"""
File Storage Module
Handles file storage with support for local filesystem and S3-compatible storage
"""
import os
import shutil
import hashlib
from pathlib import Path
from typing import Optional, BinaryIO, Union
from datetime import datetime

# Storage configuration from environment
STORAGE_TYPE = os.environ.get("DDE_STORAGE_TYPE", "local").lower()

# S3/MinIO configuration
S3_BUCKET = os.environ.get("DDE_S3_BUCKET", "")
S3_REGION = os.environ.get("DDE_S3_REGION", "us-east-1")
S3_ACCESS_KEY = os.environ.get("DDE_S3_ACCESS_KEY", "")
S3_SECRET_KEY = os.environ.get("DDE_S3_SECRET_KEY", "")
S3_ENDPOINT = os.environ.get("DDE_S3_ENDPOINT", "")  # For MinIO

# Local storage configuration
LOCAL_STORAGE_PATH = os.environ.get("DDE_LOCAL_STORAGE_PATH", "data/files")

# Ensure local storage directory exists
os.makedirs(LOCAL_STORAGE_PATH, exist_ok=True)


class StorageManager:
    """Manages file storage operations."""
    
    def __init__(self):
        self.storage_type = STORAGE_TYPE
        self.s3_client = None
        
        if self.storage_type == "s3":
            self._init_s3()
    
    def _init_s3(self):
        """Initialize S3/MinIO client."""
        try:
            import boto3
            from botocore.client import Config
            
            # Configure S3 client
            s3_config = Config(
                signature_version='s3v4',
                retries={'max_attempts': 3}
            )
            
            if S3_ENDPOINT:  # MinIO or custom S3 endpoint
                self.s3_client = boto3.client(
                    's3',
                    endpoint_url=S3_ENDPOINT,
                    aws_access_key_id=S3_ACCESS_KEY,
                    aws_secret_access_key=S3_SECRET_KEY,
                    region_name=S3_REGION,
                    config=s3_config
                )
            else:  # AWS S3
                self.s3_client = boto3.client(
                    's3',
                    aws_access_key_id=S3_ACCESS_KEY,
                    aws_secret_access_key=S3_SECRET_KEY,
                    region_name=S3_REGION,
                    config=s3_config
                )
            
            # Test connection
            self.s3_client.head_bucket(Bucket=S3_BUCKET)
            print(f"✅ S3 storage connected: {S3_BUCKET}")
            
        except Exception as e:
            print(f"⚠️ S3 connection failed, falling back to local storage: {e}")
            self.storage_type = "local"
            self.s3_client = None
    
    def _generate_file_key(self, filename: str, folder: str = "") -> str:
        """Generate a unique file key/path."""
        timestamp = datetime.now().strftime("%Y/%m/%d")
        file_hash = hashlib.md5(f"{filename}{datetime.now().isoformat()}".encode()).hexdigest()[:8]
        
        if folder:
            return f"{folder}/{timestamp}/{file_hash}_{filename}"
        return f"{timestamp}/{file_hash}_{filename}"
    
    def save_file(self, file_data: Union[bytes, BinaryIO, str], filename: str, 
                  folder: str = "", content_type: Optional[str] = None) -> dict:
        """
        Save a file to storage.
        
        Returns:
            dict with file_key, url, size
        """
        file_key = self._generate_file_key(filename, folder)
        
        if self.storage_type == "s3" and self.s3_client:
            return self._save_to_s3(file_data, file_key, content_type)
        else:
            return self._save_to_local(file_data, file_key)
    
    def _save_to_s3(self, file_data: Union[bytes, BinaryIO], file_key: str, 
                    content_type: Optional[str] = None) -> dict:
        """Save file to S3/MinIO."""
        if isinstance(file_data, str):
            file_data = file_data.encode('utf-8')
        
        extra_args = {}
        if content_type:
            extra_args['ContentType'] = content_type
        
        # Enable encryption
        extra_args['ServerSideEncryption'] = 'AES256'
        
        self.s3_client.put_object(
            Bucket=S3_BUCKET,
            Key=file_key,
            Body=file_data,
            **extra_args
        )
        
        # Generate presigned URL (valid for 1 hour)
        url = self.s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': S3_BUCKET, 'Key': file_key},
            ExpiresIn=3600
        )
        
        # Get file size
        response = self.s3_client.head_object(Bucket=S3_BUCKET, Key=file_key)
        size = response['ContentLength']
        
        return {
            "file_key": file_key,
            "url": url,
            "size": size,
            "storage": "s3"
        }
    
    def _save_to_local(self, file_data: Union[bytes, BinaryIO, str], file_key: str) -> dict:
        """Save file to local filesystem."""
        file_path = Path(LOCAL_STORAGE_PATH) / file_key
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        if isinstance(file_data, str):
            # File path - copy file
            shutil.copy2(file_data, file_path)
        elif isinstance(file_data, bytes):
            file_path.write_bytes(file_data)
        else:
            # BinaryIO
            with open(file_path, 'wb') as f:
                shutil.copyfileobj(file_data, f)
        
        return {
            "file_key": file_key,
            "url": str(file_path),
            "size": file_path.stat().st_size,
            "storage": "local"
        }
    
    def get_file(self, file_key: str) -> Optional[bytes]:
        """Retrieve file data."""
        if self.storage_type == "s3" and self.s3_client:
            try:
                response = self.s3_client.get_object(Bucket=S3_BUCKET, Key=file_key)
                return response['Body'].read()
            except Exception:
                return None
        else:
            file_path = Path(LOCAL_STORAGE_PATH) / file_key
            if file_path.exists():
                return file_path.read_bytes()
            return None
    
    def delete_file(self, file_key: str) -> bool:
        """Delete a file from storage."""
        try:
            if self.storage_type == "s3" and self.s3_client:
                self.s3_client.delete_object(Bucket=S3_BUCKET, Key=file_key)
            else:
                file_path = Path(LOCAL_STORAGE_PATH) / file_key
                if file_path.exists():
                    file_path.unlink()
            return True
        except Exception:
            return False
    
    def file_exists(self, file_key: str) -> bool:
        """Check if file exists."""
        try:
            if self.storage_type == "s3" and self.s3_client:
                self.s3_client.head_object(Bucket=S3_BUCKET, Key=file_key)
                return True
            else:
                return (Path(LOCAL_STORAGE_PATH) / file_key).exists()
        except Exception:
            return False
    
    def get_file_url(self, file_key: str, expires_in: int = 3600) -> Optional[str]:
        """Get URL to access file (presigned URL for S3)."""
        if self.storage_type == "s3" and self.s3_client:
            try:
                return self.s3_client.generate_presigned_url(
                    'get_object',
                    Params={'Bucket': S3_BUCKET, 'Key': file_key},
                    ExpiresIn=expires_in
                )
            except Exception:
                return None
        else:
            file_path = Path(LOCAL_STORAGE_PATH) / file_key
            if file_path.exists():
                return str(file_path)
            return None
    
    def get_storage_stats(self) -> dict:
        """Get storage usage statistics."""
        if self.storage_type == "s3" and self.s3_client:
            try:
                # List objects and calculate total size
                total_size = 0
                object_count = 0
                
                paginator = self.s3_client.get_paginator('list_objects_v2')
                for page in paginator.paginate(Bucket=S3_BUCKET):
                    for obj in page.get('Contents', []):
                        total_size += obj['Size']
                        object_count += 1
                
                return {
                    "storage_type": "s3",
                    "bucket": S3_BUCKET,
                    "total_size_mb": round(total_size / (1024 * 1024), 2),
                    "object_count": object_count,
                    "region": S3_REGION
                }
            except Exception as e:
                return {"error": str(e)}
        else:
            # Local storage stats
            total_size = 0
            file_count = 0
            
            storage_path = Path(LOCAL_STORAGE_PATH)
            if storage_path.exists():
                for file in storage_path.rglob('*'):
                    if file.is_file():
                        total_size += file.stat().st_size
                        file_count += 1
            
            return {
                "storage_type": "local",
                "path": LOCAL_STORAGE_PATH,
                "total_size_mb": round(total_size / (1024 * 1024), 2),
                "file_count": file_count
            }


class FileUploadHandler:
    """Handles file uploads with validation and processing."""
    
    ALLOWED_EXTENSIONS = {
        'csv', 'xlsx', 'xls', 'json', 'parquet', 
        'pdf', 'txt', 'xml', 'zip'
    }
    
    MAX_FILE_SIZE = int(os.environ.get("DDE_MAX_FILE_MB", "500")) * 1024 * 1024
    
    def __init__(self):
        self.storage = StorageManager()
    
    def validate_file(self, filename: str, file_size: int) -> tuple[bool, str]:
        """Validate file before upload."""
        # Check extension
        ext = filename.split('.')[-1].lower()
        if ext not in self.ALLOWED_EXTENSIONS:
            return False, f"File type .{ext} not allowed"
        
        # Check size
        if file_size > self.MAX_FILE_SIZE:
            max_mb = self.MAX_FILE_SIZE / (1024 * 1024)
            return False, f"File too large. Max size: {max_mb:.0f} MB"
        
        return True, "Valid"
    
    def handle_upload(self, file_data, filename: str, user_id: str,
                      folder: str = "uploads") -> dict:
        """
        Handle complete file upload process.
        
        Returns:
            dict with upload result and metadata
        """
        # Validate
        file_size = len(file_data) if isinstance(file_data, bytes) else os.path.getsize(file_data)
        is_valid, message = self.validate_file(filename, file_size)
        
        if not is_valid:
            return {"success": False, "error": message}
        
        # Save to storage
        folder = f"{folder}/{user_id}" if user_id else folder
        result = self.storage.save_file(file_data, filename, folder)
        
        # Add metadata
        result.update({
            "success": True,
            "uploaded_by": user_id,
            "uploaded_at": datetime.now().isoformat(),
            "original_filename": filename
        })
        
        return result


# Global instances
storage_manager = StorageManager()
file_handler = FileUploadHandler()
