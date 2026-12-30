from app.core.config import ROOT, write_json
from pydantic import BaseModel, PositiveInt


class Profile(BaseModel):
    version: PositiveInt
    items: dict[str, str]


class Profiles:
    def __init__(self, folder):
        self.folder = folder
        self.groups = {}
        for key in ["platforms", "categories"]:
            path = folder / (key + ".json")
            if not path.exists():
                path = ROOT / "templates" / path.name
            self.groups[key] = Profile.model_validate_json(path.read_bytes())

    def edit(self, group, name, body):
        if not name.strip() or name == "Auto" or not body.strip():
            raise ValueError("Enter a name and instructions")
        profile = self.groups[group]
        profile.items[name] = body
        profile.version += 1
        write_json(self.folder / (group + ".json"), profile.model_dump())

    def items(self, group):
        return self.groups[group].items

    def brief(self, target, category):
        return f"Destination: {target}. {self.items('platforms').get(target, '')}\nTask type: {category}. Cover relevant details: {self.items('categories').get(category, '')}"
