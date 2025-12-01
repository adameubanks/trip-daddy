import json
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

CONFIG_PATH = Path(__file__).parent.parent / "config.json"


def load_config():
    with open(CONFIG_PATH, "r") as f:
        config = json.load(f)
    
    config["api"]["rapidapi_key"] = os.getenv("RAPIDAPI_KEY", config["api"].get("rapidapi_key", ""))
    config["email"]["smtp_user"] = os.getenv("EMAIL_SMTP_USER", config["email"].get("smtp_user", ""))
    config["email"]["smtp_password"] = os.getenv("EMAIL_SMTP_PASSWORD", config["email"].get("smtp_password", ""))
    config["email"]["to_email"] = os.getenv("EMAIL_TO", config["email"].get("to_email", ""))
    
    return config


config = load_config()
