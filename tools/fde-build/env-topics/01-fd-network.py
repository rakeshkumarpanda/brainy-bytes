# The customer's environment 4.1: corporate networks, proxies and certificates. Checked against the Let's Encrypt
# note "DST Root CA X3 Expiration (September 2021)", the Node.js guide "Enterprise network configuration"
# (NODE_EXTRA_CA_CERTS, NODE_USE_ENV_PROXY, NO_PROXY forms), the Requests documentation on SSL certificate
# verification (REQUESTS_CA_BUNDLE) and the curl manual (-v, --cacert, --proxy). December 2026.
# Revised for round 2 with the AWS VPC peering guide (no peering between matching or overlapping CIDR blocks, peering
# is not transitive), the AWS networking blog "Connecting networks with overlapping IP ranges" (PrivateLink), the
# Elastic Load Balancing guide (Application Load Balancer idle timeout, 60 seconds by default), the WHATWG HTML
# standard on server-sent events (lines that start with a colon are comments) and the pip download and install docs.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, setup, story, field, tmpl, script

chapter('fd-network')
K = Kit()

K.code('netdiag', r'''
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
''')

K.code('chainwalk', r'''
# Walk a certificate chain from the server up to a trusted root, and stop at the first problem.
# Every certificate here is a made up record, so the program needs no network.
from datetime import date

CERTS = {
    "api.vendor.example": {"issuer": "Corp Inspection CA", "expires": date(2027, 3, 1)},
    "Corp Inspection CA": {"issuer": "Corp Root CA", "expires": date(2030, 1, 1)},
    "Corp Root CA": {"issuer": "Corp Root CA", "expires": date(2035, 1, 1)},
}

def walk(leaf, trusted, today):
    name = leaf
    for hop in range(5):
        cert = CERTS.get(name)
        if cert is None:
            return f"FAIL: unable to get local issuer certificate (nobody has a certificate for {name})"
        if cert["expires"] < today:
            return f"FAIL: certificate has expired ({name}, {cert['expires']})"
        print(f"  hop {hop}: {name} is signed by {cert['issuer']}")
        if name in trusted:
            return f"OK: chain ends at {name}, which this client trusts"
        if cert["issuer"] == name:
            return f"FAIL: self signed certificate in certificate chain ({name} is not trusted here)"
        name = cert["issuer"]
    return "FAIL: chain too long"

print("Laptop with only the public roots:")
print(walk("api.vendor.example", {"Public Root X1"}, date(2026, 12, 19)))
print("Laptop after adding the company root to the trust bundle:")
print(walk("api.vendor.example", {"Public Root X1", "Corp Root CA"}, date(2026, 12, 19)))
''')

K.code('splitdns', r'''
# Split DNS: the same name gives a different answer, or none, depending on which resolver you ask.
PUBLIC_ZONE = {"api.vendor.example": "203.0.113.10", "www.corp.example": "198.51.100.7"}
PRIVATE_ZONE = {"warehouse.corp.example": "10.20.4.15", "proxy.corp.example": "10.20.0.8",
                "www.corp.example": "10.20.1.7"}

def resolve(name, resolver):
    if resolver == "company":
        if name in PRIVATE_ZONE:
            return PRIVATE_ZONE[name], "private zone"
        return PUBLIC_ZONE.get(name), "forwarded to the internet"
    return PUBLIC_ZONE.get(name), "public internet"

names = ["warehouse.corp.example", "www.corp.example", "api.vendor.example"]
for resolver in ["company", "public"]:
    print(f"Asking the {resolver} resolver")
    for name in names:
        ip, where = resolve(name, resolver)
        print(f"  {name:24s} {ip or 'NXDOMAIN, name not found':26s} {where}")
''')

K.code('cidrs', r'''
# Can two networks be joined? Peering needs address ranges that do not overlap.
import ipaddress

VENDOR = {"vendor app": "10.0.0.0/16", "vendor tools": "172.16.0.0/20"}
CUSTOMER = {"claims": "10.0.0.0/16", "analytics": "10.20.0.0/16", "lab": "172.16.8.0/24"}

def clashes(cidr, others):
    net = ipaddress.ip_network(cidr)
    return [name for name, o in others.items() if net.overlaps(ipaddress.ip_network(o))]

def free_range(taken, prefix=16):
    nets = [ipaddress.ip_network(t) for t in taken]
    for second in range(0, 256):
        cand = ipaddress.ip_network(f"10.{second}.0.0/{prefix}")
        if not any(cand.overlaps(n) for n in nets):
            return str(cand)
    return None

for name, cidr in CUSTOMER.items():
    hit = clashes(cidr, VENDOR)
    if hit:
        print(f"{name:10s} {cidr:15s} overlaps {', '.join(hit)}: peering is refused, use PrivateLink or renumber")
    else:
        print(f"{name:10s} {cidr:15s} no overlap: peering or a transit gateway can work")
taken = list(VENDOR.values()) + list(CUSTOMER.values())
print("First free /16 for a new vendor network:", free_range(taken))
''')

K.code('ssegap', r'''
# A streamed answer passes through a proxy that closes any connection that stays silent too long.
# Times are made up seconds. The model thinks quietly before it streams, which looks idle to the proxy.
IDLE_LIMIT = 60

def deliver(events, heartbeat=None):
    sent = sorted(events)
    if heartbeat:
        end = sent[-1][0]
        sent = sorted(sent + [(t, ": keep-alive") for t in range(heartbeat, end, heartbeat)])
    last, seen = 0, []
    for t, text in sent:
        if t - last > IDLE_LIMIT:
            return seen, f"cut at {last + IDLE_LIMIT}s, the proxy closed an idle connection"
        last = t
        if not text.startswith(":"):
            seen.append(text)
    return seen, "complete"

events = [(2, "Reading the claim."), (75, "Checking the policy."), (80, "Answer: covered.")]
for beat in [None, 15]:
    seen, result = deliver(events, beat)
    label = "no heartbeat" if beat is None else f"comment line every {beat}s"
    print(f"{label:24s} user saw {len(seen)} of {len(events)} parts, {result}")
''')

