//@note Java speaks TLS by itself, but the certificates come from the package bcpkix of Bouncy Castle. A KeyStore in memory holds the own papers, and another one holds the authority that we trust.
//@varies The server names the authority that it trusts, and a Java client does not even show papers of another one. So the fourth caller hears that a certificate is required. For the certificate of yesterday Java sends a general alarm that does not name the date, so the last line only says that it was refused.
// Mutual TLS: both sides show a certificate, and the service lets in only the callers on its list. Certificates live one hour.
import java.io.IOException;
import java.math.BigInteger;
import java.net.InetAddress;
import java.security.GeneralSecurityException;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.KeyStore;
import java.security.PrivateKey;
import java.security.PublicKey;
import java.security.SecureRandom;
import java.security.cert.X509Certificate;
import java.security.spec.ECGenParameterSpec;
import java.time.Duration;
import java.time.Instant;
import java.util.Date;
import java.util.Set;
import javax.net.ssl.KeyManagerFactory;
import javax.net.ssl.SSLContext;
import javax.net.ssl.SSLException;
import javax.net.ssl.SSLServerSocket;
import javax.net.ssl.SSLSocket;
import javax.net.ssl.TrustManagerFactory;
import org.bouncycastle.asn1.x500.X500Name;
import org.bouncycastle.asn1.x509.BasicConstraints;
import org.bouncycastle.asn1.x509.Extension;
import org.bouncycastle.asn1.x509.GeneralName;
import org.bouncycastle.asn1.x509.GeneralNames;
import org.bouncycastle.asn1.x509.KeyUsage;
import org.bouncycastle.cert.jcajce.JcaX509CertificateConverter;
import org.bouncycastle.cert.jcajce.JcaX509v3CertificateBuilder;
import org.bouncycastle.operator.OperatorCreationException;
import org.bouncycastle.operator.jcajce.JcaContentSignerBuilder;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));

    record Papers(X509Certificate cert, PrivateKey key) {}

    static KeyPair newKeys() throws GeneralSecurityException {
        var generator = KeyPairGenerator.getInstance("EC");
        generator.initialize(new ECGenParameterSpec("secp256r1"));
        return generator.generateKeyPair();
    }

    static class Authority {
        private final KeyPair keys = newKeys();
        private final X500Name title;
        final X509Certificate cert;

        Authority(String title) throws GeneralSecurityException, IOException, OperatorCreationException {
            this.title = new X500Name("CN=" + title);
            var paper = paper(this.title, keys.getPublic(), 0, 24);
            paper.addExtension(Extension.basicConstraints, true, new BasicConstraints(0));
            paper.addExtension(Extension.keyUsage, true, new KeyUsage(KeyUsage.keyCertSign | KeyUsage.cRLSign));
            cert = sign(paper);
        }

        private JcaX509v3CertificateBuilder paper(X500Name subject, PublicKey key, int start, int end) {
            Instant now = Instant.now();
            return new JcaX509v3CertificateBuilder(title, new BigInteger(120, new SecureRandom()),
                    Date.from(now.plus(Duration.ofHours(start)).minusSeconds(60)), Date.from(now.plus(Duration.ofHours(end))), subject, key);
        }

        private X509Certificate sign(JcaX509v3CertificateBuilder paper) throws GeneralSecurityException, OperatorCreationException {
            var signer = new JcaContentSignerBuilder("SHA256withECDSA").build(keys.getPrivate());
            return new JcaX509CertificateConverter().getCertificate(paper.build(signer));
        }

        Papers workload(String who, int start, int end) throws GeneralSecurityException, IOException, OperatorCreationException {      // the name of a workload, in the form of SPIFFE
            KeyPair own = newKeys();
            var paper = paper(new X500Name("CN=" + who), own.getPublic(), start, end);
            //@ The name of the program is written into the certificate as an address.
            var address = new GeneralName(GeneralName.uniformResourceIdentifier, "spiffe://shop.internal/" + who);
            paper.addExtension(Extension.subjectAlternativeName, false, new GeneralNames(new GeneralName[] {address, new GeneralName(GeneralName.dNSName, who)}));
            return new Papers(sign(paper), own.getPrivate());
        }
    }

    static SSLContext context(X509Certificate ca, Papers mine) throws GeneralSecurityException, IOException {
        KeyStore trusted = KeyStore.getInstance("PKCS12"), own = KeyStore.getInstance("PKCS12");
        trusted.load(null, null);
        trusted.setCertificateEntry("ca", ca);
        own.load(null, null);
        if (mine != null) own.setKeyEntry("mine", mine.key(), new char[0], new X509Certificate[] {mine.cert()});
        var trust = TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());
        trust.init(trusted);
        var keys = KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm());
        keys.init(own, new char[0]);
        var context = SSLContext.getInstance("TLS");
        context.init(keys.getKeyManagers(), trust.getTrustManagers(), null);
        return context;
    }

    static String nameOf(SSLSocket s) throws IOException, GeneralSecurityException {
        var cert = (X509Certificate) s.getSession().getPeerCertificates()[0];
        for (var name : cert.getSubjectAlternativeNames()) {
            if (name.get(0).equals(GeneralName.uniformResourceIdentifier)) return (String) name.get(1);
        }
        return "nobody";
    }

    static void payments(SSLServerSocket door, Set<String> allowed) {
        while (!door.isClosed()) {
            try (SSLSocket s = (SSLSocket) door.accept()) {
                String who = nameOf(s);
                //@ After the papers have been checked, the list decides.
                String answer = allowed.contains(who) ? "200 paid" : "403 " + who + " may not call payments";
                s.getOutputStream().write(answer.getBytes());
            } catch (IOException | GeneralSecurityException e) {
                // the caller had no good papers and has already got an alarm
            }
        }
    }

    static String call(X509Certificate ca, Papers mine) throws GeneralSecurityException, IOException {
        try (SSLSocket s = (SSLSocket) context(ca, mine).getSocketFactory().createSocket("127.0.0.1", PORT)) {
            s.startHandshake();
            String answer = new String(s.getInputStream().readAllBytes());
            return answer.isEmpty() ? "the line was closed" : answer;
        } catch (SSLException e) {
            return "no line: " + (e.getMessage().contains("certificate_required") ? "a certificate is required" : "certificate refused");
        }
    }

    public static void main(String[] args) throws GeneralSecurityException, IOException, OperatorCreationException {
        Authority ours = new Authority("shop-ca"), foreign = new Authority("other-ca");
        var door = (SSLServerSocket) context(ours.cert, ours.workload("payments", 0, 1)).getServerSocketFactory().createServerSocket(PORT, 50, InetAddress.getLoopbackAddress());
        //@ This one line makes TLS mutual. Without it, the caller stays unknown.
        door.setNeedClientAuth(true);                           // without this line only the server shows a certificate
        Thread.ofPlatform().daemon().start(() -> payments(door, Set.of("spiffe://shop.internal/orders")));

        System.out.println("orders:                  " + call(ours.cert, ours.workload("orders", 0, 1)));
        System.out.println("newsletter:              " + call(ours.cert, ours.workload("newsletter", 0, 1)));
        System.out.println("without a certificate:   " + call(ours.cert, null));
        //@ The same name, issued by an office that we do not trust.
        System.out.println("from another authority:  " + call(ours.cert, foreign.workload("orders", 0, 1)));
        //@ A certificate whose hour was yesterday.
        System.out.println("yesterday's certificate: " + call(ours.cert, ours.workload("orders", -25, -24)));
        door.close();
    }
}
