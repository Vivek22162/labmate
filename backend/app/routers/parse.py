from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Upload
from ..schemas import ParseResponse, Task
from ..services.parser_service import parser_service
from ..middleware.beta_key import verify_beta_key
import logging

# Set up logging for debugging
logger = logging.getLogger(__name__)

router = APIRouter(dependencies=[Depends(verify_beta_key)])


@router.get("/parse/{file_id}", response_model=ParseResponse)
async def parse_file(
    file_id: int = Path(..., description="ID of the uploaded file"),
    db: Session = Depends(get_db)
):
    """
    Parse uploaded file and extract code blocks and tasks.
    FIXED: Ensured response always includes tasks array, even if empty.
    Added comprehensive debugging and error handling.
    """
    logger.debug(f"Parse request received for file_id: {file_id}")
    
    # Get upload record
    upload = db.query(Upload).filter(Upload.id == file_id).first()
    if not upload:
        logger.warning(f"Parse failed: File not found with id={file_id}")
        raise HTTPException(status_code=404, detail="File not found")
    
    logger.debug(f"Found upload: id={upload.id}, file_path={upload.file_path}, file_type={upload.file_type}")
    
    try:
        # Parse the file
        logger.debug(f"Calling parser_service.parse_file for {upload.file_path}")
        tasks_data = await parser_service.parse_file(upload.file_path, upload.file_type)
        logger.debug(f"Parser returned {len(tasks_data) if tasks_data else 0} tasks")
        
        # FIXED: Ensure tasks_data is always a list
        if not isinstance(tasks_data, list):
            logger.warning(f"Parser returned non-list data: {type(tasks_data)}, converting to list")
            tasks_data = []
        
        # Convert to Task objects
        tasks = []
        for idx, task_data in enumerate(tasks_data):
            try:
                # FIXED: Validate task_data structure before creating Task
                if not isinstance(task_data, dict):
                    logger.warning(f"Task data at index {idx} is not a dict: {type(task_data)}, skipping")
                    continue
                
                # Ensure all required fields exist with defaults
                task = Task(
                    id=task_data.get("id", idx + 1),  # Use index+1 as fallback ID
                    question_text=task_data.get("question_text", ""),
                    code_snippet=task_data.get("code_snippet", ""),
                    requires_screenshot=task_data.get("requires_screenshot", False)
                )
                tasks.append(task)
                logger.debug(f"Created task {task.id}: question_text length={len(task.question_text)}, code_snippet length={len(task.code_snippet)}")
            except Exception as task_error:
                logger.error(f"Error creating task from data at index {idx}: {task_error}", exc_info=True)
                # Continue processing other tasks instead of failing completely
                continue
        
        # FIXED: Always return ParseResponse with tasks array (even if empty)
        logger.info(f"Parse completed: {len(tasks)} tasks extracted from file_id={file_id}")
        response = ParseResponse(tasks=tasks)
        logger.debug(f"Returning ParseResponse with {len(response.tasks)} tasks")
        return response
        
    except HTTPException:
        # Re-raise HTTPExceptions as-is
        raise
    except FileNotFoundError as e:
        logger.error(f"Parse failed: File not found on disk - {upload.file_path}: {e}")
        raise HTTPException(status_code=404, detail=f"File not found on disk: {str(e)}")
    except Exception as e:
        logger.error(f"Parse failed for file_id={file_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Parsing failed: {str(e)}")