NETDIAG_TS = '''// Decide how a request will travel, from the proxy settings in the environment
function bypass(host: string, noProxy: string): boolean {
  const entries = noProxy.split(",").map((e) => e.trim().toLowerCase()).filter((e) => e.length > 0);
  for (const e of entries) {
    const bare = e.replace(/^\\./, "");
    if (e === "*" || host === e || host.endsWith("." + bare)) return true;
  }
  return false;
}

function route(env: Record<string, string>, host: string): string {
  const proxy = env.HTTPS_PROXY ?? env.https_proxy ?? "";
  const noProxy = env.NO_PROXY ?? env.no_proxy ?? "";
  if (!proxy) return `${host}: direct, no proxy is set`;
  if (bypass(host, noProxy)) return `${host}: direct, it matches NO_PROXY`;
  return `${host}: through ${proxy}`;
}

const laptop = { HTTPS_PROXY: "http://proxy.corp.example:8080", NO_PROXY: "localhost,.corp.example" };
for (const host of ["api.vendor.example", "warehouse.corp.example", "localhost"]) {
  console.log(route(laptop, host));
}
console.log("Node trusts extra roots from NODE_EXTRA_CA_CERTS:", process.env.NODE_EXTRA_CA_CERTS ?? "not set");'''

GOBAG = '''#!/usr/bin/env bash
# go-bag.sh: the first five checks on a new customer network. Read only, safe to run.
host="${1:-api.vendor.example}"
echo "== 1. Environment"; env | grep -i -E '^(https?_proxy|no_proxy|requests_ca_bundle|ssl_cert_file|node_extra_ca_certs)='
echo "== 2. DNS";         getent hosts "$host" || echo "name does not resolve here"
echo "== 3. Resolver";    grep nameserver /etc/resolv.conf
echo "== 3b. Split DNS";  nslookup "$host" | tail -n 4
echo "== 4. HTTPS";      curl -sv --max-time 10 "https://$host/" -o /dev/null 2>&1 | grep -E 'Connected|issuer|subject|HTTP/|error'
echo "== 5. Chain";       openssl s_client -connect "$host:443" -servername "$host" -showcerts </dev/null 2>/dev/null | grep -E 's:|i:'
echo "Save this output and attach it to your firewall or proxy ticket."'''

DOCKER_CA = '''FROM python:3.13-slim
# Bake the customer's root CA into the image so every tool in it trusts the inspecting proxy
COPY corp-root.pem /usr/local/share/ca-certificates/corp-root.crt
RUN update-ca-certificates
ENV REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt \\
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt \\
    NODE_EXTRA_CA_CERTS=/usr/local/share/ca-certificates/corp-root.crt
# The proxy is set at run time, never baked in, because it differs per site
COPY app/ /app
CMD ["python", "/app/main.py"]'''

SSHCFG = '''# ~/.ssh/config on your laptop: reach a private app server through the customer's bastion
Host bastion
    HostName bastion.corp.example
    User fde-jsmith
    IdentityFile ~/.ssh/id_ed25519_corp

Host app-01
    HostName 10.20.4.21
    User fde-jsmith
    ProxyJump bastion
    LocalForward 8443 10.20.4.21:443'''

FW_TMPL = '''Firewall or proxy change request
Requester:      Jane Smith, vendor FDE (sponsor: Priya Rao, Claims IT)
Source:         10.20.4.0/28 (the four app servers in the claims VLAN)
Destination:    api.vendor.example (vendor API, published IP list attached)
Port, protocol: 443/TCP, HTTPS only
Direction:      outbound from source to destination
Reason:         The claims assistant sends redacted claim text to the vendor model API. Ticket CLM-123.
Data:           Redacted text only. No customer names or account numbers leave the network.
Expiry:         90 days, review before renewal
Rollback:       Remove the rule. The app falls back to manual review.
Test plan:      curl -v from app-01 returns HTTP 200 from /health'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('first', 'What breaks first on a customer network', f'''
{talk('On your own laptop at home, a program can reach almost any website. A big company is more like a school with a fence and one gate. Every request that leaves the building must go through a guarded gate called a proxy. The guard opens your parcel to look inside, which is called TLS inspection, and seals it again with the company\u2019s own stamp. Some addresses only exist inside the fence, so the company keeps its own phone book, called private DNS. A program that worked perfectly in your office stops on the first morning at the customer, and the error message rarely says why. This chapter teaches you to find which gate stopped you and how to ask for it to open, safely.')}
{wwh('A corporate network controls every packet that leaves it. Outbound traffic goes through an egress proxy and a firewall allow list, TLS may be inspected with the company\u2019s own root certificate, and internal names live in private DNS zones.',
     'Your code will meet these controls before it meets any data. A deployment that cannot reach the model API, the package mirror or the customer\u2019s own database is stuck, and every day stuck costs trust.',
     'Walk the request one hop at a time: which route it takes, how the name resolves, whether the proxy or firewall lets it through, whether the certificate chain is trusted, and only then whether the app answers.')}
{viz('fdnetreq')}
{field('the first morning', [
    ['pip install hangs, then fails with a timeout', 'Direct internet is blocked. Ask for the proxy address and the internal package mirror'],
    ['Python says certificate verify failed', 'The proxy inspects TLS. Ask for the company root CA file and point your tools at it'],
    ['The internal database name does not resolve', 'Your container uses a public resolver. Use the company DNS servers'],
    ['The proxy answers 403 Forbidden', 'The host is not on the allow list. File a change request with a business reason'],
    ['Everything works on the customer laptop but not on your VM', 'Compare the proxy, CA and DNS settings of both, one by one']])}
