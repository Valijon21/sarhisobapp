import os
import sys
import json
import django

# Setup django environment
sys.path.append(r"d:\Proyekt\esindami\backend")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import RefreshToken


def main():
    User = get_user_model()
    # Find or create a test user
    user = User.objects.filter(is_active=True).first()
    if not user:
        user = User.objects.create_user(
            username="valisher@example.com",
            email="valisher@example.com",
            first_name="Valisher",
            last_name="Nazarov",
            is_active=True,
        )

    refresh = RefreshToken.for_user(user)
    tokens = {"access": str(refresh.access_token), "refresh": str(refresh)}
    with open("token_out.txt", "w", encoding="utf-8") as f:
        json.dump(tokens, f)
    print("Tokens written successfully!")


if __name__ == "__main__":
    main()
