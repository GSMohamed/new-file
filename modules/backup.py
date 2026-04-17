"""
Backup & Recovery Module
Handles automated database backups and recovery operations
"""
import os
import json
import gzip
import shutil
import schedule
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List

# Backup configuration from environment
BACKUP_DIR = os.environ.get("DDE_BACKUP_DIR", "backups")
BACKUP_RETENTION_DAYS = int(os.environ.get("DDE_BACKUP_RETENTION_DAYS", "30"))
AUTO_BACKUP_ENABLED = os.environ.get("DDE_AUTO_BACKUP", "false").lower() == "true"
AUTO_BACKUP_SCHEDULE = os.environ.get("DDE_AUTO_BACKUP_SCHEDULE", "02:00")  # 2 AM daily

# Ensure backup directory exists
os.makedirs(BACKUP_DIR, exist_ok=True)

class BackupManager:
    """Manages database backups and recovery."""
    
    def __init__(self):
        self.backup_dir = Path(BACKUP_DIR)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
    
    def create_backup(self, backup_name: Optional[str] = None) -> str:
        """
        Create a database backup.
        Returns the path to the backup file.
        """
        from modules.database import DB_TYPE, SQLITE_PATH, get_database_info
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = backup_name or f"backup_{timestamp}"
        
        db_info = get_database_info()
        
        if DB_TYPE == "sqlite":
            return self._backup_sqlite(backup_name)
        elif DB_TYPE == "postgresql":
            return self._backup_postgresql(backup_name)
        else:
            raise ValueError(f"Unsupported database type: {DB_TYPE}")
    
    def _backup_sqlite(self, backup_name: str) -> str:
        """Backup SQLite database."""
        from modules.database import SQLITE_PATH
        
        source_path = Path(SQLITE_PATH)
        if not source_path.exists():
            raise FileNotFoundError(f"Database file not found: {source_path}")
        
        backup_path = self.backup_dir / f"{backup_name}.db.gz"
        
        # Create compressed backup
        with open(source_path, 'rb') as src:
            with gzip.open(backup_path, 'wb') as dst:
                shutil.copyfileobj(src, dst)
        
        # Create metadata file
        metadata = {
            "backup_name": backup_name,
            "timestamp": datetime.now().isoformat(),
            "database_type": "sqlite",
            "source_path": str(source_path),
            "compressed": True
        }
        
        metadata_path = self.backup_dir / f"{backup_name}.json"
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        return str(backup_path)
    
    def _backup_postgresql(self, backup_name: str) -> str:
        """Backup PostgreSQL database using pg_dump."""
        import subprocess
        from modules.database import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
        
        backup_path = self.backup_dir / f"{backup_name}.sql.gz"
        
        # Set environment variable for password
        env = os.environ.copy()
        env['PGPASSWORD'] = DB_PASSWORD
        
        # Run pg_dump
        cmd = [
            'pg_dump',
            '-h', DB_HOST,
            '-p', str(DB_PORT),
            '-U', DB_USER,
            '-d', DB_NAME,
            '--verbose',
            '--no-owner',
            '--no-acl'
        ]
        
        with gzip.open(backup_path, 'wb') as f:
            result = subprocess.run(cmd, stdout=f, env=env, capture_output=True)
        
        if result.returncode != 0:
            raise RuntimeError(f"pg_dump failed: {result.stderr.decode()}")
        
        # Create metadata file
        metadata = {
            "backup_name": backup_name,
            "timestamp": datetime.now().isoformat(),
            "database_type": "postgresql",
            "host": DB_HOST,
            "database": DB_NAME,
            "compressed": True
        }
        
        metadata_path = self.backup_dir / f"{backup_name}.json"
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        return str(backup_path)
    
    def restore_backup(self, backup_path: str) -> bool:
        """
        Restore database from backup.
        Returns True if successful.
        """
        backup_path = Path(backup_path)
        
        if not backup_path.exists():
            raise FileNotFoundError(f"Backup file not found: {backup_path}")
        
        # Load metadata
        metadata_path = backup_path.with_suffix('.json')
        if metadata_path.exists():
            with open(metadata_path) as f:
                metadata = json.load(f)
            db_type = metadata.get('database_type', 'sqlite')
        else:
            # Infer from file extension
            db_type = 'postgresql' if backup_path.suffix == '.gz' and '.sql' in backup_path.name else 'sqlite'
        
        if db_type == "sqlite":
            return self._restore_sqlite(backup_path)
        elif db_type == "postgresql":
            return self._restore_postgresql(backup_path)
        else:
            raise ValueError(f"Unsupported database type: {db_type}")
    
    def _restore_sqlite(self, backup_path: Path) -> bool:
        """Restore SQLite database from backup."""
        from modules.database import SQLITE_PATH
        
        target_path = Path(SQLITE_PATH)
        
        # Create target directory if needed
        target_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Decompress and restore
        with gzip.open(backup_path, 'rb') as src:
            with open(target_path, 'wb') as dst:
                shutil.copyfileobj(src, dst)
        
        return True
    
    def _restore_postgresql(self, backup_path: Path) -> bool:
        """Restore PostgreSQL database from backup."""
        import subprocess
        from modules.database import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
        
        env = os.environ.copy()
        env['PGPASSWORD'] = DB_PASSWORD
        
        cmd = [
            'psql',
            '-h', DB_HOST,
            '-p', str(DB_PORT),
            '-U', DB_USER,
            '-d', DB_NAME,
            '--verbose'
        ]
        
        with gzip.open(backup_path, 'rb') as f:
            result = subprocess.run(cmd, stdin=f, env=env, capture_output=True)
        
        return result.returncode == 0
    
    def list_backups(self) -> List[dict]:
        """List all available backups with metadata."""
        backups = []
        
        for metadata_file in self.backup_dir.glob("*.json"):
            try:
                with open(metadata_file) as f:
                    metadata = json.load(f)
                
                # Check if backup file exists
                backup_file = metadata_file.with_suffix('')
                if backup_file.suffix == '.json':
                    # Try to find the actual backup file
                    for ext in ['.db.gz', '.sql.gz']:
                        if metadata_file.with_suffix('').with_suffix(ext).exists():
                            backup_file = metadata_file.with_suffix('').with_suffix(ext)
                            break
                
                metadata['file_exists'] = backup_file.exists()
                metadata['file_size'] = backup_file.stat().st_size if backup_file.exists() else 0
                metadata['backup_file'] = str(backup_file)
                backups.append(metadata)
            except Exception:
                continue
        
        # Sort by timestamp (newest first)
        backups.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
        return backups
    
    def cleanup_old_backups(self):
        """Remove backups older than retention period."""
        cutoff_date = datetime.now() - timedelta(days=BACKUP_RETENTION_DAYS)
        removed_count = 0
        
        for metadata_file in self.backup_dir.glob("*.json"):
            try:
                with open(metadata_file) as f:
                    metadata = json.load(f)
                
                backup_date = datetime.fromisoformat(metadata['timestamp'])
                if backup_date < cutoff_date:
                    # Remove backup file
                    backup_file = Path(metadata.get('backup_file', ''))
                    if backup_file.exists():
                        backup_file.unlink()
                    # Remove metadata file
                    metadata_file.unlink()
                    removed_count += 1
            except Exception:
                continue
        
        return removed_count
    
    def get_backup_stats(self) -> dict:
        """Get backup statistics."""
        backups = self.list_backups()
        total_size = sum(b.get('file_size', 0) for b in backups)
        
        return {
            "total_backups": len(backups),
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "retention_days": BACKUP_RETENTION_DAYS,
            "auto_backup_enabled": AUTO_BACKUP_ENABLED,
            "latest_backup": backups[0] if backups else None
        }


