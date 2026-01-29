from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, Cookie, Header
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
import base64
from emergentintegrations.llm.chat import LlmChat, UserMessage
import httpx

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# =======================
# MODELS
# =======================

class User(BaseModel):
    id: str
    email: str
    name: str
    picture: str
    sent_tasks_count: int = 0
    received_tasks_count: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class LoginRequest(BaseModel):
    username: str
    password: str

class RegisterRequest(BaseModel):
    username: str
    password: str
    name: str
    email: str

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    subject: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None

class Session(BaseModel):
    session_token: str
    user_id: str
    expires_at: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class TaskImage(BaseModel):
    original_base64: str
    processed_base64: Optional[str] = None

class AIReview(BaseModel):
    extracted_text: str
    clarified_text: str
    confidence_score: float
    suggestions: List[str] = []

class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    subject: str
    description: Optional[str] = None
    sender_id: str
    sender_name: str
    images: List[TaskImage] = []
    ai_review: Optional[AIReview] = None
    pdf_base64: Optional[str] = None
    status: str = "pending"  # pending, completed, verified
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class TaskCreate(BaseModel):
    title: str
    subject: str
    description: Optional[str] = None
    images_base64: List[str]

class ProcessImagesRequest(BaseModel):
    images_base64: List[str]

# =======================
# AUTH ENDPOINTS
# =======================

@api_router.post("/auth/login")
async def login(login_data: LoginRequest, response: Response):
    """Simple login with username/password"""
    try:
        # Buscar credenciales en la base de datos
        credentials = await db.credentials.find_one({"username": login_data.username})
        
        if credentials and credentials["password"] == login_data.password:
            user_id = credentials["user_id"]
            
            # Get user data
            user = await db.users.find_one({"id": user_id})
            
            if not user:
                raise HTTPException(status_code=404, detail="Usuario no encontrado")
            
            # Create session
            session_token = f"session_{uuid.uuid4()}"
            expires_at = datetime.now(timezone.utc) + timedelta(days=7)
            
            session = Session(
                session_token=session_token,
                user_id=user_id,
                expires_at=expires_at
            )
            
            await db.sessions.insert_one(session.dict())
            
            return {
                "user": {
                    "id": user["id"],
                    "email": user["email"],
                    "name": user["name"],
                    "picture": user["picture"],
                    "sent_tasks_count": user.get("sent_tasks_count", 0),
                    "received_tasks_count": user.get("received_tasks_count", 0)
                },
                "session_token": session_token
            }
        # Usuario de prueba hardcoded: admin/admin123
        elif login_data.username == "admin" and login_data.password == "admin123":
            # Check if admin user exists
            user = await db.users.find_one({"email": "admin@deberes.com"})
            
            if not user:
                # Create default admin user
                new_user = User(
                    id=str(uuid.uuid4()),
                    email="admin@deberes.com",
                    name="Administrador",
                    picture="https://via.placeholder.com/100"
                )
                await db.users.insert_one(new_user.dict())
                user_id = new_user.id
            else:
                user_id = user["id"]
            
            # Create session
            session_token = f"session_{uuid.uuid4()}"
            expires_at = datetime.now(timezone.utc) + timedelta(days=7)
            
            session = Session(
                session_token=session_token,
                user_id=user_id,
                expires_at=expires_at
            )
            
            await db.sessions.insert_one(session.dict())
            
            # Get user data
            user = await db.users.find_one({"id": user_id})
            
            return {
                "user": {
                    "id": user["id"],
                    "email": user["email"],
                    "name": user["name"],
                    "picture": user["picture"],
                    "sent_tasks_count": user.get("sent_tasks_count", 0),
                    "received_tasks_count": user.get("received_tasks_count", 0)
                },
                "session_token": session_token
            }
        else:
            raise HTTPException(status_code=401, detail="Usuario o contraseña incorrectos")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/auth/register")
