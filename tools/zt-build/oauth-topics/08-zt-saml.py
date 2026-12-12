# OAuth 4.2: SAML 2.0. Checked against OASIS SAML 2.0 (approved March 2005), the Web Browser SSO profile, XML Signature,
# GitHub Security Lab's ruby-saml parser differential advisories (CVE-2025-25291 and CVE-2025-25292, March 2025, fixed
# in ruby-saml 1.12.4 and 1.18.0), CyberArk's 2017 Golden SAML write up, Microsoft and CISA guidance on Golden SAML in
# the SolarWinds campaign (Dec 2020, CISA AA21-008A) and SCIM 2.0 (RFC 7643, RFC 7644). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case, detect

chapter('zt-saml')
K = Kit()

K.code('parse', r'''
# Read the parts of a (shortened) SAML assertion that a service provider must check
import xml.etree.ElementTree as ET

NS = {"saml": "urn:oasis:names:tc:SAML:2.0:assertion"}
xml = """<saml:Assertion xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion" ID="_a1" IssueInstant="2026-12-07T09:00:00Z">
  <saml:Issuer>https://idp.school.example</saml:Issuer>
  <saml:Subject><saml:NameID>ana@school.example</saml:NameID></saml:Subject>
  <saml:Conditions NotBefore="2026-12-07T08:59:00Z" NotOnOrAfter="2026-12-07T09:05:00Z">
    <saml:AudienceRestriction><saml:Audience>https://grades.example</saml:Audience></saml:AudienceRestriction>
  </saml:Conditions>
</saml:Assertion>"""

a = ET.fromstring(xml)
print("issuer  :", a.find("saml:Issuer", NS).text)
print("subject :", a.find("saml:Subject/saml:NameID", NS).text)
cond = a.find("saml:Conditions", NS)
print("valid   :", cond.get("NotBefore"), "to", cond.get("NotOnOrAfter"))
print("audience:", cond.find("saml:AudienceRestriction/saml:Audience", NS).text)
print("(a real service checks the XML signature first, with a hardened library)")
''')

K.lesson('what', 'What SAML is and why it is still everywhere', f'''
{talk('Before OpenID Connect, companies already wanted single sign on, so staff could sign in once and reach many web apps. SAML 2.0, the Security Assertion Markup Language, was approved by the OASIS standards group in March 2005 and is still used by most enterprise apps, from payroll to learning platforms. The identity provider, or IdP, signs an XML document called an assertion that says who you are, and your browser carries it to the service provider, or SP. Many organisations will run SAML and OIDC side by side for years.')}
{versus('SAML 2.0', 'OpenID Connect', [
    ['Year', '2005', '2014'],
    ['Format', 'Signed XML assertion', 'Signed JSON (JWT) ID token'],
    ['Best at', 'Enterprise web SSO', 'Web, mobile and APIs'],
    ['API access', 'Not designed for it', 'Comes with OAuth access tokens'],
    ['Common risks', 'XML signature parsing bugs', 'Token validation mistakes']])}
{scene('the stamped letter of introduction', '<p>In old times, a trusted lord wrote a letter saying “This is Ana, please welcome her,” and pressed his seal into the wax. Ana carried the letter to the castle, and the guard checked the seal. A SAML assertion is that letter. Your browser carries it, the app checks the seal.</p>')}
''', kw=['SAML', 'SAML 2.0', 'OASIS', 'identity provider', 'IdP', 'service provider', 'SP', 'assertion', 'enterprise SSO'])

K.lesson('flow', 'An SP initiated SAML sign in', f'''
{talk('You open the grades website. It does not know you, so it sends your browser to the school identity provider with an AuthnRequest. You sign in there, with your passkey. The identity provider builds an assertion with your name, the audience, which is the grades website, and a short validity window, signs it with its private key, and your browser posts it back to the grades website’s Assertion Consumer Service address. The grades website checks the signature with the identity provider’s certificate and the conditions, then creates a session. The animation shows the flow and lets you try a tampered assertion.')}
{viz('ztsaml')}
{run('parse')}
{table(['The SP must check', 'Why'], [
    ['XML signature with the configured IdP certificate', 'Proof the IdP made it'],
    ['That the signed element is the one being read', 'Stops signature wrapping'],
    ['Issuer', 'Correct identity provider'],
    ['Audience', 'Made for this SP'],
    ['NotBefore and NotOnOrAfter', 'Fresh'],
    ['Recipient and InResponseTo', 'Sent to this address, answering our own request'],
    ['Assertion ID not seen before', 'No replay']])}
''', kw=['AuthnRequest', 'SP initiated', 'IdP initiated', 'Assertion Consumer Service', 'ACS', 'Audience', 'NotOnOrAfter', 'InResponseTo', 'Recipient'])

