from pydantic import BaseModel, Field, field_validator


class SocialPosts(BaseModel):
    # Model ka jawab in 4 fields mein aana chahiye. Pydantic isay check karta hai.
    linkedin: str = Field(min_length=30)
    x: str = Field(min_length=1, max_length=279)  # 280 se KAM, yaani max 279
    instagram: str = Field(min_length=30)
    image_prompt: str = Field(min_length=20, max_length=2048)

    @field_validator("linkedin", "x", "instagram", "image_prompt")
    @classmethod
    def strip_text(cls, value: str) -> str:
        # Trailing whitespaces hatany k liye, aur khali text allow na krny k liye.
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be empty.")
        return value
