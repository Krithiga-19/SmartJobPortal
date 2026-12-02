
import os

DB_HOST = os.getenv("SMARTJOB_DB_HOST", "localhost")
DB_USER = os.getenv("SMARTJOB_DB_USER", "root")
DB_PASSWORD = os.getenv("SMARTJOB_DB_PASSWORD", "")
DB_NAME = os.getenv("SMARTJOB_DB_NAME", "smart_job_portal")
DB_PORT = int(os.getenv("SMARTJOB_DB_PORT", "3306"))

SECRET_KEY = os.getenv("SMARTJOB_SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("Please configure SMARTJOB_SECRET_KEY")

UPLOAD_FOLDER = os.path.join(
    os.path.dirname(__file__),
    "uploads",
    "resumes"
)

MAX_CONTENT_LENGTH = 5 * 1024 * 1024
ALLOWED_EXTENSIONS = {"pdf", "docx"}