''', kw=['corporate network', 'egress', 'proxy', 'TLS inspection', 'private DNS', 'allow list'])

K.lesson('proxy', 'Egress proxies, proxy sign in and streaming', f'''
{talk('A proxy is a computer that makes web requests for you. Your program says to the proxy: please connect me to api.vendor.example on port 443. The proxy checks its list, and if the address is allowed it builds the tunnel. Most tools learn the proxy address from environment variables, which are little notes the operating system hands to every program. HTTPS_PROXY says where the proxy is. NO_PROXY lists the addresses that must not go through the proxy, usually the company\u2019s own internal names. Get these two notes right and half of your network problems go away.')}
{table(['Setting', 'What it means', 'Typical value at a customer'], [
    ['HTTPS_PROXY', 'Send HTTPS requests through this proxy', 'http://proxy.corp.example:8080'],
    ['HTTP_PROXY', 'Same for plain HTTP requests', 'the same proxy address'],
    ['NO_PROXY', 'Comma list of hosts that go direct', 'localhost,127.0.0.1,.corp.example,10.0.0.0/8'],
    ['Lower case forms', 'Many Unix tools read https_proxy and no_proxy', 'Set both cases to be safe']])}
{steps('What happens when a tool uses a proxy for HTTPS', [
    'The tool reads HTTPS_PROXY and checks whether the target matches NO_PROXY.',
    'It resolves the name of the proxy, not the target. The proxy resolves the target itself.',
    'It sends <code>CONNECT api.vendor.example:443</code> to the proxy.',
    'The proxy checks its allow list. It answers <code>200 Connection established</code> or <code>403 Forbidden</code>.',
    'TLS starts inside the tunnel. If the proxy inspects traffic, the certificate the tool sees was made by the proxy.'])}
{versus('Tools do not all read the same variables', ['Tool', 'Reads the proxy variables', 'Watch out for'], [
    ['curl', 'Yes, https_proxy and no_proxy', 'The upper case HTTP_PROXY is ignored for safety reasons'],
    ['Python requests', 'Yes, both cases', 'A session with trust_env=False ignores them'],
    ['pip', 'Yes', 'Often needs the internal mirror as well'],
    ['Node.js fetch and https', 'Only when NODE_USE_ENV_PROXY=1 or --use-env-proxy is set (v22.21.0, v24.5.0 and newer)', 'Older versions need a proxy agent in code'],
    ['Docker daemon pulls', 'No, it has its own proxy config', 'Containers need the variables passed at run time']],
    'Check each tool on its own. One working tool does not prove the others work.')}
{run('netdiag')}
{ts('route.ts', NETDIAG_TS, {2: 'A NO_PROXY entry matches the host itself or any name that ends with it.', 5: 'A leading dot such as .corp.example means every host in that domain.', 12: 'Read the upper case name first, then the lower case one.', 15: 'Internal hosts skip the proxy, because the proxy usually cannot reach them.', 23: 'NODE_EXTRA_CA_CERTS adds the company root to the roots Node already trusts.'})}
{note('NO_PROXY formats differ between tools. CIDR ranges such as 10.0.0.0/8 work in some tools and not others. Listing <code>.corp.example</code> and the exact internal hosts is the safest pattern.', 'warn')}
{table(['Authenticating proxy', 'What it asks for', 'What that means for your code'], [
    ['Basic', 'A user name and password with each CONNECT', 'Works in most tools as http://user:password@proxy, but the password then sits in the environment and in shell history. Ask for a service account instead'],
    ['NTLM', 'A Windows challenge and response', 'Python requests, pip and Node do not speak it out of the box. Customers often approve a small local relay such as Cntlm or Px that signs in for you'],
    ['Kerberos or Negotiate', 'A ticket from the Windows domain', 'Works on domain joined machines with the right library. A Linux container usually has no ticket, so ask for an unauthenticated route for the server\u2019s IP'],
    ['No auth, IP allow list', 'Nothing, the proxy trusts the source address', 'The easiest for servers. Ask for this for your app servers and keep sign in for people']])}
{note('Never put a person\u2019s domain password in a config file, a container image or a CI variable so that a server can pass the proxy. Ask for a service identity or a source IP rule. A server that signs in as you breaks the day you leave.', 'warn')}
{run('ssegap')}
{field('streamed answers through a proxy', [
    ['The answer appears all at once after 40 seconds instead of word by word', 'The proxy or a gateway buffers the response. Ask for a streaming exemption on that path, and on an nginx you control send <code>X-Accel-Buffering: no</code>'],
    ['Long answers stop half way with no error', 'An idle timeout closed a quiet connection, for example the Application Load Balancer default of 60 seconds. Send a server-sent events comment line such as <code>: keep-alive</code> every 15 seconds'],
    ['WebSockets never connect, plain HTTPS works', 'The proxy blocks the Upgrade header. Use server-sent events over normal HTTPS, or fall back to polling'],
    ['Streams work at the office, fail at one branch site', 'That site has a different proxy with stricter limits. Run the go bag there and compare'],
    ['Streams die every few minutes on long agent runs', 'Some proxies cap the total length of a connection. Return a job id and let the client poll for the result']])}
