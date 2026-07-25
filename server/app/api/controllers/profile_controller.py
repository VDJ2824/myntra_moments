from app.utils.responses import success_response


async def get_profile(current_user: dict):
    return success_response(message="Profile fetched successfully.", data={"user": current_user})


async def update_profile(profile: dict):
    return success_response(message="Profile updated successfully.", data={"user": profile})
