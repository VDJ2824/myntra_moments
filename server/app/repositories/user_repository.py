import re
from datetime import UTC, datetime

from bson import ObjectId


class UserRepository:
    def __init__(self, database):
        self.collection = database.users

    async def find_by_email(self, email: str):
        return await self.collection.find_one({"email": email.lower()})

    async def find_by_name(self, name: str):
        return await self.collection.find_one(
            {"name": {"$regex": f"^{re.escape(name.strip())}$", "$options": "i"}}
        )

    async def find_by_id(self, user_id: str):
        if ObjectId.is_valid(user_id):
            return await self.collection.find_one({"_id": ObjectId(user_id)})
        return await self.collection.find_one({"_id": user_id})

    async def create(self, user_document: dict):
        result = await self.collection.insert_one(user_document)
        return await self.find_by_id(str(result.inserted_id))

    async def update_profile(self, user_id: str, fields: dict):
        fields["updatedAt"] = datetime.now(UTC)
        update = {
            "$set": fields,
            "$unset": {
                "preferredSizes": "",
                "preferredColours": "",
                "preferredStyles": "",
                "preferredBrands": "",
            },
        }
        if ObjectId.is_valid(user_id):
            await self.collection.update_one({"_id": ObjectId(user_id)}, update)
        else:
            await self.collection.update_one({"_id": user_id}, update)
        return await self.find_by_id(user_id)
