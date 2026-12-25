package main

import (
	"crypto/subtle"
	"errors"
	"log"
	"net/http"
	"os"
	"strings"
	"time"

	"github.com/gin-gonic/gin"
	"github.com/golang-jwt/jwt/v5"
)

const (
	issuer   = "https://auth.example.com"
	audience = "orders-api"
)

var secret = []byte(os.Getenv("JWT_SECRET"))

func init() {
	if len(secret) < 32 {
		log.Fatal("JWT_SECRET must be set, at least 32 bytes")
	}
}

type Claims struct {
	Role string `json:"role"`
	jwt.RegisteredClaims
}

// demo users only. Real passwords are stored as Argon2id or bcrypt hashes.
var users = map[string]struct{ pass, role string }{
	"asha": {"asha-pass", "admin"},
	"ravi": {"ravi-pass", "user"},
}

func Login(c *gin.Context) {
	var in struct {
		User string `json:"user" binding:"required"`
		Pass string `json:"pass" binding:"required"`
	}
	if err := c.ShouldBindJSON(&in); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": "user and pass are required"})
		return
	}
	u, ok := users[in.User]
	if !ok || subtle.ConstantTimeCompare([]byte(u.pass), []byte(in.Pass)) != 1 {
		c.JSON(http.StatusUnauthorized, gin.H{"error": "wrong user or password"})
		return
	}
	now := time.Now()
	claims := Claims{Role: u.role, RegisteredClaims: jwt.RegisteredClaims{
		Subject:   in.User,
		Issuer:    issuer,
		Audience:  jwt.ClaimStrings{audience},
		IssuedAt:  jwt.NewNumericDate(now),
		ExpiresAt: jwt.NewNumericDate(now.Add(15 * time.Minute)),
	}}
	tok, err := jwt.NewWithClaims(jwt.SigningMethodHS256, claims).SignedString(secret)
	if err != nil {
		c.AbortWithStatus(http.StatusInternalServerError)
		return
	}
	c.JSON(http.StatusOK, gin.H{"token": tok, "expires_in": 900})
}

var parser = jwt.NewParser(
	jwt.WithValidMethods([]string{jwt.SigningMethodHS256.Alg()}),
	jwt.WithIssuer(issuer),
	jwt.WithAudience(audience),
	jwt.WithExpirationRequired(),
	jwt.WithLeeway(30*time.Second),
)

// Auth checks the bearer token. On success the user and role go into the context.
func Auth() gin.HandlerFunc {
	return func(c *gin.Context) {
		raw, ok := strings.CutPrefix(c.GetHeader("Authorization"), "Bearer ")
		if !ok || len(raw) > 4096 {
			c.Header("WWW-Authenticate", `Bearer realm="orders-api"`)
			c.AbortWithStatusJSON(http.StatusUnauthorized, gin.H{"error": "missing bearer token"})
			return
		}
		var cl Claims
		_, err := parser.ParseWithClaims(raw, &cl, func(t *jwt.Token) (any, error) { return secret, nil })
		if err != nil {
			msg := "invalid token"
			if errors.Is(err, jwt.ErrTokenExpired) {
				msg = "token expired"
			}
			c.Header("WWW-Authenticate", `Bearer error="invalid_token"`)
			c.AbortWithStatusJSON(http.StatusUnauthorized, gin.H{"error": msg})
			return
		}
		c.Set("user", cl.Subject)
		c.Set("role", cl.Role)
		c.Next()
	}
}

// RequireRole lets the request through only for one role.
func RequireRole(role string) gin.HandlerFunc {
	return func(c *gin.Context) {
		if c.GetString("role") != role {
			c.AbortWithStatusJSON(http.StatusForbidden, gin.H{"error": "needs role " + role})
			return
		}
		c.Next()
	}
}
