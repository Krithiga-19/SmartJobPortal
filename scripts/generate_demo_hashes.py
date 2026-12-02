from pathlib import Path
from werkzeug.security import generate_password_hash

DB = Path(__file__).resolve().parents[1] / "database.sql"
text = DB.read_text(encoding="utf-8")

accounts = {
    "candidate@example.com": ("Candidate@123", "demoCandidate"),
    "recruiter@example.com": ("Recruiter@123", "demoRecruiter"),
    "admin@example.com": ("Admin@123", "demoAdmin"),
}

lines = text.splitlines()
out = []
for line in lines:
    replaced = False
    for email, (password, _) in accounts.items():
        if f"'{email}'" in line and "pbkdf2:" in line:
            prefix = line.split("'pbkdf2:", 1)[0]
            suffix = line.split("'", 2)[-1]
            line = prefix + "'" + generate_password_hash(password) + "'" + suffix
            replaced = True
            break
    out.append(line)
DB.write_text("\n".join(out) + "\n", encoding="utf-8")
print("Demo password hashes regenerated in database.sql.")
