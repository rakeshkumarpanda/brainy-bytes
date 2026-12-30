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
<h3>The letter from the lord</h3>
<p>In the Middle Ages Ana travels to a distant castle. There nobody knows her. But she has a letter with her: &ldquo;This is Ana, my messenger. Please give her food and a bed. Valid until the new moon.&rdquo; Below it there is the seal of a lord whom the castle trusts. The guard has never seen Ana, but they know the seal.</p>
{scene('the stamped letter of introduction', '<p>In old times, a trusted lord wrote a letter saying “This is Ana, please welcome her,” and pressed his seal into the wax. Ana carried the letter to the castle, and the guard checked the seal. A SAML assertion is that letter. Your browser carries it, the app checks the seal.</p>')}
<p>The lord and the guard do not speak to each other. They may be three days&rsquo; journey apart. Ana herself carries the message, and still she cannot change it.</p>
<p>This is SAML. The lord is the identity provider, IdP. The castle is a web application, called the service provider, SP. The letter is called an assertion. It is a document in the format XML with a digital signature. And the one who carries it is your browser.</p>
<p>The standard was adopted in March 2005. Think back: there was no iPhone yet. Companies had begun to buy programs that ran on the servers of others, and employees suddenly had twelve passwords. SAML solved this. One login in the morning, and all twelve doors open.</p>
<h3>Why learn something so old</h3>
{versus('SAML 2.0', 'OpenID Connect', [
    ['Year', '2005', '2014'],
    ['Format', 'Signed XML assertion', 'Signed JSON (JWT) ID token'],
    ['Best at', 'Enterprise web SSO', 'Web, mobile and APIs'],
    ['API access', 'Not designed for it', 'Comes with OAuth access tokens'],
    ['Common risks', 'XML signature parsing bugs', 'Token validation mistakes']])}
<p>In the comparison OpenID Connect looks better in nearly every line. It is easier to build, it fits phones, and it brings the tokens for interfaces along. For something new you should take it.</p>
<p>But in the real world you will meet SAML, practically every week. The travel expenses program, the learning platform, the personnel system: many of them were connected ten years ago, and it works. Nobody receives money for replacing something that works. If you want to work in the field of identity, you must be able to read an assertion, find an error in it, and judge whether the connection is secure.</p>
<p>The basic idea is the same as with OIDC anyway. A trustworthy place writes a signed letter about you, addressed to a particular app, valid for a short time. If you have understood the ID token, you only have to learn new names here.</p>
''', kw=['SAML', 'SAML 2.0', 'OASIS', 'identity provider', 'IdP', 'service provider', 'SP', 'assertion', 'enterprise SSO'])

K.lesson('flow', 'An SP initiated SAML sign in', f'''
<h3>Five steps between two pages</h3>
{viz('ztsaml')}
<p>Ana opens the page with her grades. The page does not know her. It sends her browser to the school&rsquo;s identity provider with a small note, the AuthnRequest: &ldquo;Please tell me who this is. This is question number 77.&rdquo; Because the application begins, this is called SP initiated.</p>
<p>Ana logs in at the identity provider, with her passkey. The login itself has nothing to do with SAML. SAML does not care how somebody proves who they are. So you can connect a twenty year old program to a modern login without changing a single line in the program.</p>
<p>The identity provider writes the letter and signs it. Then something unusual happens. It puts the letter into an invisible form on a web page, and the browser sends this form to the application by itself. If your internet is slow, you see an empty page for a moment, sometimes with the words &ldquo;Please press Continue&rdquo;. The address to which it is sent is called the Assertion Consumer Service, ACS.</p>
<p>The application checks the letter and lets Ana in.</p>
<p>Now try the other suggestions in the animation. They show what goes wrong if the check is not done carefully. We will come to them in the next two lessons.</p>
<h3>Reading the letter</h3>
{run('parse')}
<p>The program reads a shortened assertion. The issuer is the identity provider of the school. The subject is ana@school.example. It is valid from 8:59 to 9:05, for just six minutes. Why does it begin one minute before it was issued? Because no two clocks run exactly alike. If the clock of the application is 20 seconds slow, then without this minute the letter would come from the future. And the audience is the grades page.</p>
<p>You recognise the fields: <code>Issuer</code> is <code>iss</code>, <code>NameID</code> is roughly <code>sub</code>, <code>Audience</code> is <code>aud</code>, <code>NotOnOrAfter</code> is <code>exp</code>.</p>
{table(['The SP must check', 'Why'], [
    ['XML signature with the configured IdP certificate', 'Proof the IdP made it'],
    ['That the signed element is the one being read', 'Stops signature wrapping'],
    ['Issuer', 'Correct identity provider'],
    ['Audience', 'Made for this SP'],
    ['NotBefore and NotOnOrAfter', 'Fresh'],
    ['Recipient and InResponseTo', 'Sent to this address, answering our own request'],
    ['Assertion ID not seen before', 'No replay']])}
