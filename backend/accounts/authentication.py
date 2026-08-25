from rest_framework_simplejwt.authentication import JWTAuthentication

class JWTCookieAuthentication(JWTAuthentication):
    """
    Custom JWT Authentication class that checks for the simplejwt access token
    in the request cookies, falling back to the standard HTTP Authorization header.
    """
    def authenticate(self, request):
        # 1. Check for Authorization HTTP header first (explicit API auth takes precedence)
        header = self.get_header(request)
        raw_token = None
        if header is not None:
            raw_token = self.get_raw_token(header)
            
        # 2. Fall back to checking access token in cookies
        if not raw_token:
            raw_token = request.COOKIES.get("access_token")
            
        if raw_token is None:
            return None

        validated_token = self.get_validated_token(raw_token)
        return self.get_user(validated_token), validated_token