class AutoBackupScheduler:
    """Handles automatic backup scheduling."""
    
    def __init__(self):
        self.backup_manager = BackupManager()
        self.running = False
        self.thread = None
    
    def start(self):
        """Start automatic backup scheduler."""
        if not AUTO_BACKUP_ENABLED:
            print("Auto backup is disabled")
            return
        
        if self.running:
            return
        
        self.running = True
        
        # Schedule daily backup
        schedule.every().day.at(AUTO_BACKUP_SCHEDULE).do(self._run_backup)
        
        # Run scheduler in background thread
        self.thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self.thread.start()
        
        print(f"✅ Auto backup scheduled for {AUTO_BACKUP_SCHEDULE} daily")
    
    def stop(self):
        """Stop automatic backup scheduler."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
    
    def _scheduler_loop(self):
        """Background scheduler loop."""
        while self.running:
            schedule.run_pending()
            threading.Event().wait(60)  # Check every minute
    
    def _run_backup(self):
        """Execute scheduled backup."""
        try:
            backup_path = self.backup_manager.create_backup()
            print(f"✅ Auto backup created: {backup_path}")
            
            # Cleanup old backups
            removed = self.backup_manager.cleanup_old_backups()
            if removed > 0:
                print(f"🗑️ Cleaned up {removed} old backups")
        except Exception as e:
            print(f"❌ Auto backup failed: {e}")


# Global instances
backup_manager = BackupManager()
auto_scheduler = AutoBackupScheduler()

# Initialize auto backup if enabled
if AUTO_BACKUP_ENABLED:
    auto_scheduler.start()
