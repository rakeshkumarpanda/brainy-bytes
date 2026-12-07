# 4.2 SAML 2.0: assertions, the checks, XML pitfalls and Golden SAML
# Example "parse" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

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