''', kw=['HTTPS_PROXY', 'NO_PROXY', 'CONNECT', 'egress proxy', 'NODE_USE_ENV_PROXY', 'NTLM', 'Kerberos', 'server-sent events', 'idle timeout', 'WebSockets'])

K.lesson('certs', 'TLS inspection, company roots and mutual TLS', f'''
{talk('When you visit a website over HTTPS, the site shows a certificate, like an ID card, signed by someone your computer already trusts, called a root. Many companies run proxies that open HTTPS traffic to scan it for malware or data leaks. To do that, the proxy shows your program a new ID card that it signed itself with the company\u2019s own root. Company laptops trust that root because IT installed it. Your Python program, your container and your Node process do not, so they shout certificate verify failed. The fix is never to switch checking off. The fix is to add the company root to the list your tools trust.')}
{story('A root certificate expires and old clients break', '30 September 2021', '<p>The DST Root CA X3 cross signature that many Let\u2019s Encrypt chains relied on expired on 30 September 2021. Most browsers already trusted Let\u2019s Encrypt\u2019s own ISRG Root X1 and saw no change. Older devices and API clients that did not trust the newer root, and OpenSSL clients older than 1.1.0, started to fail TLS. Let\u2019s Encrypt told API providers to make sure every client trusted ISRG Root X1. The lesson for the field is that the trust store of each runtime is a real dependency that you must know and manage.</p>', 'https://letsencrypt.org/docs/dst-root-ca-x3-expiration-september-2021/')}
{table(['Runtime', 'How to add the company root', 'Error you see without it'], [
    ['Python requests', 'REQUESTS_CA_BUNDLE=/path/corp-bundle.pem (a full bundle, it replaces the default)', 'SSLCertVerificationError: certificate verify failed: unable to get local issuer certificate'],
    ['Python ssl, urllib, httpx', 'SSL_CERT_FILE=/path/corp-bundle.pem or pass an ssl context', 'same message'],
    ['Node.js', 'NODE_EXTRA_CA_CERTS=/path/corp-root.pem (added to the built in roots), or NODE_USE_SYSTEM_CA=1', 'UNABLE_TO_GET_ISSUER_CERT_LOCALLY or SELF_SIGNED_CERT_IN_CHAIN'],
    ['curl', '--cacert /path/corp-bundle.pem or CURL_CA_BUNDLE', 'curl: (60) SSL certificate problem'],
    ['Debian or Ubuntu images', 'Copy the file to /usr/local/share/ca-certificates/ and run update-ca-certificates', 'any of the above, inside the container']])}
{run('chainwalk')}
{cfg('Dockerfile with the company root baked in', DOCKER_CA, {3: 'The file must end in .crt for update-ca-certificates to pick it up.', 4: 'This rebuilds the system bundle with the new root added.', 5: 'requests replaces its own bundle with this one, so point it at the full system bundle.', 7: 'Node adds this single file to its built in roots.', 8: 'Proxy settings differ per site, so pass them with docker run -e.'}, 'dockerfile')}
{note('Never ship <code>verify=False</code>, <code>NODE_TLS_REJECT_UNAUTHORIZED=0</code> or <code>curl -k</code>. They switch off the check that stops a stranger from reading the customer\u2019s data, and a security reviewer will reject the release. Ask for the root CA file instead. It is public information inside the company.', 'warn')}
{versus('Normal TLS and mutual TLS', ['', 'TLS', 'Mutual TLS (mTLS)'], [
    ['Who shows a certificate', 'Only the server', 'The server and the client'],
    ['What the customer\u2019s gateway learns', 'Nothing about the caller', 'Which service is calling, from its certificate'],
    ['What you must bring', 'A trust bundle', 'A trust bundle, a client certificate and its private key'],
    ['Python requests', '<code>verify="customer-ca.pem"</code>', '<code>cert=("client.crt", "client.key")</code> as well'],
    ['Node.js https', '<code>ca</code> option', '<code>cert</code> and <code>key</code> options as well'],
    ['Typical error', 'certificate verify failed', 'alert handshake failure, or 400 No required SSL certificate was sent']],
    'Many banks and insurers ask for mTLS between your service and their API gateway. Treat the client key as a secret.')}
{steps('Setting up mTLS with a customer', [
    'Ask who issues the client certificate: their internal CA, or yours signed by a CA they trust.',
    'Create the private key on the server that will use it. Send only the certificate signing request, never the key.',
    'Store the key in the secrets manager, mount it at run time, and keep it out of images and repositories.',
    'Write the expiry date into the runbook and a calendar, and test renewal before the first one is due.',
    'Test with <code>openssl s_client -connect host:443 -cert client.crt -key client.key</code> and read the verify result.'])}
{see('cyber-security', 'cy-tls', 'TLS and certificates', 'How the handshake, chains and certificate checks work, in full.')}
''', kw=['TLS inspection', 'root CA', 'REQUESTS_CA_BUNDLE', 'NODE_EXTRA_CA_CERTS', 'certificate verify failed', 'Let\u2019s Encrypt', 'trust store', 'mTLS', 'client certificate'])

K.lesson('dns', 'Split DNS, private zones and private endpoints', f'''
{talk('DNS is the phone book that turns a name such as warehouse.corp.example into a number such as 10.20.4.15. Big companies keep two phone books. The public one lists the names the whole internet may see. The private one lists internal names that only exist inside the company. This is called split DNS. If your container asks a public phone book for an internal name, it gets no answer at all, and the error looks like a typo. Clouds add one more twist, private endpoints, where a public looking name such as a storage account resolves to a private address only from inside the company network.')}
{run('splitdns')}
{table(['Symptom', 'Likely cause', 'Check'], [
    ['Name or service not known for an internal host', 'The resolver is public, or the private zone is not linked to your network', '<code>cat /etc/resolv.conf</code> and <code>getent hosts name</code>'],
    ['The name resolves to a public IP inside the company', 'The private endpoint zone is missing for this network', 'Compare the answer from a customer laptop'],
    ['Works on the laptop, fails in the container', 'Docker uses its own DNS settings', 'Pass <code>--dns</code> with the company servers or fix the daemon config'],
    ['Works for a minute, then fails', 'Round robin answers, one address is unreachable', 'Resolve several times and test each address']])}
{deep('Private endpoints in the big clouds', '<p>AWS PrivateLink, Azure Private Link and Google Private Service Connect give a managed service a private IP inside the customer\u2019s network. The service keeps its normal name, and a private DNS zone answers with the private IP for clients inside. The upside is that traffic never touches the internet and the firewall rule can be tight. The catch for an FDE is that every network and every resolver must see that private zone, or your app quietly takes the public path and the proxy blocks it.</p>')}
{ladder(
    '<p>DNS turns names into numbers. A company has a private phone book for its own names.</p>',
    '<p>Check which resolver your process uses, and test internal and public names from the same place your code runs.</p>',
    '<p>Design for split horizon: conditional forwarders, private endpoint zones linked to every network, and a test that proves each runtime resolves what it needs.</p>',
    '<p>Treat name resolution as part of the deployment contract, written into the runbook with the exact zones, servers and failure tests.</p>')}
