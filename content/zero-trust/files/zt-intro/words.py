claims = {"sub": "user-1842", "email": "ana@school.example", "roles": ["student"], "exp": 1767225600}
for name, value in claims.items():
    print(f"{name:6} -> {value}")
print("is a teacher?", "teacher" in claims["roles"])