<p>Two lines deserve an explanation. <code>InResponseTo</code> contains the number of the question, 77. The application compares: did I ask this? A letter that nobody asked for is suspicious. And the ID of the letter is remembered for a few minutes, so that the same one is not used twice.</p>
<p>There is also a variant in which the login begins at the identity provider: you click on a tile in the company portal, and the letter is sent off without there having been a question. This is called IdP initiated. It is convenient, but the application cannot compare any number. Where you can choose, take the first variant.</p>
<h3>If it does not work</h3>
<p>Three reasons explain almost every error message. The clocks differ by more than a few minutes. The address of the audience is not exactly the same, for example with <code>http</code> in one place and <code>https</code> in the other. Or the certificate of the identity provider has expired, and nobody entered the new one. The last one always happens on a Monday morning and affects everybody at once. Write the date of expiry in the calendar today, with a warning a month before.</p>
''', kw=['AuthnRequest', 'SP initiated', 'IdP initiated', 'Assertion Consumer Service', 'ACS', 'Audience', 'NotOnOrAfter', 'InResponseTo', 'Recipient'])

K.lesson('xml', 'Why SAML bugs keep happening: XML signatures', f'''
<h3>The seal on the wrong page</h3>
<p>Imagine a letter with three pages. The lord has put his seal on page two. A fraudster takes the genuine page two and puts it at the back of the envelope. At the front they put a page of their own: &ldquo;Give this messenger all the gold.&rdquo; The guard looks for the seal and finds it. It is genuine. Then they read, from the beginning, and what they read is page one.</p>
<p>The guard did two things correctly. They checked a seal, and they read a letter. Only it was not the same page.</p>
<p>This is called signature wrapping, and the reason lies in the format. An XML document can contain several parts, and the signature says: &ldquo;I apply to the part with the ID _a1.&rdquo; The part of the program that checks the signature looks for _a1. The part that reads the name takes the first assertion that it finds. If an attacker has put in a second one, the two look at different places.</p>
<p>In the animation choose the additional assertion with the careless library. Then change to the hardened library. The good one reads only from the part whose signature it has just checked.</p>
<h3>Two readers who disagree</h3>
<p>One would think that this has been known for a long time. It has, since 2012 at the latest. And still it comes back again and again.</p>
{case('ruby-saml parser differential', 'March 2025 (CVE-2025-25291, CVE-2025-25292)', 'Two XML parsers saw the same document differently, so a signature check passed on content the app did not actually read.', 'Patch quickly, use one parser, and process only the verified element. Test SAML with negative test cases.')}
<p>Here the library had used two different programs for reading XML, one for the signature and one for the contents. XML is a complicated format with many special cases, and in some of them the two understood the same text differently. This was enough. The library was used by many large applications, and an attacker who had just one single genuinely signed document could log in as anyone.</p>
{note('Never write your own SAML signature checking. Use a maintained library or your identity platform, and subscribe to its security advisories.', 'warn')}
<p>What do you take away from this if you are not a cryptographer? Four things. Never write it yourself. Know which library is in your application and in which version. Subscribe to its security messages, since here hours count and not weeks. And if you test an application, test with letters that should fail: with a changed name, with an expired time, with a second assertion, without a signature. An application in which you only ever test that Ana gets in has not been tested.</p>
<p>The deeper lesson is a general one: whenever two parts of a program read the same thing separately, they can understand it differently. Let one read and check, and give the other only the result.</p>
''', kw=['XML signature', 'signature wrapping', 'XSW', 'ruby-saml', 'CVE-2025-25291', 'CVE-2025-25292', 'parser differential', 'canonicalization'])

K.lesson('golden', 'Golden SAML: when the signing key is stolen', f'''
<h3>The stolen seal</h3>
<p>Up to now the attacker has worked with genuine letters. What if they steal the ring itself?</p>
<p>Then they do not have to deceive any guard. They sit down, write a letter in the name of the lord, for whomever they want, with whatever is needed in it, and seal it. &ldquo;This is the director. She has shown a second factor. Valid for ten years.&rdquo; Every castle opens. There is nothing that it could recognise it by. In the animation this is the last suggestion: even the best library is deceived.</p>
<p>This is called Golden SAML. The security company CyberArk described it in 2017 as a possibility. In 2020 it became reality.</p>
<p>In the SolarWinds campaign the attackers first got into the internal networks of companies. There they looked for the server that wrote the letters, in many companies a system named AD FS. They took the private key from it. From then on they no longer needed the network. They wrote their own letters from outside and used them to read mailboxes in the cloud. Changing passwords did not help, and neither did MFA, since the letter claimed that both had been done.</p>
<h3>How to notice something that is perfect</h3>
<p>If the letter is flawless, you have to look elsewhere. The trick is to compare two books. The lord keeps a book: &ldquo;Today I have written letters for Ana, Ben and Carla.&rdquo; The castle keeps a book: &ldquo;Today Ana, Ben, Carla and the director were here.&rdquo; The director is not in the first book. So this letter was not written by the lord.</p>
{detect([
    ['Cloud sign in with a SAML token but no matching IdP sign in event', 'Compare IdP logs with cloud sign in logs', 'Investigate as possible forged tokens'],
    ['Export of the AD FS token signing certificate', 'AD FS and Windows security logs', 'Rotate the certificate twice, investigate'],
    ['New federated domain or changed federation settings', 'Cloud directory audit logs', 'Confirm the change with its owner'],
    ['Assertions with unusual lifetimes or claims', 'SP logs', 'Check against IdP policy']])}