''', kw=['split DNS', 'private zone', 'resolver', 'private endpoint', 'PrivateLink', 'NXDOMAIN'])

K.lesson('reach', 'VPNs, bastions, peering and PrivateLink', f'''
{talk('Sometimes the problem is not getting out but getting in. The customer\u2019s servers sit inside their network, and you sit in a hotel. A VPN is a private tunnel that puts your laptop inside their network. A bastion, also called a jump host, is a single guarded door server: you log in to it first, and from there you reach the inner servers. Zero trust access tools check who you are and what device you use on every request, instead of trusting anyone who is inside. Each customer picks one of these, and each one takes days to approve, so ask on the first call. When a whole server network of yours must talk to theirs, the clouds offer peering, which joins two networks like two houses sharing a hallway, and private links, which put one door of your service inside their house. Peering only works when the two house numbers never repeat.')}
{table(['Way in', 'What it gives you', 'Ask for early'], [
    ['Customer laptop', 'Their full setup, already trusted', 'Often the fastest path, ask before the trip'],
    ['VPN account', 'Your laptop joins their network', 'Device checks, client software, MFA enrolment'],
    ['Bastion or jump host', 'SSH to one door server, then inward', 'A named account, your public key, the list of target hosts'],
    ['Zero trust access (ZTNA)', 'Per app access after identity and device checks', 'Which apps you need and for how long'],
    ['Virtual desktop', 'A remote desktop inside their network', 'Copy and paste rules, which tools are installed']])}
{cfg('SSH through the bastion with ProxyJump', SSHCFG, {2: 'The bastion is the only host you can reach directly.', 10: 'ProxyJump makes ssh app-01 hop through the bastion automatically.', 11: 'Forward a local port so a browser on your laptop can open the app over the tunnel.'}, 'text')}
{note('Use your own named account and key on a bastion, never a shared login. When the engagement ends, the customer removes one account and nothing else breaks. A key on a laptop that is lost must be revocable in minutes.', 'tip')}
{versus('Joining your cloud network to theirs', ['', 'VPC or VNet peering', 'PrivateLink or Private Endpoint', 'Transit gateway or hub'], [
    ['What it joins', 'Two whole networks, both ways', 'One service, exposed as a private address in their network', 'Many networks through one hub'],
    ['Overlapping address ranges', 'Refused. AWS does not peer VPCs with matching or overlapping CIDR blocks', 'Fine, only the endpoint address lives in their range', 'Routes cannot tell the two ranges apart, so it fails too'],
    ['Who can start a call', 'Either side', 'Only their side calls your service', 'Whatever the route tables allow'],
    ['Passes traffic on to a third network', 'No, peering is not transitive', 'No', 'Yes, that is its job'],
    ['What a security reviewer thinks', 'Wide, it needs tight security groups', 'Narrow and easy to approve', 'Owned by their network team, slow to change']],
    'For a vendor service that the customer calls, PrivateLink is usually the easiest yes, and the only option when the ranges overlap.')}
{run('cidrs')}
{deep('Why ranges overlap so often', '<p>Almost every company picks addresses from the same private blocks, 10.0.0.0/8, 172.16.0.0/12 and 192.168.0.0/16, and the cloud consoles suggest 10.0.0.0/16 as the first network. So your vendor network and the customer\u2019s claims network may both be 10.0.0.0/16. Ask for their address plan on the first technical call, before you build anything, and pick a range for your side that does not clash with theirs or with the ranges they plan for later. Renumbering a live network is a one way door that costs weeks. When the clash already exists, PrivateLink or a NAT in between are the ways out.</p>')}
{see('linux', 'ssh', 'SSH in depth', 'Keys, agents, config files and tunnels, from the Linux subject.')}
{see('zero-trust', 'zt-ztna', 'Zero trust network access', 'How ZTNA replaces a flat VPN with per app checks.')}
''', kw=['VPN', 'bastion', 'jump host', 'ProxyJump', 'ZTNA', 'VPC peering', 'PrivateLink', 'transit gateway', 'overlapping CIDR'])

K.lesson('firewall', 'Writing a firewall change request that gets approved', f'''
{talk('Opening a door in a company firewall is a real decision, and a person on the security team has to say yes. They see dozens of requests a week. The ones that pass fast are small and clear: exactly which machines, exactly which address, exactly which port, why the business needs it, what data crosses, and when the rule can be removed. A request that says any to any, all ports, forever, comes back to you, and a week is gone. Write the request the way you would want to read it.')}
{viz('fdnetfw')}
{tmpl('firewall change request', FW_TMPL)}
{table(['Field', 'Good', 'Sent back'], [
    ['Source', '10.20.4.0/28, the four app servers', 'any, or the whole 10.0.0.0/8 network'],
    ['Destination', 'api.vendor.example with its published IPs', '*, or a wildcard over a whole cloud region'],
    ['Port', '443/TCP', 'all ports, or 1 to 65535'],
    ['Reason', 'A business need with a ticket number and the data that crosses', 'needed for the project'],
    ['Expiry', '90 days with a named owner', 'permanent, no owner']])}
{script('a call with the network team', [
    ['Network engineer', 'Your ticket asks for outbound 443 to the vendor API. What data goes out on that connection?'],
    ['FDE', 'Redacted claim text only. Names and account numbers are removed before the call, and the design note in the ticket shows where.'],
    ['Network engineer', 'Can it go through the proxy instead of a direct rule?'],
    ['FDE', 'Yes, and that is better for us. Then you can log it, and we only need the host on the proxy allow list.'],
    ['Network engineer', 'Fine. I will add it for 90 days. Send me the curl output from app-01 once it works.']])}
{see('linux', 'firewall', 'Linux firewalls', 'How host firewalls filter traffic, with nftables and ufw examples.')}
''', kw=['firewall change request', 'allow list', 'least privilege', 'expiry', 'source and destination', 'business reason'])

K.lesson('gobag', 'The network go bag', f'''
{talk('A go bag is the small kit you take to every new site so you are never helpless on day one. For networks it is a short script that prints the proxy settings, which DNS server you use, whether a name resolves, what the TLS chain looks like and what the first HTTP answer is. You run it on your laptop, on the customer laptop and inside your container, and you compare the three outputs. The difference between them is usually the answer, and the output is exactly what the network team wants to see in your ticket.')}
{setup('your network go bag', [
    ['Tools', 'curl, openssl, dig or getent, and a text editor. All are on most Linux images, so check the slim container images too.'],
    ['Files', 'go-bag.sh below, plus a folder for the customer root CA file once they send it.'],
    ['Habit', 'Run it in three places: your laptop, the customer machine, your container. Save each output with the date.'],
    ['Ticket', 'Paste the output into your firewall or proxy request. It answers the first three questions the network team will ask.']])}
{cfg('go-bag.sh', GOBAG, {2: 'Every command only reads. Nothing changes on the customer machine.', 4: 'Shows which proxy and CA variables this shell has.', 5: 'getent uses the same resolver path as most programs, so it matches what your code sees.', 7: 'nslookup names the server that answered, so you can see which phone book you asked.', 8: 'curl -v prints the connection, the certificate subject and issuer, and the HTTP status.', 9: 'openssl s_client prints every certificate in the chain with s: subject and i: issuer.'}, 'bash')}
{table(['Line in the output', 'What it tells you', 'Next move'], [
    ['<code>* Connected to proxy.corp.example</code>', 'curl went to the proxy, not the target', 'Good, the proxy variables were read'],
    ['<code>&lt; HTTP/1.1 403 Forbidden</code> right after CONNECT', 'The proxy refused the tunnel', 'Ask for the host on the allow list'],
    ['<code>* issuer: CN=Corp Inspection CA</code>', 'The proxy inspects TLS and re-signs the traffic', 'Get the company root CA file'],
    ['<code>Verify return code: 20 (unable to get local issuer certificate)</code>', 'openssl does not trust the top of the chain', 'Pass the company bundle with -CAfile and run again'],
    ['<code>** server can\u2019t find warehouse.corp.example: NXDOMAIN</code>', 'The resolver you asked has no such name', 'Check which server answered, use the company resolver'],
    ['<code>Proxy-Authenticate: NTLM</code> or <code>Negotiate</code>', 'The proxy wants Windows sign in', 'See the authenticating proxy section of this chapter']])}
{deep('The offline bundle for a site with no egress', '<p>Some sites give you no internet at all on the first day, or ever. Bring what you need with you. On a connected machine, <code>pip download -r requirements.txt -d wheelhouse</code> fetches every package file, and on the site <code>pip install --no-index --find-links wheelhouse -r requirements.txt</code> installs from that folder alone. Container images travel the same way with <code>docker save</code> and <code>docker load</code>. Download wheels for the site\u2019s Python version and CPU, not your laptop\u2019s, and get the bundle scanned and approved the way the customer asks before you carry it in. The full method for disconnected sites is in the chapter on on-prem and air-gapped deployments.</p>')}
{see('fde', 'fd-onprem', 'On-prem, private cloud and air-gapped deployments', 'Mirrors, offline registries and installs on sites with no internet at all.')}
{lab('Build and test your go bag locally', 'Run <code>python3 -m http.server 8000</code> in one terminal. In another, run <code>curl -v http://127.0.0.1:8000/</code> and read each line. Set <code>HTTPS_PROXY=http://127.0.0.1:9</code> and run curl to an https address to see what a dead proxy looks like, then add that address to <code>NO_PROXY</code> and see the route change. Finally run the netdiag program from this chapter with <code>dict(os.environ)</code> instead of the made up laptop.')}
{grow('Read the error and name the hop that failed.', 'Run the go bag in three places and explain the difference.', 'Write the network section of the deployment runbook before the first site visit.')}
{see('linux', 'networking', 'Linux networking', 'Interfaces, routes, DNS and the tools in the go bag, explained from the ground up.')}
''', kw=['go bag', 'curl -v', 'openssl s_client', 'getent', 'dig', 'runbook'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Walk the hops</b>: route, DNS, proxy and firewall, TLS, then the app. Stop at the first failure.',
    '<b>Proxy</b>: HTTPS_PROXY sends traffic to the gate, NO_PROXY keeps internal names direct. Tools differ, so test each one.',
    '<b>Certificates</b>: an inspecting proxy re-signs traffic with the company root. Add that root to each runtime, never switch checks off.',
    '<b>DNS</b>: internal names live in private zones. Use the company resolver from wherever your code runs.',
    '<b>Joining networks</b>: peering needs ranges that do not overlap and is not transitive. PrivateLink exposes one service and works when ranges clash.',
    '<b>Streams and sign in</b>: send a comment line heartbeat through idle timeouts, ask for service identities on NTLM or Kerberos proxies, and keep mTLS keys in a secrets manager.',
    '<b>Requests</b>: small, exact, with a reason, the data that crosses and an expiry. Attach the go bag output.'],
    'The customer\u2019s environment 4.2: SSO, provisioning and service accounts.')}
{files('Two tasks: decide whether a host bypasses the proxy, and review a firewall request like a security engineer.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does an egress proxy do?', ['Stores the company\u2019s files', 'Makes outbound web requests on behalf of machines inside the network', 'Speeds up the CPU', 'Writes DNS records'], 1, 'The gate in the fence.', 'Outbound traffic goes through it so the company can allow, block and log it.')
K.quiz('e', 'Which variable tells most tools where the HTTPS proxy is?', ['PATH', 'HTTPS_PROXY', 'HOME', 'LANG'], 1, 'The name says it.', 'NO_PROXY lists the exceptions.')
K.quiz('e', 'Python says certificate verify failed behind a company proxy. The safe fix is', ['verify=False', 'Add the company root CA to the trust bundle the tool uses', 'Use plain HTTP', 'Reinstall Python'], 1, 'Trust, do not disable.', 'The proxy re-signs traffic with the company root.')
K.quiz('m', 'Why does an internal hostname fail inside your container but work on the customer laptop?', ['The CPU is slower', 'The container asks a public resolver that has no private zone', 'HTTPS is broken', 'The name is too long'], 1, 'Two phone books.', 'Split DNS keeps internal names in a private zone.')
K.quiz('m', 'With HTTPS_PROXY set, which name does the client resolve itself?', ['The target host', 'The proxy host', 'Both always', 'Neither'], 1, 'The proxy does the rest.', 'The client sends CONNECT target:443 and the proxy resolves the target.')
K.quiz('m', 'The proxy answers 403 Forbidden to CONNECT api.vendor.example:443. What is most likely?', ['The certificate expired', 'The host is not on the proxy allow list', 'DNS failed', 'The app has a bug'], 1, 'The guard said no.', 'File a change request with a reason and expiry.')
K.quiz('m', 'Which Node.js variable adds a root certificate to the built in roots?', ['NODE_ENV', 'NODE_EXTRA_CA_CERTS', 'NODE_OPTIONS', 'NODE_PATH'], 1, 'Extra CA.', 'NODE_USE_SYSTEM_CA=1 is another option in newer versions.')
K.quiz('h', 'Which firewall request is most likely to be approved quickly?', ['any to any, all ports, permanent', 'Four app servers to one vendor host on 443, with a ticket, data description and 90 day expiry', 'The whole 10.0.0.0/8 to the internet on 443', 'All ports to one host'], 1, 'Small and exact.', 'Least privilege with a reason and an end date.')
K.quiz('h', 'Why should NO_PROXY list internal domains such as .corp.example?', ['To make DNS faster', 'Because the proxy usually cannot or will not reach internal hosts', 'To skip TLS', 'It is required by HTTP'], 1, 'Inside traffic stays inside.', 'Otherwise internal calls go to the proxy and fail.')
K.quiz('h', 'The Let\u2019s Encrypt root change of September 2021 broke some clients. What was the lesson?', ['Never use HTTPS', 'Each runtime\u2019s trust store is a dependency you must know and keep current', 'Always use self signed certificates', 'Disable certificate checks on old devices'], 1, 'Who trusts what.', 'Clients that did not trust ISRG Root X1 failed after the old cross signature expired.')
K.quiz('h', 'A request works with curl but fails in Node 20 fetch on the same machine. A likely reason is', ['Node never supports TLS', 'That Node version does not read HTTPS_PROXY on its own', 'curl has no proxy support', 'The DNS changed'], 1, 'Tools read different variables.', 'Node needs NODE_USE_ENV_PROXY in newer versions or a proxy agent in older ones.')
K.quiz('m', 'Why does AWS refuse a peering connection between two VPCs that are both 10.0.0.0/16?', ['The names clash', 'The CIDR blocks overlap, so routes could not tell the two networks apart', 'Peering needs IPv6', 'The VPCs are in one account'], 1, 'Same house numbers.', 'Pick a non overlapping range early, or use PrivateLink.')
K.quiz('h', 'The customer\u2019s network overlaps yours and must call your vendor API privately. Which option still works?', ['VPC peering', 'A transit gateway route', 'PrivateLink, which places an endpoint address inside their network', 'Turning off the firewall'], 2, 'Only one address lives in their range.', 'PrivateLink exposes one service and does not join the address ranges.')
K.quiz('h', 'Streamed answers stop after about a minute of model thinking, with no error. A likely cause and fix is', ['The model is broken, retrain it', 'An idle timeout on a proxy or load balancer, fixed by a comment line heartbeat every 15 seconds', 'DNS failure, change the resolver', 'Disable TLS'], 1, 'Silence looks idle.', 'Server-sent events allow comment lines that keep the connection busy without showing text.')
K.quiz('m', 'The proxy replies Proxy-Authenticate: NTLM. Which is the best plan for a server process?', ['Put your own domain password in the container', 'Ask for a service identity or a source IP rule, or an approved local relay', 'Use curl -k', 'Give up on the proxy'], 1, 'Servers should not sign in as a person.', 'Python requests and Node do not speak NTLM out of the box.')
K.quiz('m', 'In mutual TLS, what does the client add that normal TLS does not need?', ['A longer password', 'Its own certificate and private key', 'A second DNS server', 'Port 80'], 1, 'Both sides show an ID.', 'The gateway then knows which service is calling.')
K.quiz('x', 'Interview: on day one at a bank, your service cannot reach the model API. Walk us through how you debug it.', ['Turn off certificate checks and try again', 'Run a go bag check: route and proxy settings, DNS, CONNECT result, TLS chain issuer, HTTP status, compare with a working machine, then file a precise ticket', 'Ask for any to any access', 'Copy the data to a laptop with internet'], 1, 'Hop by hop, safely.', 'Find the first failing hop with evidence and fix that one, without weakening a control.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A subnet is written 10.20.4.0/24. How many addresses does it hold?', '256', 'An IPv4 address has 32 bits.', ['Host bits are 32 &minus; 24 = 8.', 'Addresses = 2 to the power 8.', eq('256 addresses')], check=256)
K.calc('e', 'Your request names the source as 10.20.4.0/28. How many addresses does that allow?', '16', 'Same rule.', ['Host bits are 32 &minus; 28 = 4.', '2 to the power 4.', eq('16 addresses')], check=16)
K.calc('m', 'A certificate is valid for 90 days and your job renews it when 30 days remain. On which day after issue does it renew?', '60', 'Subtract the margin.', ['Valid days: 90.', 'Renew when 30 remain.', eq('90 &minus; 30 = day 60')], check=60)
K.calc('m', 'The firewall team promises changes in 10 business days. With 5 business days a week, how many calendar days is that?', '14', 'Turn business days into weeks.', ['10 &divide; 5 = 2 weeks.', 'Each week has 7 calendar days.', eq('2 &times; 7 = 14 days')], check=14)
K.calc('h', 'TLS through the inspecting proxy adds 40 ms to each new connection. A page opens 50 new connections. After you turn on connection reuse it opens 5. How many ms are saved?', '1800', 'Count the connections you no longer open.', ['Connections saved: 50 &minus; 5 = 45.', 'Each costs 40 ms.', eq('45 &times; 40 = 1800 ms')], check=1800)
K.calc('h', 'Your app calls 12 different hosts. The proxy allow list has 9 of them. What percent of hosts fail?', '25', 'Missing over total.', ['Missing hosts: 12 &minus; 9 = 3.', '3 &divide; 12 = 0.25.', eq('25 percent')], check=25)

K.calc('m', 'Your network is 10.0.0.0/16 and the customer\u2019s is 10.0.128.0/17. How many addresses overlap?', '32768', 'The smaller range sits inside the bigger one.', ['10.0.128.0/17 lies inside 10.0.0.0/16.', 'So the overlap is the whole /17: host bits 32 &minus; 17 = 15.', eq('2 to the power 15 = 32768 addresses')], check=32768)
K.calc('h', 'A proxy closes connections that are silent for 60 seconds. The model thinks for 75 seconds before the first word. With a comment line every 20 seconds from the start, how many comment lines are sent before the first word?', '3', 'Count the multiples of 20 below 75.', ['Comment lines go out at 20, 40 and 60 seconds.', 'The next would be at 80, after the first word at 75.', eq('3 comment lines, and no gap is longer than 20 seconds')], check=3)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('bypass', 'e', 'Does this host skip the proxy',
         '<p>Write <code>bypass(host, no_proxy)</code>. no_proxy is a comma separated string. Ignore spaces and empty entries and compare in lower case. Return True when an entry is <code>"*"</code>, equals the host, or when the host ends with a dot followed by the entry (a leading dot on the entry is ignored, so <code>.corp.example</code> and <code>corp.example</code> both match <code>db.corp.example</code>). Otherwise return False.</p>',
         '''