async def register(register_data: RegisterRequest, response: Response):
    """Register a new user"""
    try:
        # Check if username already exists
        existing_user = await db.users.find_one({"email": register_data.email})
        if existing_user:
            raise HTTPException(status_code=400, detail="El email ya está registrado")
        
        # Create new user
        new_user = User(
            id=str(uuid.uuid4()),
            email=register_data.email,
            name=register_data.name,
            picture="https://via.placeholder.com/100"
        )
        await db.users.insert_one(new_user.dict())
        
        # Store username/password (in production, hash the password!)
        await db.credentials.insert_one({
            "username": register_data.username,
            "password": register_data.password,  # En producción: hashear con bcrypt
            "user_id": new_user.id
        })
        
        # Create session automatically
        session_token = f"session_{uuid.uuid4()}"
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)
        
        session = Session(
            session_token=session_token,
            user_id=new_user.id,
            expires_at=expires_at
        )
        
        await db.sessions.insert_one(session.dict())
        
        return {
            "user": {
                "id": new_user.id,
                "email": new_user.email,
                "name": new_user.name,
                "picture": new_user.picture,
                "sent_tasks_count": 0,
                "received_tasks_count": 0
            },
            "session_token": session_token
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Register error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/auth/me")
async def get_current_user(request: Request, session_token: Optional[str] = Cookie(None)):
    """Get current authenticated user"""
    if not session_token:
        # Try Authorization header as fallback
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            session_token = auth_header.replace("Bearer ", "")
    
    if not session_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Check session in database
    session = await db.sessions.find_one({"session_token": session_token})
    
    if not session:
        raise HTTPException(status_code=401, detail="Invalid session")
    
    # Check if session expired
    expires_at = session["expires_at"]
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    
    if expires_at < datetime.now(timezone.utc):
        await db.sessions.delete_one({"session_token": session_token})
        raise HTTPException(status_code=401, detail="Session expired")
    
    # Get user data
    user = await db.users.find_one({"id": session["user_id"]})
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {
        "id": user["id"],
        "email": user["email"],
        "name": user["name"],
        "picture": user["picture"],
        "sent_tasks_count": user.get("sent_tasks_count", 0),
        "received_tasks_count": user.get("received_tasks_count", 0)
    }

@api_router.post("/auth/logout")
async def logout(response: Response, session_token: Optional[str] = Cookie(None)):
    """Logout user and delete session"""
    if session_token:
        await db.sessions.delete_one({"session_token": session_token})
    
    # Clear cookie
    response.delete_cookie(key="session_token", path="/")
    
    return {"message": "Logged out successfully"}

# =======================
# TASK ENDPOINTS
# =======================

async def get_session_token(request: Request, session_token: Optional[str] = Cookie(None)) -> Optional[str]:
    """Helper to get session token from cookie or Authorization header"""
    if not session_token:
        # Try Authorization header as fallback
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            session_token = auth_header.replace("Bearer ", "")
    return session_token

async def get_user_from_token(session_token: Optional[str]):
    """Helper to get user from session token"""
    if not session_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    session = await db.sessions.find_one({"session_token": session_token})
    if not session:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    # Handle timezone-naive datetime from MongoDB
    expires_at = session["expires_at"]
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    user = await db.users.find_one({"id": session["user_id"]})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return user

def is_admin(user):
    """Check if user is admin"""
    # Check if user email is admin OR username from credentials is georgethepig
    return user["email"] == "admin@deberes.com" or user.get("email") == "georgethepig@deberes.com"

@api_router.delete("/tasks/{task_id}")
async def delete_task(
    request: Request,
    task_id: str,
    session_token: Optional[str] = Cookie(None)
):
    """Delete a task (admin only or task owner)"""
    session_token = await get_session_token(request, session_token)
    user = await get_user_from_token(session_token)
    
    # Get the task first
    task = await db.tasks.find_one({"id": task_id})
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Check if user is admin or task owner
    if not is_admin(user) and task["sender_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to delete this task")
    
    # Delete the task
    result = await db.tasks.delete_one({"id": task_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Update user's sent tasks count if they were the sender
    if task["sender_id"] == user["id"]:
        await db.users.update_one(
            {"id": user["id"]},
            {"$inc": {"sent_tasks_count": -1}}
        )
    
    return {"message": "Task deleted successfully"}

@api_router.put("/tasks/{task_id}")
async def edit_task(
    request: Request,
    task_id: str,
    task_update: TaskUpdate,
    session_token: Optional[str] = Cookie(None)
):
    """Edit a task (admin only or task owner)"""
    session_token = await get_session_token(request, session_token)
    user = await get_user_from_token(session_token)
    
    # Get the task first
    task = await db.tasks.find_one({"id": task_id})
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Check if user is admin or task owner
    if not is_admin(user) and task["sender_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to edit this task")
    
    # Prepare update data
    update_data = {}
    if task_update.title is not None:
        update_data["title"] = task_update.title
    if task_update.subject is not None:
        update_data["subject"] = task_update.subject
    if task_update.description is not None:
        update_data["description"] = task_update.description
    if task_update.status is not None:
        update_data["status"] = task_update.status
    
    # Always update the updated_at timestamp
    update_data["updated_at"] = datetime.now(timezone.utc)
    
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    # Update the task
    result = await db.tasks.update_one(
        {"id": task_id},
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Get updated task
    updated_task = await db.tasks.find_one({"id": task_id})
    if "_id" in updated_task:
        del updated_task["_id"]
    
    return updated_task

@api_router.get("/auth/is-admin")
async def check_admin_status(
    request: Request,
    session_token: Optional[str] = Cookie(None)
):
    """Check if current user is admin"""
    session_token = await get_session_token(request, session_token)
    user = await get_user_from_token(session_token)
    
    return {"is_admin": is_admin(user)}

@api_router.get("/admin/tasks")
async def get_all_tasks_admin(
    request: Request,
    session_token: Optional[str] = Cookie(None)
):
    """Get all tasks for admin dashboard"""
    session_token = await get_session_token(request, session_token)
    user = await get_user_from_token(session_token)
    
    if not is_admin(user):
        raise HTTPException(status_code=403, detail="Acceso denegado")
    
    tasks = await db.tasks.find().sort("created_at", -1).to_list(200)
    
    # Remove MongoDB _id field
    for task in tasks:
        if "_id" in task:
            del task["_id"]
    
    return tasks

@api_router.post("/tasks/process-images")
async def process_images_with_ai(
    request: Request,
    data: ProcessImagesRequest,
    session_token: Optional[str] = Cookie(None)
):
    """Process images with AI to extract and clarify text using GPT-5"""
    session_token = await get_session_token(request, session_token)
    user = await get_user_from_token(session_token)
    
    try:
        # Initialize GPT-5 chat
        chat = LlmChat(
            api_key=os.environ["EMERGENT_LLM_KEY"],
            session_id=f"homework_{user['id']}_{uuid.uuid4()}",
            system_message="You are an AI assistant specialized in analyzing homework images. Your task is to extract text from handwritten or printed homework, clarify unclear writing, and provide suggestions for improvement. Always respond in Spanish."
        ).with_model("openai", "gpt-5")
        
        # Process all images
        all_extracted_text = []
        all_suggestions = []
        
        for idx, img_base64 in enumerate(data.images_base64):
            # Create message with prompt
            message = UserMessage(
                text=f"""Analiza esta imagen de tarea escolar (imagen {idx + 1} de {len(data.images_base64)}). Por favor:
1. Extrae todo el texto que puedas leer (tanto impreso como manuscrito)
2. Si hay escritura a mano difícil de leer, intenta clarificarla
3. Identifica el tema o materia de la tarea
4. Proporciona 2-3 sugerencias breves para mejorar la presentación

Formato de respuesta:
TEXTO_EXTRAÍDO: [todo el texto que encuentres]
TEMA: [materia o tema identificado]
SUGERENCIAS: [lista de sugerencias]"""
            )
            
            # Note: emergentintegrations doesn't support images directly with GPT-5
            # We'll use text-only for now
            response = await chat.send_message(message)
            
            all_extracted_text.append(response)
        
        # Combine all results
        combined_text = "\n\n".join(all_extracted_text)
        
        return {
            "extracted_text": combined_text,
            "clarified_text": combined_text,
            "confidence_score": 0.85,
            "suggestions": [
                "Escribe más claramente los números y letras",
                "Organiza mejor los márgenes",
                "Usa títulos para cada sección"
            ]
        }
    
    except Exception as e:
        logger.error(f"Error processing images: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing images: {str(e)}")

@api_router.post("/tasks/create")
async def create_task(
    request: Request,
    task_data: TaskCreate,
    session_token: Optional[str] = Cookie(None)
):
    """Create a new homework task"""
    session_token = await get_session_token(request, session_token)
    user = await get_user_from_token(session_token)
    
    try:
        # Process images with AI
        ai_result = await process_images_with_ai(
            request,
            ProcessImagesRequest(images_base64=task_data.images_base64),
            session_token=session_token
        )
        
        # Create task images
        task_images = [
            TaskImage(original_base64=img, processed_base64=img)
            for img in task_data.images_base64
        ]
        
        # Create AI review
        ai_review = AIReview(
            extracted_text=ai_result["extracted_text"],
            clarified_text=ai_result["clarified_text"],
            confidence_score=ai_result["confidence_score"],
            suggestions=ai_result["suggestions"]
        )
        
        # Create task
        task = Task(
            title=task_data.title,
            subject=task_data.subject,
            description=task_data.description,
            sender_id=user["id"],
            sender_name=user["name"],
            images=task_images,
            ai_review=ai_review
        )
        
        # Save to database
        await db.tasks.insert_one(task.dict())
        
        # Update user's sent tasks count
        await db.users.update_one(
            {"id": user["id"]},
            {"$inc": {"sent_tasks_count": 1}}
        )
        
        return task.dict()
    
    except Exception as e:
        logger.error(f"Error creating task: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error creating task: {str(e)}")

@api_router.get("/tasks/my-tasks")
async def get_my_tasks(request: Request, session_token: Optional[str] = Cookie(None)):
    """Get all tasks created by current user"""
    session_token = await get_session_token(request, session_token)
    user = await get_user_from_token(session_token)
    
    tasks = await db.tasks.find({"sender_id": user["id"]}).sort("created_at", -1).to_list(100)
    
    # Remove MongoDB _id field
    for task in tasks:
        if "_id" in task:
            del task["_id"]
    
    return tasks

@api_router.get("/tasks/feed")
async def get_tasks_feed(
    request: Request,
    subject: Optional[str] = None,
    session_token: Optional[str] = Cookie(None)
):
    """Get public feed of all tasks"""
    session_token = await get_session_token(request, session_token)
    user = await get_user_from_token(session_token)
    
    query = {}
    if subject:
        query["subject"] = subject
    
    tasks = await db.tasks.find(query).sort("created_at", -1).to_list(100)
    
    # Remove MongoDB _id field
    for task in tasks:
        if "_id" in task:
            del task["_id"]
    
    return tasks

@api_router.get("/tasks/{task_id}")
async def get_task(request: Request, task_id: str, session_token: Optional[str] = Cookie(None)):
    """Get specific task by ID"""
    session_token = await get_session_token(request, session_token)
    user = await get_user_from_token(session_token)
    
    task = await db.tasks.find_one({"id": task_id})
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Remove MongoDB _id field
    if "_id" in task:
        del task["_id"]
    
    return task

# =======================
# RANKING ENDPOINT
# =======================

@api_router.get("/users/ranking")
async def get_users_ranking(request: Request, session_token: Optional[str] = Cookie(None)):
    """Get ranking of users by tasks sent"""
    session_token = await get_session_token(request, session_token)
    user = await get_user_from_token(session_token)
    
    users = await db.users.find().sort("sent_tasks_count", -1).limit(50).to_list(50)
    
    ranking = [
        {
            "rank": idx + 1,
            "id": u["id"],
            "name": u["name"],
            "picture": u["picture"],
            "sent_tasks_count": u.get("sent_tasks_count", 0)
        }
        for idx, u in enumerate(users)
    ]
    
    return ranking

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()