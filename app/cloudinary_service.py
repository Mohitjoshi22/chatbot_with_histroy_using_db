# =============================================================================
# FILE: app/cloudinary_service.py
# =============================================================================

import cloudinary
import cloudinary.uploader
from app.config import CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET

# Configure Cloudinary
cloudinary.config(
    cloud_name=CLOUDINARY_CLOUD_NAME,
    api_key=CLOUDINARY_API_KEY,
    api_secret=CLOUDINARY_API_SECRET
)

async def upload_pdf_to_cloudinary(file_bytes: bytes, filename: str) -> str:
    try:
        result = cloudinary.uploader.upload(
            file_bytes,
            resource_type="raw",
            type="upload",               # 🔥 CRITICAL
            public_id=f"pdfs/{filename}",
            overwrite=True,
            access_mode="public"
        )
        return result["secure_url"]
    except Exception as e:
        raise Exception(f"Failed to upload PDF to Cloudinary: {str(e)}")
