# core/models.py
from sqlalchemy import Column, Integer, String, JSON, UniqueConstraint
from core.database import Base

class Paper(Base):
    __tablename__ = "papers"
    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String)
    authors = Column(String)
    category = Column(String)
    abstract = Column(String)
    url = Column(String)
    pdf = Column(String)
    year = Column(Integer)
    venue = Column(String)
    hash = Column(String, unique=True, index=True)

    __table_args__ = (
        UniqueConstraint('hash', name='uix_hash'),
    )
