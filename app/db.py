from app.models import Base
import os 
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
# from dotenv import load_dotenv 

# load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./recovery.db')

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, echo=False)
sessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    # ensures DailyMetrics registers on Base.metadata
    Base.metadata.create_all(bind=engine) #Real prod uses migrations — Alembic — but create_all is fine to start.


