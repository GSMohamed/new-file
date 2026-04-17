import pandas as pd
import threading
import time
import uuid
from typing import Dict, Any, List, Optional
import datetime

class BackgroundTrainer:
    """
    Manages the background training queue and task lifecycle.
    Implements Task Queue, Progress Tracking, and Shadow Learning.
    """
    def __init__(self, semantic_layer):
        self.semantic = semantic_layer
        self.tasks: Dict[str, Dict[str, Any]] = {}  # task_id -> task_info
        self.lock = threading.Lock()
        self._cleanup_thread = threading.Thread(target=self._auto_cleanup, daemon=True)
        self._cleanup_thread.start()

    def start_training(self, df: pd.DataFrame, ai_config, name: str, is_manual: bool = False) -> str:
        """Starts a background training task."""
        task_id = str(uuid.uuid4())
        
        with self.lock:
            self.tasks[task_id] = {
                "id": task_id,
                "name": name,
                "status": "Running",
                "progress": 0,
                "start_time": datetime.datetime.now(),
                "is_manual": is_manual,
                "items_processed": 0,
                "total_items": len(df.columns),
                "new_discoveries": 0
            }

        # Start thread
        thread = threading.Thread(
            target=self._training_worker, 
            args=(task_id, df, ai_config),
            daemon=True
        )
        thread.start()
        
        return task_id

    def _training_worker(self, task_id: str, df: pd.DataFrame, ai_config):
        """Worker thread for performing the actual training."""
        try:
            # Generate fingerprint for the task
            fingerprint = self.semantic.mapper.generate_fingerprint(df) if hasattr(self.semantic.mapper, 'generate_fingerprint') else str(len(df))
            
            # 1. Chunked Analysis (Shadow Learning)
            # Increased chunk size to 20 for faster processing
            cols = df.columns.tolist()
            chunk_size = 20
            
            for i in range(0, len(cols), chunk_size):
                chunk_cols = cols[i:i + chunk_size]
                
                # Mock update: Increment progress
                with self.lock:
                    if task_id not in self.tasks: return
                    self.tasks[task_id]["status"] = f"Analyzing {i+1}-{min(i+chunk_size, len(cols))} of {len(cols)} columns..."
                
                # Perform AI Inference for this chunk
                # We modify semantic layer to accept a subset of columns if needed, 
                # but for now we'll use the existing method which filters for unknown cols anyway
                results = self.semantic.ai_inference_classification(
                    df[chunk_cols], 
                    ai_config, 
                    fingerprint=f"{fingerprint}_chunk_{i}"
                )
                
                # Update progress
                with self.lock:
                    if task_id not in self.tasks: return
                    self.tasks[task_id]["items_processed"] += len(chunk_cols)
                    self.tasks[task_id]["progress"] = int((self.tasks[task_id]["items_processed"] / self.tasks[task_id]["total_items"]) * 100)
                    if isinstance(results, list):
                        self.tasks[task_id]["new_discoveries"] += len(results)
                
                # Brief sleep to breathe between chunks
                time.sleep(0.5)

            with self.lock:
                if task_id in self.tasks:
                    self.tasks[task_id]["status"] = "Completed"
                    self.tasks[task_id]["progress"] = 100
                    self.tasks[task_id]["end_time"] = datetime.datetime.now()

        except Exception as e:
            with self.lock:
                if task_id in self.tasks:
                    self.tasks[task_id]["status"] = f"Failed: {str(e)}"

    def get_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        with self.lock:
            return self.tasks.get(task_id)

    def get_all_tasks(self) -> List[Dict[str, Any]]:
        with self.lock:
            return list(self.tasks.values())

    def _auto_cleanup(self):
        """Periodically removes very old completed/failed tasks."""
        while True:
            time.sleep(3600) # Every hour
            now = datetime.datetime.now()
            with self.lock:
                to_delete = []
                for tid, tinfo in self.tasks.items():
                    if tinfo["status"] in ["Completed", "Failed"]:
                        end_time = tinfo.get("end_time", tinfo["start_time"])
                        if (now - end_time).total_seconds() > 86400: # 24 hours
                            to_delete.append(tid)
                for tid in to_delete:
                    del self.tasks[tid]

class ModerationEngine:
    """
    Handles grouping and summarizing user-suggested patterns for Admin approval.
    """
    def __init__(self, semantic_layer):
        self.semantic = semantic_layer

    def get_pending_moderation(self) -> Dict[str, Any]:
        """Groups suggestions from user_suggestions."""
        kb = self.semantic.knowledge_base
        suggestions = kb.get("user_suggestions", {})
        conflicts = kb.get("conflicts", {})
        
        return {
            "suggestions": suggestions,
            "conflicts": conflicts,
            "count": len(suggestions) + len(conflicts)
        }

    def approve_all(self):
        """Batch approval utility."""
        pending = self.get_pending_moderation()
        for col, data in pending["suggestions"].items():
            val = data.get('type') if isinstance(data, dict) else data
            is_metric = data.get('is_metric', True) if isinstance(data, dict) else True
            self.semantic.learn_from_feedback(col, val, persona="Admin", is_metric=is_metric)
        
        # Clear suggestions after approval
        self.semantic.knowledge_base["user_suggestions"] = {}
        self.semantic._save_knowledge()
