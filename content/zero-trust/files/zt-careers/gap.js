const role = { "IAM engineer": ["sso", "mfa", "oidc", "saml", "scim", "conditional access"] };
const have = new Set(["mfa", "sso", "oidc"]);

const need = role["IAM engineer"];
const missing = need.filter(s => !have.has(s));
console.log("ready:", Math.round(100 * (need.length - missing.length) / need.length), "percent");
console.log("learn next:", missing.join(", "));
