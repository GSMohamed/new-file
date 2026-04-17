"""
Background Jobs Module (Celery)
Handles asynchronous task processing for heavy operations
"""
import os
from celery import Celery
from celery.signals import task_prerun, task_postrun, task_failure
from datetime import datetime

# Celery configuration from environment
REDIS_URL = os.environ.get(
    "DDE_CELERY_BROKER_URL",
    f"redis://{os.environ.get('DDE_REDIS_HOST', 'localhost')}:{os.environ.get('DDE_REDIS_PORT', '6379')}/1"
)

# Initialize Celery app
celery_app = Celery(
    'dde_tasks',
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=['modules.background_jobs']
)

# Celery configuration
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour max
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

# Task monitoring
class TaskMonitor:
    """Monitor Celery task execution."""
    
    def __init__(self):
        self.active_tasks = {}
        self.task_history = []
    
    def on_task_start(self, task_id, task_name):
        """Record task start."""
        self.active_tasks[task_id] = {
            "task_name": task_name,
            "start_time": datetime.now(),
            "status": "running"
        }
    
    def on_task_complete(self, task_id, result=None):
        """Record task completion."""
        if task_id in self.active_tasks:
            task_info = self.active_tasks.pop(task_id)
            task_info.update({
                "end_time": datetime.now(),
                "status": "completed",
                "result": result
            })
            self.task_history.append(task_info)
    
    def on_task_error(self, task_id, exception):
        """Record task failure."""
        if task_id in self.active_tasks:
            task_info = self.active_tasks.pop(task_id)
            task_info.update({
                "end_time": datetime.now(),
                "status": "failed",
                "error": str(exception)
            })
            self.task_history.append(task_info)
    
    def get_stats(self):
        """Get task execution statistics."""
        return {
            "active_tasks": len(self.active_tasks),
            "total_completed": len([t for t in self.task_history if t["status"] == "completed"]),
            "total_failed": len([t for t in self.task_history if t["status"] == "failed"]),
            "current_tasks": list(self.active_tasks.values())
        }

task_monitor = TaskMonitor()

# Celery signal handlers
@task_prerun.connect
def task_started_handler(task_id, task, args, kwargs, **extras):
    task_monitor.on_task_start(task_id, task.name)

@task_postrun.connect
def task_completed_handler(task_id, task, args, kwargs, retval, state, **extras):
    if state == "SUCCESS":
        task_monitor.on_task_complete(task_id, retval)
    elif state == "FAILURE":
        task_monitor.on_task_error(task_id, retval)

@task_failure.connect
def task_failed_handler(task_id, exception, args, kwargs, traceback, einfo, **extras):
    task_monitor.on_task_error(task_id, exception)


# Background Task Definitions
@celery_app.task(bind=True, max_retries=3)
def process_large_dataset(self, dataset_id: str, file_path: str, options: dict):
    """
    Process large dataset in background.
    
    Args:
        dataset_id: Unique identifier for the dataset
        file_path: Path to the dataset file
        options: Processing options (cleaning mode, etc.)
    """
    try:
        from modules.cleaner import DataCleaner
        import pandas as pd
        
        # Update task state
        self.update_state(state='PROGRESS', meta={'progress': 10, 'status': 'Loading data...'})
        
        # Load data
        df = pd.read_csv(file_path) if file_path.endswith('.csv') else pd.read_excel(file_path)
        
        # Update progress
        self.update_state(state='PROGRESS', meta={'progress': 30, 'status': 'Cleaning data...'})
        
        # Process with DataCleaner
        cleaner = DataCleaner()
        cleaned_df = cleaner.full_pipeline(
            df,
            mode=options.get('mode', 'standard'),
            impute_strategy=options.get('impute_strategy', 'mean'),
            advanced_options=options.get('advanced_options', {}),
            lang=options.get('lang', 'en')
        )
        
        # Update progress
        self.update_state(state='PROGRESS', meta={'progress': 80, 'status': 'Saving results...'})
        
        # Save cleaned data
        output_path = f"data/processed/{dataset_id}_cleaned.csv"
        cleaned_df.to_csv(output_path, index=False)
        
        # Complete
        self.update_state(state='SUCCESS', meta={
            'progress': 100,
            'status': 'Complete',
            'rows_processed': len(cleaned_df),
            'columns_processed': len(cleaned_df.columns),
            'output_path': output_path
        })
        
        return {
            'dataset_id': dataset_id,
            'rows_processed': len(cleaned_df),
            'columns_processed': len(cleaned_df.columns),
            'output_path': output_path
        }
        
    except Exception as exc:
        # Retry on failure
        self.retry(countdown=60, exc=exc)


@celery_app.task(bind=True, max_retries=2)
def generate_report(self, report_type: str, parameters: dict, user_id: str):
    """
    Generate report in background.
    
    Args:
        report_type: Type of report (dashboard, forecast, analysis)
        parameters: Report parameters
        user_id: User requesting the report
    """
    try:
        from modules.pdf_export import generate_pdf_report
        
        self.update_state(state='PROGRESS', meta={'progress': 20, 'status': 'Gathering data...'})
        
        # Generate report based on type
        if report_type == 'dashboard':
            result = generate_pdf_report('dashboard', parameters)
        elif report_type == 'forecast':
            from modules.forecasting import generate_forecast_report
            result = generate_forecast_report(parameters)
        else:
            result = generate_pdf_report('analysis', parameters)
        
        self.update_state(state='SUCCESS', meta={
            'progress': 100,
            'status': 'Report generated',
            'report_path': result.get('path'),
            'pages': result.get('pages', 0)
        })
        
        return result
        
    except Exception as exc:
        self.retry(countdown=30, exc=exc)


@celery_app.task
def cleanup_temp_files():
    """Periodic task to clean up temporary files."""
    import shutil
    from pathlib import Path
    
    temp_dirs = ['temp_downloads', 'data/temp']
    cleaned = 0
    
    for dir_path in temp_dirs:
        path = Path(dir_path)
        if path.exists():
            for file in path.glob('*'):
                try:
                    if file.is_file():
                        file.unlink()
                        cleaned += 1
                    elif file.is_dir():
                        shutil.rmtree(file)
                        cleaned += 1
                except Exception:
                    pass
    
    return {'cleaned_items': cleaned}


@celery_app.task
def send_notification(user_id: str, notification_type: str, message: str):
    """Send notification to user."""
    # This would integrate with email/Slack/etc in production
    return {
        'user_id': user_id,
        'type': notification_type,
        'sent': True,
        'timestamp': datetime.now().isoformat()
    }


# Scheduled tasks
celery_app.conf.beat_schedule = {
    'cleanup-temp-files': {
        'task': 'modules.background_jobs.cleanup_temp_files',
        'schedule': 3600.0,  # Every hour
    },
    'backup-database': {
        'task': 'modules.backup.backup_manager.create_backup',
        'schedule': 86400.0,  # Daily
    },
}


def get_task_status(task_id: str) -> dict:
    """Get the status of a background task."""
    result = celery_app.AsyncResult(task_id)
    
    return {
        'task_id': task_id,
        'status': result.status,
        'result': result.result if result.ready() else None,
        'traceback': result.traceback if result.failed() else None
    }


def revoke_task(task_id: str, terminate: bool = False):
    """Revoke/cancel a running task."""
    celery_app.control.revoke(task_id, terminate=terminate)
    return {'task_id': task_id, 'revoked': True}