K.lesson('xml', 'Why SAML bugs keep happening: XML signatures', f'''
{talk('Checking an XML signature is hard. A signature covers one element, found by its ID, and the document can hold more than one element that looks like an assertion. In a signature wrapping attack, an extra assertion is slipped in, so the library checks the signature on one element while the app reads another. In March 2025, GitHub Security Lab showed that ruby-saml used two different XML parsers that could disagree about the same document, which allowed signing in as anyone with one valid signed document. The fixes came in ruby-saml 1.12.4 and 1.18.0. The defence is to use a well maintained library, keep it patched, and read data only from the exact element whose signature was checked.')}
{case('ruby-saml parser differential', 'March 2025 (CVE-2025-25291, CVE-2025-25292)', 'Two XML parsers saw the same document differently, so a signature check passed on content the app did not actually read.', 'Patch quickly, use one parser, and process only the verified element. Test SAML with negative test cases.')}
{note('Never write your own SAML signature checking. Use a maintained library or your identity platform, and subscribe to its security advisories.', 'warn')}
''', kw=['XML signature', 'signature wrapping', 'XSW', 'ruby-saml', 'CVE-2025-25291', 'CVE-2025-25292', 'parser differential', 'canonicalization'])

K.lesson('golden', 'Golden SAML: when the signing key is stolen', f'''
{talk('If an attacker steals the identity provider’s token signing certificate and private key, they can write their own assertions for any user and any app, with any MFA claim, and every app will believe them. CyberArk described this as Golden SAML in 2017, and it was used against Microsoft cloud tenants in the SolarWinds campaign in December 2020, after attackers took signing keys from on premises AD FS servers. Defence means protecting signing keys in hardware, treating the identity provider servers as tier zero, rotating certificates, and watching for sign ins that the identity provider never recorded.')}
{detect([
    ['Cloud sign in with a SAML token but no matching IdP sign in event', 'Compare IdP logs with cloud sign in logs', 'Investigate as possible forged tokens'],
    ['Export of the AD FS token signing certificate', 'AD FS and Windows security logs', 'Rotate the certificate twice, investigate'],
    ['New federated domain or changed federation settings', 'Cloud directory audit logs', 'Confirm the change with its owner'],
    ['Assertions with unusual lifetimes or claims', 'SP logs', 'Check against IdP policy']])}
{std([
    ['SAML 2.0', 'OASIS, March 2005', 'Assertions, protocols, bindings, profiles'],
    ['SCIM 2.0', 'RFC 7643 and RFC 7644 (2015)', 'Creating and removing accounts in apps, often used with SAML SSO'],
    ['OpenID Connect', 'ISO/IEC 26131:2024', 'The modern alternative for new apps']])}
''', kw=['Golden SAML', 'token signing certificate', 'AD FS', 'SolarWinds', 'tier zero', 'forged assertion', 'federation', 'SCIM'])