def bypass(host, no_proxy):
    # your code here
    pass
''', [('bypass("db.corp.example", "localhost,.corp.example")', True), ('bypass("api.vendor.example", "localhost,.corp.example")', False),
      ('bypass("LOCALHOST", " localhost , 127.0.0.1")', True), ('bypass("evilcorp.example", "corp.example")', False),
      ('bypass("anything.example", "*")', True), ('bypass("corp.example", ".corp.example")', False)],
         '''
def bypass(host, no_proxy):
    host = host.lower()
    for entry in [e.strip().lower() for e in no_proxy.split(",") if e.strip()]:
        if entry == "*" or host == entry or host.endswith("." + entry.lstrip(".")):
            return True
    return False
''', 'Split on commas, strip each entry, then check the three rules.', '<p>Matching on a dot boundary stops evilcorp.example from matching corp.example, a classic bug in hand written proxy rules.</p>')
K.assign('fwreview', 'm', 'Review a firewall request',
         '<p>Write <code>review(source, dest, port, reason, expiry_days)</code> that returns a list of problems, in this order, or an empty list. Add <code>"source too wide"</code> when source is <code>"any"</code> or its prefix after the slash is below 24. Add <code>"destination too wide"</code> when dest is <code>"any"</code> or contains <code>"*"</code>. Add <code>"port too wide"</code> when port is <code>"any"</code> or contains a dash. Add <code>"no reason"</code> when reason has fewer than 5 words. Add <code>"no expiry"</code> when expiry_days is 0 or more than 365.</p>',
         '''
