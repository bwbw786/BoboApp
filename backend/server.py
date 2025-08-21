from fastapi import FastAPI, APIRouter, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import subprocess
import sys
import tempfile
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime
import asyncio
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="Raython+ API", description="Python IDE with AI capabilities")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# LLM Configuration
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY')

# Define Models
class File(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    content: str
    language: str = "python"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class FileCreate(BaseModel):
    name: str
    content: str = ""
    language: str = "python"

class FileUpdate(BaseModel):
    name: Optional[str] = None
    content: Optional[str] = None
    language: Optional[str] = None

class TranslationRequest(BaseModel):
    text: str
    source_language: str  # "human" or programming language
    target_language: str  # "human" or programming language
    human_language: str = "ar"  # Arabic by default

class CodeExecutionRequest(BaseModel):
    code: str
    language: str = "python"

class FilesMergeRequest(BaseModel):
    file_ids: List[str]
    output_filename: str

# Language configurations
HUMAN_LANGUAGES = [
    "ar", "en", "fr", "es", "de", "it", "pt", "ru", "ja", "ko", 
    "zh", "hi", "tr", "nl", "sv", "da", "no", "fi", "pl", "cs",
    "sk", "hu", "ro", "bg", "hr", "sl", "et", "lv", "lt", "mt"
]

PROGRAMMING_LANGUAGES = [
    "python", "javascript", "java", "cpp", "c", "csharp", "go", 
    "rust", "php", "ruby", "swift", "kotlin", "typescript", "r", "scala"
]

# Initialize LLM Chat
def get_llm_chat(system_message: str) -> LlmChat:
    return LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id=str(uuid.uuid4()),
        system_message=system_message
    ).with_model("openai", "gpt-4o-mini")

# Routes
@api_router.get("/")
async def root():
    return {"message": "Raython+ API is running", "version": "1.0.0"}

@api_router.get("/languages")
async def get_languages():
    return {
        "human_languages": HUMAN_LANGUAGES,
        "programming_languages": PROGRAMMING_LANGUAGES
    }

# File Management Routes
@api_router.post("/files", response_model=File)
async def create_file(file_data: FileCreate):
    file_obj = File(**file_data.dict())
    await db.files.insert_one(file_obj.dict())
    return file_obj

@api_router.get("/files", response_model=List[File])
async def get_files():
    files = await db.files.find().to_list(1000)
    return [File(**file) for file in files]

@api_router.get("/files/{file_id}", response_model=File)
async def get_file(file_id: str):
    file = await db.files.find_one({"id": file_id})
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    return File(**file)

@api_router.put("/files/{file_id}", response_model=File)
async def update_file(file_id: str, file_update: FileUpdate):
    file = await db.files.find_one({"id": file_id})
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    update_data = file_update.dict(exclude_unset=True)
    update_data["updated_at"] = datetime.utcnow()
    
    await db.files.update_one({"id": file_id}, {"$set": update_data})
    updated_file = await db.files.find_one({"id": file_id})
    return File(**updated_file)

@api_router.delete("/files/{file_id}")
async def delete_file(file_id: str):
    result = await db.files.delete_one({"id": file_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="File not found")
    return {"message": "File deleted successfully"}

# File Merge Route
@api_router.post("/files/merge")
async def merge_files(merge_request: FilesMergeRequest):
    files = []
    for file_id in merge_request.file_ids:
        file = await db.files.find_one({"id": file_id})
        if file:
            files.append(File(**file))
    
    if not files:
        raise HTTPException(status_code=404, detail="No files found to merge")
    
    merged_content = ""
    for file in files:
        merged_content += f"# File: {file.name}\n{file.content}\n\n"
    
    merged_file = File(
        name=merge_request.output_filename,
        content=merged_content,
        language=files[0].language
    )
    
    await db.files.insert_one(merged_file.dict())
    return merged_file

# Translation Route (Human <-> Programming Language)
@api_router.post("/translate")
async def translate_text(request: TranslationRequest):
    try:
        if request.source_language == "human":
            # Human to Code
            system_message = f"""You are a coding assistant that converts human language descriptions into {request.target_language} code.
            The user speaks {request.human_language}. Convert their description into clean, working {request.target_language} code.
            Only return the code, no explanations."""
            
        else:
            # Code to Human
            system_message = f"""You are a coding assistant that explains {request.source_language} code in {request.human_language}.
            Explain what the code does in simple {request.human_language} language that anyone can understand."""
        
        chat = get_llm_chat(system_message)
        user_message = UserMessage(text=request.text)
        response = await chat.send_message(user_message)
        
        return {"translated_text": response}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Translation error: {str(e)}")

# Code Execution Route
@api_router.post("/execute")
async def execute_code(request: CodeExecutionRequest):
    try:
        if request.language != "python":
            raise HTTPException(status_code=400, detail="Currently only Python execution is supported")
        
        # Clean code from markdown formatting
        clean_code = request.code
        if clean_code.startswith("```python"):
            clean_code = clean_code.replace("```python", "").replace("```", "").strip()
        elif clean_code.startswith("```"):
            clean_code = clean_code.replace("```", "").strip()
        
        # Validate code for security (basic checks)
        dangerous_imports = ['os', 'subprocess', 'sys', 'shutil', 'socket', 'urllib', 'requests']
        for dangerous in dangerous_imports:
            if f"import {dangerous}" in clean_code or f"from {dangerous}" in clean_code:
                return {
                    "success": False,
                    "output": "",
                    "error": f"Security Error: Import '{dangerous}' is not allowed for safety reasons."
                }
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as temp_file:
            temp_file.write(request.code)
            temp_file_path = temp_file.name
        
        try:
            # Execute Python code with timeout
            process = await asyncio.create_subprocess_exec(
                sys.executable, temp_file_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=10.0)
            
            output = stdout.decode('utf-8') if stdout else ""
            error = stderr.decode('utf-8') if stderr else ""
            
            return {
                "success": process.returncode == 0,
                "output": output,
                "error": error,
                "return_code": process.returncode
            }
            
        except asyncio.TimeoutError:
            return {
                "success": False,
                "output": "",
                "error": "Code execution timed out (10 seconds limit)"
            }
        finally:
            # Clean up temporary file
            os.unlink(temp_file_path)
            
    except Exception as e:
        return {
            "success": False,
            "output": "",
            "error": f"Execution error: {str(e)}"
        }

# Syntax Validation Route
@api_router.post("/validate")
async def validate_syntax(request: CodeExecutionRequest):
    try:
        if request.language == "python":
            try:
                compile(request.code, '<string>', 'exec')
                return {"valid": True, "errors": []}
            except SyntaxError as e:
                return {
                    "valid": False,
                    "errors": [{
                        "line": e.lineno,
                        "message": str(e),
                        "type": "syntax_error"
                    }]
                }
        else:
            return {"valid": True, "errors": [], "message": "Validation not available for this language"}
            
    except Exception as e:
        return {"valid": False, "errors": [{"message": str(e), "type": "validation_error"}]}

# Settings Routes
@api_router.get("/settings")
async def get_settings():
    return {
        "supported_languages": {
            "human": HUMAN_LANGUAGES,
            "programming": PROGRAMMING_LANGUAGES
        },
        "features": {
            "code_execution": True,
            "translation": True,
            "file_merge": True,
            "syntax_highlighting": True,
            "cloud_storage": True
        },
        "team_info": {
            "instagram": "https://www.instagram.com/thunderclaw40?igsh=NDV5cWoybWdtOWY5",
            "app_name": "رايثون+",
            "version": "1.0.0"
        }
    }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)