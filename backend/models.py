from sqlalchemy import create_engine, Column, Integer, String, Text, Float, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from datetime import datetime
import json

Base = declarative_base()

class InterviewSession(Base):
    __tablename__ = 'interview_sessions'

    id = Column(Integer, primary_key=True)
    resume = Column(Text, nullable=False)
    job_description = Column(Text, nullable=False)
    questions_json = Column(Text, nullable=False)  # Store questions as JSON
    status = Column(String(20), default='active')  # active, completed
    grade = Column(Float, nullable=True)
    feedback = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    answers = relationship('Answer', back_populates='session', cascade='all, delete-orphan')

    @property
    def questions(self):
        return json.loads(self.questions_json)

    @questions.setter
    def questions(self, value):
        self.questions_json = json.dumps(value)

class Answer(Base):
    __tablename__ = 'answers'

    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey('interview_sessions.id'), nullable=False)
    question_index = Column(Integer, nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship('InterviewSession', back_populates='answers')

class VideoInterview(Base):
    __tablename__ = 'video_interviews'

    id = Column(Integer, primary_key=True)
    resume = Column(Text, nullable=False)
    job_description = Column(Text, nullable=False)
    conversation_id = Column(String(100), nullable=False)
    conversation_url = Column(String(500), nullable=True)
    status = Column(String(20), default='active')  # active, completed, ended
    recording_url = Column(String(500), nullable=True)
    transcript = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    ended_at = Column(DateTime, nullable=True)

def init_db(database_url):
    """Initialize the database"""
    engine = create_engine(database_url)
    Base.metadata.create_all(engine)
    return engine

def get_session_maker(engine):
    """Get a session maker for database operations"""
    return sessionmaker(bind=engine)
