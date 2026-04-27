import json
from pathlib import Path
from typing import Dict, Any
from schemas.training import ManifestValidation

def validate_manifest(file_path: str) -> ManifestValidation:
    """
    Validate a NeMo training manifest file.
    
    A valid NeMo ASR manifest contains JSON lines with required fields:
    - audio_filepath: path to audio file
    - duration: duration in seconds (float)
    - text: transcription text
    
    Returns validation result with sample count and total duration.
    """
    try:
        path = Path(file_path)
        
        if not path.exists():
            return ManifestValidation(
                valid=False,
                error=f"File does not exist: {file_path}"
            )
        
        if not path.is_file():
            return ManifestValidation(
                valid=False,
                error=f"Path is not a file: {file_path}"
            )
        
        sample_count = 0
        total_duration = 0.0
        
        with open(path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                
                try:
                    # Parse JSON line
                    data = json.loads(line)
                    
                    # Check required fields
                    if not isinstance(data, dict):
                        return ManifestValidation(
                            valid=False,
                            error=f"Line {line_num}: Expected JSON object, got {type(data).__name__}"
                        )
                    
                    # Check audio_filepath
                    if 'audio_filepath' not in data:
                        return ManifestValidation(
                            valid=False,
                            error=f"Line {line_num}: Missing required field 'audio_filepath'"
                        )
                    
                    # Check duration
                    if 'duration' not in data:
                        return ManifestValidation(
                            valid=False,
                            error=f"Line {line_num}: Missing required field 'duration'"
                        )
                    
                    try:
                        duration = float(data['duration'])
                        if duration <= 0:
                            return ManifestValidation(
                                valid=False,
                                error=f"Line {line_num}: Duration must be positive, got {duration}"
                            )
                        total_duration += duration
                    except (ValueError, TypeError):
                        return ManifestValidation(
                            valid=False,
                            error=f"Line {line_num}: Invalid duration value: {data['duration']}"
                        )
                    
                    # Check text
                    if 'text' not in data:
                        return ManifestValidation(
                            valid=False,
                            error=f"Line {line_num}: Missing required field 'text'"
                        )
                    
                    if not isinstance(data['text'], str):
                        return ManifestValidation(
                            valid=False,
                            error=f"Line {line_num}: Text must be a string, got {type(data['text']).__name__}"
                        )
                    
                    sample_count += 1
                    
                    # Stop validation after first 5 lines for performance
                    # but continue counting for sample_count and duration
                    
                except json.JSONDecodeError as e:
                    return ManifestValidation(
                        valid=False,
                        error=f"Line {line_num}: Invalid JSON - {str(e)}"
                    )
        
        if sample_count == 0:
            return ManifestValidation(
                valid=False,
                error="File is empty or contains no valid samples"
            )
        
        return ManifestValidation(
            valid=True,
            sample_count=sample_count,
            sample_duration_total_hours=total_duration / 3600.0
        )
        
    except Exception as e:
        return ManifestValidation(
            valid=False,
            error=f"Failed to read file: {str(e)}"
        )