K.lesson('plan', 'Living with SAML in a zero trust plan', f'''
{talk('You will not remove SAML overnight, so make it safe. Put every SAML app behind one identity provider with strong, phishing resistant sign in and conditional access. Use SP initiated flows where possible, short assertion lifetimes, and signed and, where supported, encrypted assertions. Move identity providers to the cloud or protect on premises ones as tier zero. Use SCIM to remove accounts quickly when people leave. For new apps, prefer OpenID Connect.')}
{ladder(
    '<p>SAML is a signed letter of introduction your browser carries.</p>',
    '<p>The flow, the SP checks, the assertion parts.</p>',
    '<p>XML signature pitfalls, patching, detections.</p>',
    '<p>Golden SAML defence, tier zero IdPs, migration to OIDC.</p>')}
{grow('Explain the stamped letter.', 'List the checks an SP makes.', 'Plan SAML hardening and migration.')}
''', kw=['SAML hardening', 'conditional access', 'assertion lifetime', 'encrypted assertions', 'migration to OIDC', 'SCIM deprovisioning'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>SAML 2.0</b> (OASIS, 2005): IdP signs an XML assertion, the browser posts it to the SP.',
    '<b>SP checks</b>: signature, the signed element is the one read, issuer, audience, time window, recipient, InResponseTo, no replay.',
    '<b>XML bugs</b>: signature wrapping, ruby-saml parser differential (CVE-2025-25291 and 25292, March 2025).',
    '<b>Golden SAML</b>: stolen signing key forges any sign in (SolarWinds, 2020). Protect IdPs as tier zero.'],
    'Next section: Cloud IAM.')}
{files('Two tasks: check assertion conditions and spot replayed IDs.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'SAML assertions are written in', ['JSON', 'XML', 'YAML', 'CSV'], 1, 'Markup language.', 'OIDC uses JSON.')
K.quiz('e', 'Who signs the assertion?', ['The browser', 'The identity provider', 'The app', 'The user'], 1, 'IdP.', 'The SP checks the signature.')
K.quiz('e', 'SAML 2.0 was approved in', ['1995', '2005', '2014', '2024'], 1, 'OASIS.', 'March 2005.')
K.quiz('m', 'The Audience in an assertion says', ['Who signed it', 'Which service provider it is for', 'When it expires', 'The password'], 1, 'Like aud.', 'SPs must reject others.')
K.quiz('m', 'InResponseTo lets the SP check', ['The time', 'That the assertion answers a request this SP sent', 'The certificate', 'The IdP name'], 1, 'Matching request.', 'Stops unsolicited replays.')
K.quiz('m', 'Signature wrapping works when', ['Keys are long', 'The library checks one element but the app reads another', 'Clocks drift', 'Passwords are weak'], 1, 'Mismatch.', 'Read only the verified element.')
K.quiz('m', 'SCIM is used to', ['Sign tokens', 'Create and remove accounts in apps automatically', 'Encrypt email', 'Scan code'], 1, 'Provisioning.', 'RFC 7643 and RFC 7644.')
K.quiz('h', 'The 2025 ruby-saml bugs came from', ['Weak keys', 'Two XML parsers disagreeing about the same document', 'SQL injection', 'Expired certificates'], 1, 'Parser differential.', 'Fixed in 1.12.4 and 1.18.0.')
K.quiz('h', 'Golden SAML needs the attacker to have', ['A user password', 'The IdP token signing key', 'A phone', 'A cookie'], 1, 'Signing key.', 'Then any assertion can be forged.')
K.quiz('h', 'A good Golden SAML detection is', ['CPU usage', 'Cloud sign ins with no matching IdP sign in event', 'Disk space', 'Printer logs'], 1, 'Missing source event.', 'Correlate the two logs.')
K.quiz('x', 'Interview: an old payroll app only supports SAML. How do you keep it safe?', ['Ignore it', 'Put it behind the central IdP with phishing resistant MFA and conditional access, SP initiated flows, short signed assertions, patched libraries, SCIM deprovisioning, and tier zero protection for the IdP', 'Give it its own passwords', 'Disable SSO'], 1, 'Wrap it in controls.', 'SAML is fine when the IdP and checks are strong.')

K.calc('e', 'An assertion is valid from 09:00 to 09:05. How many minutes?', '5', 'Subtract.', ['09:05 - 09:00.', 'Minutes.', eq('5 minutes')], check=5)
K.calc('e', 'From SAML 2.0 in 2005 to OIDC Core in 2014. How many years?', '9', 'Subtract.', ['2014 - 2005.', 'Years.', eq('9')], check=9)
K.calc('m', 'An SP allows 2 minutes of clock skew. An assertion ends 09:05 and arrives 09:06. Accepted? 1 yes, 0 no.', '1', '09:05 + 2.', ['Limit is 09:07.', '09:06 is before.', eq('1, accepted')], check=1)
K.calc('m', 'An SP keeps used assertion IDs for 10 minutes and gets 300 sign ins a minute. How many IDs at most?', '3000', 'Multiply.', ['300 &times; 10.', 'IDs.', eq('3000')], check=3000)
K.calc('h', 'A company has 85 SAML apps and moves 20 percent a year to OIDC. How many SAML apps after 2 years, rounded? (80 percent remain each year.)', '54', '85 times 0.8 twice.', ['85 &times; 0.8 = 68.', '68 &times; 0.8 = 54.4.', eq('about 54 apps')], check=54)
K.calc('h', 'After a Golden SAML incident, the signing certificate is rotated twice. How many certificates are retired?', '2', 'Two rotations.', ['First rotation retires the stolen one.', 'Second retires any copy made during the first.', eq('2')], check=2)

K.assign('cond', 'e', 'Check the conditions',
         '<p>Write <code>conditions(a, sp, now)</code>. a has "audience", "not_before", "not_on_or_after" (numbers). Return "audience", "early" or "late" for the first failure, else "ok". now equal to not_on_or_after counts as late.</p>',
         '''
def conditions(a, sp, now):
    # your code here
    pass
''', [('conditions({"audience": "s", "not_before": 0, "not_on_or_after": 10}, "s", 5)', 'ok'), ('conditions({"audience": "x", "not_before": 0, "not_on_or_after": 10}, "s", 5)', 'audience'), ('conditions({"audience": "s", "not_before": 6, "not_on_or_after": 10}, "s", 5)', 'early'), ('conditions({"audience": "s", "not_before": 0, "not_on_or_after": 10}, "s", 10)', 'late')],
         '''
def conditions(a, sp, now):
    if a["audience"] != sp:
        return "audience"
    if now < a["not_before"]:
        return "early"
    if now >= a["not_on_or_after"]:
        return "late"
    return "ok"
''', 'Three comparisons.', '<p>These follow the SAML Conditions element.</p>')
K.assign('replay', 'm', 'Stop replayed assertions',
         '<p>Write <code>accept_all(ids)</code> for a list of assertion IDs in arrival order. Return a list of True or False: True the first time an ID is seen, False for repeats.</p>',
         '''
def accept_all(ids):
    # your code here
    pass
''', [('accept_all(["_a", "_b", "_a"])', [True, True, False]), ('accept_all([])', []), ('accept_all(["_x", "_x", "_x"])', [True, False, False])],
         '''
def accept_all(ids):
    seen = set()
    out = []
    for i in ids:
        out.append(i not in seen)
        seen.add(i)
    return out
''', 'A set remembers.', '<p>Keep IDs at least as long as assertions stay valid.</p>')

K.must('SAML 2.0', 'OASIS, March 2005. IdP signs an XML assertion, browser posts it to the SP Assertion Consumer Service. Still common for enterprise SSO.')
K.must('SP checks', 'Signature with the configured certificate, signed element is the one read, issuer, audience, NotBefore and NotOnOrAfter, Recipient, InResponseTo, no replayed ID.')
K.must('XML pitfalls', 'Signature wrapping. ruby-saml parser differential CVE-2025-25291 and CVE-2025-25292 (March 2025, fixed 1.12.4 and 1.18.0).')
K.must('Golden SAML', 'Stolen IdP signing key forges any assertion (CyberArk 2017, SolarWinds 2020). Keys in HSMs, IdP as tier zero, compare IdP and cloud logs.')
K.must('Plan', 'Central IdP with phishing resistant MFA, short assertions, patched libraries, SCIM deprovisioning, OIDC for new apps.')

T = K.topic(
    slug='zt-saml', topic='zt-saml', step=(4, 'Securing federation', 'zt-o4', 'Keeping OAuth deployments safe, and the older SAML standard.', 'OAuth 2.0 and OpenID Connect'),
    title='SAML 2.0: assertions, the checks, XML pitfalls and Golden SAML', short='SAML', badge='4.2', minutes=45,
    lead='How SAML single sign on works, every check a service provider makes, why XML signature bugs keep appearing (ruby-saml, 2025), Golden SAML forged sign ins, and how to run SAML safely next to OpenID Connect.',
    desc='SAML 2.0, OASIS, assertion, identity provider, service provider, AuthnRequest, ACS, Audience, NotOnOrAfter, InResponseTo, XML signature, signature wrapping, ruby-saml, CVE-2025-25291, Golden SAML, AD FS, SolarWinds, SCIM',
    summary='SAML flow, SP checks, XML signature bugs and Golden SAML.',
    keywords=['SAML', 'assertion', 'XML signature', 'Golden SAML', 'SSO'],
    recap='<p>A signed letter your browser carries. Check the seal on exactly what you read, and guard the key that makes the seal.</p>',
    added='2026-12-07')
