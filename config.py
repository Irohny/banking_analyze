from enum import Enum

class DatabaseTabellen(Enum):
    NEBENKOSTEN_TYPES = "nebenkosten_types"
    NEBENKOSTEN_UMLAGE = "nebenkosten_umlage"
    NEBENKOSTEN_ZAHLUNG = "nebenkosten_zahlung"
    AUSGABEN = "ausgaben"
    EXTRACTED_FILES = "extraced_files"
    KONTO = "konto"
    TAG_RULES = "tag_rules"
    TAGS = "tags"

class Config:
    database: str = "finance.db"
    migrations_path: str = "DataBase/migrations"


cfg = Config()