def review(source, dest, port, reason, expiry_days):
    # your code here
    return []
''', [('review("10.20.4.0/28", "api.vendor.example", "443", "send redacted claims to vendor API", 90)', []),
      ('review("any", "*", "any", "needed", 0)', ['source too wide', 'destination too wide', 'port too wide', 'no reason', 'no expiry']),
      ('review("10.0.0.0/8", "api.vendor.example", "443", "send redacted claims to vendor API", 90)', ['source too wide']),
      ('review("10.20.4.0/24", "*.vendor.example", "8000-9000", "send redacted claims to vendor API", 400)', ['destination too wide', 'port too wide', 'no expiry'])],
         '''
def review(source, dest, port, reason, expiry_days):
    problems = []
    if source == "any" or int(source.split("/")[1]) < 24:
        problems.append("source too wide")
    if dest == "any" or "*" in dest:
        problems.append("destination too wide")
    if port == "any" or "-" in port:
        problems.append("port too wide")
    if len(reason.split()) < 5:
        problems.append("no reason")
    if expiry_days == 0 or expiry_days > 365:
        problems.append("no expiry")
    return problems
''', 'Check each field with one if, and append in the order given.', '<p>Checking your own request like a reviewer before you send it saves a week of back and forth.</p>')

K.must('Hop by hop', 'Route, DNS, proxy and firewall, TLS, app. Find the first hop that fails and fix only that one.')
K.must('Proxy variables', 'HTTPS_PROXY points at the gate, NO_PROXY lists internal names that go direct. Streams need a heartbeat to survive idle timeouts.')
K.must('Company root CA', 'Inspecting proxies re-sign TLS. Add the root with REQUESTS_CA_BUNDLE, SSL_CERT_FILE or NODE_EXTRA_CA_CERTS, never disable checks.')
K.must('Names and joins', 'Internal names live in private zones, so use the company resolver. Peering needs ranges that do not overlap, PrivateLink does not.')
K.must('Change requests', 'Exact source, destination and port, a business reason, the data that crosses, an expiry, and go bag output attached.')

T = K.topic(
    slug='fd-network', topic='fd-network', step=(1, 'Networks, identity and reviews', 'fd-e1', 'Get through the network, the identity provider, the security review and the privacy rules.', 'Intermediate'),
    title='Corporate networks, proxies and certificates', short='Networks and proxies', badge='4.1', minutes=50,
    lead='What breaks first at a customer site and how to fix it safely: egress proxies and proxy sign in, streamed answers cut by idle timeouts, TLS inspection and mTLS, split DNS, peering against PrivateLink, firewall change requests and a go bag script.',
    desc='corporate proxy, HTTPS_PROXY, NO_PROXY, NTLM proxy, TLS inspection, custom CA, REQUESTS_CA_BUNDLE, NODE_EXTRA_CA_CERTS, mTLS, split DNS, VPC peering, PrivateLink, overlapping CIDR, SSE idle timeout, firewall change request',
    summary='Debug egress proxies, TLS inspection, split DNS and firewall rules at a customer site, and write requests that get approved.',
    keywords=['proxy', 'TLS inspection', 'root CA', 'split DNS', 'firewall request'],
    recap='<p>Walk the request one hop at a time, trust the company root instead of disabling checks, and ask for exact, expiring access.</p>',
    added='2026-12-19')