<p>This is the first line of the table. It costs work, for the two logs are in different systems and look different. But it is one of the few traces that a forged letter leaves.</p>
<p>The second line names the moment at which it can still be prevented: somebody exports the key. In a company this happens every few years, and always with an announcement. If it happens at night without one, it is an emergency. And if you have to change the key, change it twice in succession, because many applications accept the old and the new one for a while. Only after the second change is the stolen one really out.</p>
{std([
    ['SAML 2.0', 'OASIS, March 2005', 'Assertions, protocols, bindings, profiles'],
    ['SCIM 2.0', 'RFC 7643 and RFC 7644 (2015)', 'Creating and removing accounts in apps, often used with SAML SSO'],
    ['OpenID Connect', 'ISO/IEC 26131:2024', 'The modern alternative for new apps']])}
<h3>The most important server in the building</h3>
<p>From this follows a rule of order. The server that writes the letters belongs to the highest class of protection, called tier zero. This class contains everything with which one could take over everything else. Few people may log in there, only with a security key, only from special computers. No e-mail program, no browser, no trainee.</p>
<p>Even better is not to have such a server at all. If the identity provider runs with a large cloud provider, the key lies in special hardware there from which it cannot be exported. It is not a perfect solution, as the case of Storm-0558 showed in the chapter on JWT. But for most companies it is better than a server in the cellar for which nobody has had time in the last three years.</p>
''', kw=['Golden SAML', 'token signing certificate', 'AD FS', 'SolarWinds', 'tier zero', 'forged assertion', 'federation', 'SCIM'])

K.lesson('plan', 'Living with SAML in a zero trust plan', f'''
<h3>Do not tear down, rebuild</h3>
<p>A town has an old bridge. It still holds, but one would no longer build it like this today. Nobody blows it up before the new one is finished. One puts up a sign with a weight limit, checks it more often, and builds the next one differently.</p>
<p>This is how you should deal with SAML. First, all SAML applications go behind one single identity provider. Then the strong login is needed only in one place, and all old applications profit from it at once. It is astonishing how much security you gain by this: the travel expenses program from 2009 suddenly has passkeys.</p>
<p>Second, set each connection strictly. SP initiated, a validity of five minutes, signed assertions, and encrypted ones where the application can do it. For every connection note who is responsible and when the certificate expires.</p>
<p>Third, think of leaving. SAML says who is allowed in. It does not say anything when somebody has left. The account in the application remains, with all its data. For this there is SCIM, a protocol with which the identity provider creates, changes and deletes accounts in other applications. If an application does not know SCIM, put it on a list that somebody works through whenever a person leaves.</p>
<p>Fourth, everything new comes with OpenID Connect. If you are negotiating with a manufacturer, ask about it before signing. Ask as well whether the login by SAML or OIDC costs extra. With some manufacturers it is only included in the most expensive package, and you want to know this beforehand.</p>
{ladder(
    '<p>SAML is a signed letter of introduction your browser carries.</p>',
    '<p>The flow, the SP checks, the assertion parts.</p>',
    '<p>XML signature pitfalls, patching, detections.</p>',
    '<p>Golden SAML defence, tier zero IdPs, migration to OIDC.</p>')}
<p>A wrong belief: &ldquo;With single sign on, one stolen password opens everything, so many separate passwords are better.&rdquo; With twelve separate passwords people use the same one twelve times, and eleven of the applications have no second factor. One entrance that is really well guarded is better than twelve that nobody looks at. But it is true that this one entrance then has to be really well guarded. That is why these chapters came before this one.</p>
{grow('Explain the stamped letter.', 'List the checks an SP makes.', 'Plan SAML hardening and migration.')}
''', kw=['SAML hardening', 'conditional access', 'assertion lifetime', 'encrypted assertions', 'migration to OIDC', 'SCIM deprovisioning'])

K.lesson('recap', 'Chapter summary', f'''
<p>SAML is a signed XML letter that your browser carries from the identity provider to the application. The application checks the signature, the issuer, the audience, the time, the question number and whether the letter has been used before. It must read exactly the part whose signature it has checked, otherwise signature wrapping succeeds. With a stolen signing key an attacker writes perfect letters, and only a comparison of the logs gives them away. Protect the identity provider as the most important system, connect SAML applications strictly to one place, delete accounts with SCIM, and take OpenID Connect for everything new.</p>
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
