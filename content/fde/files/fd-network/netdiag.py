# 4.1 Corporate networks, proxies and certificates
# Example "netdiag" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Read proxy and CA bundle settings the way most tools do, and print a plain diagnosis.
# The environment is a made up dictionary here. On a real laptop pass dict(os.environ) instead.
def bypass(host, no_proxy):
    for entry in [e.strip().lower() for e in no_proxy.split(",") if e.strip()]:
        if entry == "*" or host == entry or host.endswith("." + entry.lstrip(".")):
            return True
    return False

def diagnose(env, host):
    low = {k.lower(): v for k, v in env.items()}
    proxy = low.get("https_proxy", "")
    no_proxy = low.get("no_proxy", "")
    print(f"Target host:        {host}")
    if proxy and not bypass(host, no_proxy):
        print(f"Route:              through the proxy {proxy}")
    elif proxy:
        print("Route:              direct, because the host matches NO_PROXY")
    else:
        print("Route:              direct, no HTTPS_PROXY is set")
    for name, tool in [("REQUESTS_CA_BUNDLE", "Python requests"), ("SSL_CERT_FILE", "Python ssl and OpenSSL"),
                       ("NODE_EXTRA_CA_CERTS", "Node.js"), ("CURL_CA_BUNDLE", "curl")]:
        value = env.get(name, "")
        print(f"{tool:20s}{'uses ' + value if value else 'uses its built in roots only'}")
    if proxy and not any(env.get(n) for n in ["REQUESTS_CA_BUNDLE", "SSL_CERT_FILE", "NODE_EXTRA_CA_CERTS"]):
        print("Warning: a proxy is set but no company CA bundle. If the proxy inspects TLS, expect 'certificate verify failed'.")

laptop = {
    "HTTPS_PROXY": "http://proxy.corp.example:8080",
    "NO_PROXY": "localhost,127.0.0.1,.corp.example",
    "REQUESTS_CA_BUNDLE": "/etc/ssl/certs/corp-root.pem",
}
diagnose(laptop, "api.vendor.example")
print()
diagnose(laptop, "warehouse.corp.example")
