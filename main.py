from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from services.assistant import ask
from core.database import execute_sql_query, get_database_schema
from fastapi.middleware.cors import CORSMiddleware
from core.sqlLite import init_db, get_db
from security.authentification import get_password_hash, verify_password, create_access_token, get_current_user
from models.models import User, Connection, Database, CreateConnection
from typing import Optional
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import JSONResponse


init_db()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],  
    allow_headers=["*"],
)

class QuestionRequest(BaseModel):
    question: str
    connection_id: int
    database_id: int
    type: str = 'text'

@app.post("/ask")
async def ask_question(
    request: QuestionRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
    ):
    try:

        connection = db.query(Connection).filter(Connection.id == request.connection_id, Connection.user_id == current_user.id).first()

        if not connection:
            raise HTTPException(status_code=404, detail="Connection not found or unauthorized")
        
        database = db.query(Database).filter(Database.id == request.database_id, Database.connection_id == connection.id).first()
        
        data = {
            "host": connection.host,
            "trusted_connection": connection.trusted_connection,
            "name": connection.name,
            "trust_Server_certificate": connection.trust_server_certificate,
            "database_name": database.name
        }

        createConnection = CreateConnection(**data)

        if(request.type == 'sql') :
           return {"sql_query":"","answer": execute_sql_query(request.question, createConnection)}

        response = ask(request.question, createConnection)
        return {"sql_query": response.get("sql_query"), "answer": response.get("answer")}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/register")
async def register_user(username: str, email: str, password: str, db: Session = Depends(get_db)):
    hashed_password = get_password_hash(password)
    new_user = User(username=username, email=email, hashed_password=hashed_password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "User created"}

@app.post("/login")
async def login_user(from_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == from_data.username).first()

    if not user or not verify_password(from_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    access_token = create_access_token(data={"sub": user.username})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": "Admin"
        }
    }

class ConnectionCreate(BaseModel):
    name: str
    host: str
    driver: str = "{ODBC Driver 18 for SQL Server}"
    username: Optional[str] = None
    password: Optional[str] = None
    trusted_connection: bool
    trust_server_certificate: bool

class ConnectionResponse(ConnectionCreate):
    id: int
    user_id: int

    class Config:
        orm_mode = True

@app.post("/create-connections", response_model=ConnectionResponse)
def create_connection(
    connection_data: ConnectionCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    new_connection = Connection(
        **connection_data.dict(),
        user_id=current_user.id
    )

    db.add(new_connection)
    db.commit()
    db.refresh(new_connection)
    return new_connection

@app.get("/get-connections")
async def get_connections(
    db: Session = Depends(get_db), 
    current_user=Depends(get_current_user)
):
    if not current_user:
        raise HTTPException(status_code=401, detail="USER UNAUTHORIZED")

    connections = db.query(Connection).filter(Connection.user_id == current_user.id).all()

    return [
        {
            "id": conn.id,
            "name": conn.name,
            "host": conn.host,
            "trusted_connection": conn.trusted_connection,
            "trust_server_certificate": conn.trust_server_certificate,
            "username": conn.username,
            "password": conn.password,
            "databases": [
                {"id": db_item.id, "name": db_item.name}
                for db_item in conn.databases
            ]
        }
        for conn in connections
    ]
@app.get("/get-connection/{id}")
async def get_connection_detail(
    id: int,
    db: Session = Depends(get_db), 
    current_user=Depends(get_current_user)
):
    if not current_user:
        raise HTTPException(status_code=401, detail="USER UNAUTHORIZED")

    connection = db.query(Connection).filter(Connection.id == id, Connection.user_id == current_user.id).first()
    
    if not connection:
        raise HTTPException(status_code=404, detail="Connection not found")

    return {
        "id": connection.id,
        "database_name" : connection.database_name,
        "name": connection.name,
        "host": connection.host,
        "driver": connection.driver,
        "username": connection.username,
        "password": connection.password,
        "trusted_connection": connection.trusted_connection,
        "trust_Server_certificate": connection.trust_Server_certificate
    }

class ConnectionUpdate(BaseModel):
    name: Optional[str] = None
    host: Optional[str] = None
    database_name: Optional[str] = None
    driver: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    trusted_connection: Optional[bool] = None
    trust_Server_certificate: Optional[bool] = None

@app.put("/update-connection/{connection_id}", response_model=ConnectionResponse)
def update_connection(
    connection_id: int,
    connection_data: ConnectionUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    connection = db.query(Connection).filter(Connection.id == connection_id, Connection.user_id == current_user.id).first()

    if not connection:
        raise HTTPException(status_code=404, detail="Connexion non trouvée")
    
    update_data = connection_data.dict(exclude_unset=True)

    for key, value in update_data.items():
        setattr(connection, key, value)

    db.commit()
    db.refresh(connection)
    return connection

@app.delete("/delete-connection/{connection_id}", response_model=dict)
def delete_connection(
    connection_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    connection = db.query(Connection).filter(Connection.id == connection_id, Connection.user_id == current_user.id).first()

    if not connection:
        raise HTTPException(status_code=404, detail="Connexion non trouvée")

    db.delete(connection)
    db.commit()

    return {"message": "Connexion supprimée avec succès"}


class DatabaseCreate(BaseModel):
    connection_id: int
    name: str

@app.post("/create-database")
def create_database(
    database_data: DatabaseCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    new_database = Database(
        **database_data.dict()
    )

    db.add(new_database)
    db.commit()
    db.refresh(new_database)
    return new_database

@app.delete("/delete-database/{database_id}", response_model=dict)
def delete_database(
    database_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    database = db.query(Database).filter(Database.id == database_id).first()

    if not database:
        raise HTTPException(status_code=404, detail="Base non trouvée")

    db.delete(database)
    db.commit()

    return {"message": "Base de donnée supprimée avec succès"}

@app.get("/autocomplete/{database_id}", response_model=dict)
def get_autocomplete(
    database_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    database = db.query(Database).filter(Database.id == database_id).first()
    connection =  db.query(Connection).filter(Connection.id == database.connection_id).first()

    data = {
            "host": connection.host,
            "trusted_connection": connection.trusted_connection,
            "name": connection.name,
            "trust_Server_certificate": connection.trust_server_certificate,
            "database_name": database.name
        }

    createConnection = CreateConnection(**data)
    completions = []
    schema = get_database_schema(createConnection)
    for table, columns in schema.items():
        completions.append({"label": table, "type": "table"})
        for column in columns.keys():
            completions.append({"label": column, "type": "column", "table": table})

    return JSONResponse(content=completions)

