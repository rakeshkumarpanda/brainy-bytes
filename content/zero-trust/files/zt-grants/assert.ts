interface Assertion { iss: string; sub: string; aud: string; iat: number; exp: number; jti: string }

function clientAssertionClaims(clientId: string, tokenEndpoint: string, now: number, jti: string): Assertion {
  return {
    iss: clientId, // the client itself
    sub: clientId,
    aud: tokenEndpoint, // the authorization server's token endpoint
    iat: now,
    exp: now + 60, // one minute is plenty
    jti: jti, // unique, so it cannot be replayed
  };
}

const c = clientAssertionClaims("billing-job", "https://id.example/token", 1700000000, "a1b2c3");
console.log(JSON.stringify(c).replace(/":/g, '": ').replace(/,"/g, ', "'));
console.log("lifetime seconds:", c.exp - c.iat);
