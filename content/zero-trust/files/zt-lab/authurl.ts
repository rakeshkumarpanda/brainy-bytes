const base: string = "http://localhost:8080/realms/myrealm/protocol/openid-connect/auth";
const params = new URLSearchParams({
  client_id: "myclient",
  response_type: "code",
  redirect_uri: "https://www.keycloak.org/app/",
  scope: "openid email",
  state: "af0ifjsldkj",
  code_challenge: "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM",
  code_challenge_method: "S256",
});
const url: string = base + "?" + params.toString();
console.log(url.slice(0, 60) + "...");
console.log("parameters:", [...params.keys()].length);
console.log("has PKCE:", url.includes("code_challenge=") ? "True" : "False");
