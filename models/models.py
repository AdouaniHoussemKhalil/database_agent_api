from sqlalchemy import Column, Integer, String, ForeignKey, Boolean
from sqlalchemy.orm import relationship, declarative_base
from pydantic import BaseModel


Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)

    connections = relationship("Connection", back_populates="user")


class Connection(Base):
    __tablename__ = "connections"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    host = Column(String, nullable=False)
    driver = Column(String, nullable=False, default="{ODBC Driver 18 for SQL Server}")
    username = Column(String, nullable=True)
    password = Column(String, nullable=True)
    trusted_connection = Column(Boolean, nullable=False)
    trust_server_certificate = Column(Boolean, nullable=False)

    user = relationship("User", back_populates="connections")
    databases = relationship("Database", back_populates="connection", cascade="all, delete-orphan")


class Database(Base):
    __tablename__ = "databases"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    connection_id = Column(Integer, ForeignKey("connections.id"), nullable=False)

    connection = relationship("Connection", back_populates="databases")


class CreateConnection(BaseModel):
    host: str
    trusted_connection: bool
    trust_Server_certificate: bool
    username: str | None = None
    password: str | None = None
    database_name: str