const role: Record<string, string[]> = { "IAM engineer": ["sso", "mfa", "oidc", "saml", "scim", "conditional access"] };
const have = new Set<string>(["mfa", "sso", "oidc"]);

const need: string[] = role["IAM engineer"];
const missing: string[] = need.filter(s => !have.has(s));
console.log("ready:", Math.round(100 * (need.length - missing.length) / need.length), "percent");
console.log("learn next:", missing.join(", "));
