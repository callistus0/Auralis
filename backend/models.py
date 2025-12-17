# backend/models.py
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from backend.database import Base

# -------------------------------------------------------------
# ✅ User Table
# -------------------------------------------------------------
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    sessions = relationship("Session", back_populates="user", cascade="all, delete-orphan")
    checkins = relationship("CheckIn", back_populates="user", cascade="all, delete-orphan")


# -------------------------------------------------------------
# ✅ Session Table
# -------------------------------------------------------------
class Session(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    user_name = Column(String(100), nullable=True)
    started_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="sessions")
    messages = relationship("Message", back_populates="session", cascade="all, delete-orphan")
    logs = relationship("LogEvent", back_populates="session", cascade="all, delete-orphan")
    form_responses = relationship("FormResponse", back_populates="session", cascade="all, delete-orphan")


# -------------------------------------------------------------
# ✅ Message Table
# -------------------------------------------------------------
class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"))
    sender = Column(String(20), nullable=False)
    text = Column(Text, nullable=False)
    intent = Column(String(50), nullable=True)
    emotion = Column(String(50), nullable=True)
    safety = Column(Text, nullable=True)
    source = Column(String(50), nullable=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())

    session = relationship("Session", back_populates="messages")


# -------------------------------------------------------------
# ✅ Log Event Table
# -------------------------------------------------------------
class LogEvent(Base):
    __tablename__ = "log_events"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"))
    event_type = Column(String(50))
    message = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    session = relationship("Session", back_populates="logs")


# -------------------------------------------------------------
# ✅ Daily Check-In Table
# -------------------------------------------------------------
class CheckIn(Base):
    __tablename__ = "checkins"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    mood = Column(Integer, nullable=False)
    energy = Column(Integer, nullable=False)
    sensory = Column(Integer, nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="checkins")


# -------------------------------------------------------------
# ✅ Form Responses Table (FIXES your ImportError)
# -------------------------------------------------------------
class FormResponse(Base):
    __tablename__ = "form_responses"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"), nullable=False)
    form_name = Column(String(50), nullable=False, default="AQ")
    answers_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    session = relationship("Session", back_populates="form_responses")
