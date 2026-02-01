# server/config.py

class Config:
    DB_URL = "postgresql://postgres:password@localhost:5433/event-booking-platform"
    JWT_SECRET_KEY = "yO_78xi4-5kXFHR062WgZQK7AceQ4iQ0tiKmRSu94JZZ_butDRU2ZywXcKFataU47Nu-_ZApke3s0uY0J626mQ"
    JWT_TOKEN_LOCATION = ["cookies"]
    JWT_COOKIE_SECURE = False  # True in production
    JWT_COOKIE_HTTPONLY = True
    JWT_COOKIE_CSRF_PROTECT = True