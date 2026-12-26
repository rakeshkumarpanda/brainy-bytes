# Chapter 38: security. The filter chain, rules for addresses, password hashes, JWT resource server, method security and
# ownership, CORS and CSRF, answers and habits for production, and a lab. Everything here is for defending a service.
# Tried on Spring Boot 4.2.1 (Spring Security 7.2.1) in December 2026. Every program runs at build time.
from kit import part, j, show, say, quiz, calc, panel, boot, mvn, start, curl, log, stop, shell
from springkit import MODULE, pom, app_main, spread

PK = 'com.example.desk'
SRC = 'src/main/java/com/example/desk/'
RES = 'src/main/resources/'
YML = RES + 'application.yaml'
POMS = pom('desk', ['spring-boot-starter-webmvc', 'spring-boot-starter-security'])
POMJ = pom('desk', ['spring-boot-starter-webmvc', 'spring-boot-starter-security-oauth2-resource-server'])
MAIN = app_main(PK, 'DeskApplication')
YAML = '''spring:
  application:
    name: desk
'''
JAVA = lambda *names: [SRC + n + '.java' for n in names]
HJ = "-H 'Content-Type: application/json' "
ST = r'^HTTP'

MENU = '''package com.example.desk;

import java.security.Principal;
import java.util.List;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class MenuController {

    @GetMapping("/menu")
    public List<String> menu() {
        return List.of("Idli", "Dosa");
    }

    @PostMapping("/orders")
    public String order(Principal who) {
        return "an order for " + who.getName();
    }

    @DeleteMapping("/menu/{name}")
    public String remove(@PathVariable String name) {
        return name + " is off the menu";
    }

    @GetMapping("/reports/today")
    public String report() {
        return "42 guests";
    }
}
'''
B_BARE = {'pom.xml': POMS, YML: YAML, SRC + 'DeskApplication.java': MAIN, SRC + 'MenuController.java': MENU}
RULES = '''package com.example.desk;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.crypto.factory.PasswordEncoderFactories;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.provisioning.InMemoryUserDetailsManager;
import org.springframework.security.web.SecurityFilterChain;

@Configuration
public class SecurityRules {

    @Bean
    SecurityFilterChain rules(HttpSecurity http) throws Exception {
        return http
                .authorizeHttpRequests(a -> a
                        .requestMatchers(HttpMethod.GET, "/menu").permitAll()
                        .requestMatchers(HttpMethod.DELETE, "/menu/*").hasRole("MANAGER")
                        .requestMatchers("/orders").authenticated()
                        .anyRequest().denyAll())
                .httpBasic(Customizer.withDefaults())
                .csrf(AbstractHttpConfigurer::disable)
                .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
                .build();
    }

    @Bean
    PasswordEncoder passwords() {
        return PasswordEncoderFactories.createDelegatingPasswordEncoder();
    }

    @Bean
    InMemoryUserDetailsManager people(PasswordEncoder passwords) {
        return new InMemoryUserDetailsManager(
                User.withUsername("asha").password(passwords.encode("mango-7")).roles("WAITER").build(),
                User.withUsername("meera").password(passwords.encode("river-9")).roles("MANAGER").build());
    }
}
'''
B_RULES = {**B_BARE, SRC + 'SecurityRules.java': RULES}
HASH = '''package com.example.desk;

import org.springframework.boot.CommandLineRunner;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.factory.PasswordEncoderFactories;
import org.springframework.stereotype.Component;

@Component
public class Demo implements CommandLineRunner {

    @Override
    public void run(String... args) {
        var passwords = PasswordEncoderFactories.createDelegatingPasswordEncoder();
        String first = passwords.encode("mango-7");
        String second = passwords.encode("mango-7");
        System.out.println("1. " + first);
        System.out.println("2. " + second);
        System.out.println("3. right password: " + passwords.matches("mango-7", first) + ", and " + passwords.matches("mango-7", second));
        System.out.println("4. wrong password: " + passwords.matches("mango-8", first));
        System.out.println("5. an old hash with cost 8 wants an upgrade: "
                + passwords.upgradeEncoding("{bcrypt}" + new BCryptPasswordEncoder(8).encode("mango-7")));
        try {
            passwords.encode("a".repeat(73));
        } catch (IllegalArgumentException e) {
            System.out.println("6. 73 letters: " + e.getMessage());
        }
        for (int cost : new int[] {8, 10, 12, 14}) {
            var encoder = new BCryptPasswordEncoder(cost);
            encoder.encode("warm up");
            long begin = System.nanoTime();
            encoder.encode("mango-7");
            System.out.printf("cost %d: %d ms%n", cost, (System.nanoTime() - begin) / 1_000_000);
        }
    }
}
'''
POMH = pom('desk', ['spring-boot-starter', 'org.springframework.security:spring-security-crypto'])
B_HASH = {'pom.xml': POMH, YML: YAML, SRC + 'DeskApplication.java': MAIN, SRC + 'Demo.java': HASH}

# ---- JWT
ISSUER = '''import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.KeyFactory;
import java.security.Signature;
import java.security.spec.PKCS8EncodedKeySpec;
import java.time.Instant;
import java.util.Base64;

// Plays the login service of the company. java Issuer.java name scope age-in-minutes audience
void main(String[] args) throws Exception {
    long made = Instant.now().getEpochSecond() - 60 * Long.parseLong(args[2]);
    String header = """
            {"alg":"RS256","typ":"JWT"}""";
    String claims = """
            {"iss":"https://login.example.com","aud":"%s","sub":"%s","scope":"%s","iat":%d,"exp":%d}"""
            .formatted(args[3], args[0], args[1], made, made + 15 * 60);
    String text = base64(header.getBytes(StandardCharsets.UTF_8)) + "." + base64(claims.getBytes(StandardCharsets.UTF_8));

    byte[] key = Base64.getMimeDecoder().decode(Files.readString(Path.of("private.pem")).replaceAll("-----.*-----", ""));
    var signer = Signature.getInstance("SHA256withRSA");
    signer.initSign(KeyFactory.getInstance("RSA").generatePrivate(new PKCS8EncodedKeySpec(key)));
    signer.update(text.getBytes(StandardCharsets.UTF_8));
    IO.println(text + "." + base64(signer.sign()));
}

String base64(byte[] bytes) {
    return Base64.getUrlEncoder().withoutPadding().encodeToString(bytes);
}
'''
JYAML = YAML + '''  security:
    oauth2:
      resourceserver:
        jwt:
          public-key-location: file:public.pem
          audiences: desk
'''
JRULES = '''package com.example.desk;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.web.SecurityFilterChain;

@Configuration
public class SecurityRules {

    @Bean
    SecurityFilterChain rules(HttpSecurity http) throws Exception {
        return http
                .authorizeHttpRequests(a -> a
                        .requestMatchers(HttpMethod.GET, "/menu").permitAll()
                        .requestMatchers(HttpMethod.DELETE, "/menu/*").hasAuthority("SCOPE_menu.write")
                        .requestMatchers("/orders").authenticated()
                        .anyRequest().denyAll())
                .oauth2ResourceServer(o -> o.jwt(Customizer.withDefaults()))
                .csrf(AbstractHttpConfigurer::disable)
                .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
                .build();
    }
}
'''
B_JWT = {'pom.xml': POMJ, YML: JYAML, 'Issuer.java': ISSUER, SRC + 'DeskApplication.java': MAIN, SRC + 'MenuController.java': MENU, SRC + 'SecurityRules.java': JRULES}
def tok(f, *a): return shell(f'java Issuer.java {" ".join(a)} > {f}')
def bearer(f, rest, **kw): return curl(f'-i {rest} -H "Authorization: Bearer $(cat {f})"', **kw)
CHANGE = '''#!/bin/bash
# takes asha.jwt and writes two false copies of it
IFS=. read -r header claims signature < asha.jwt
b64() { base64 -w0 | tr '+/' '-_' | tr -d '='; }
open() { tr '_-' '/+' | base64 -d 2> /dev/null; }

better=$(echo "$claims" | open | sed 's/orders.write/menu.write/' | b64)
echo "$header.$better.$signature" > changed.jwt
echo "$(printf '{"alg":"none"}' | b64).$better." > unsigned.jwt
'''

# ---- owner
ORDERS = '''package com.example.desk;

import java.util.Map;
import java.util.Optional;
import org.springframework.security.access.prepost.PostAuthorize;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.stereotype.Service;

@Service
public class Orders {

    public record Order(long id, String guest, String dish) {}

    private final Map<Long, Order> store = Map.of(
            1L, new Order(1, "asha", "Idli"),
            2L, new Order(2, "ravi", "Dosa"));

    public Optional<Order> mine(long id, String guest) {
        return Optional.ofNullable(store.get(id)).filter(o -> o.guest().equals(guest));
    }

    public Order anyone(long id) {
        return store.get(id);
    }

    @PostAuthorize("returnObject.guest == authentication.name or hasRole('MANAGER')")
    public Order ofOwner(long id) {
        return store.get(id);
    }

    @PreAuthorize("hasRole('MANAGER')")
    public String closeTheDay() {
        return "closed with " + store.size() + " orders";
    }

    public String shortcut() {
        return this.closeTheDay();
    }
}
'''
OCTRL = '''package com.example.desk;

import java.security.Principal;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class OrderController {

    private final Orders orders;

    public OrderController(Orders orders) {
        this.orders = orders;
    }

    @GetMapping("/v1/orders/{id}")
    public Orders.Order careless(@PathVariable long id) {
        return orders.anyone(id);
    }

    @GetMapping("/v2/orders/{id}")
    public Orders.Order careful(@PathVariable long id) {
        return orders.ofOwner(id);
    }

    @GetMapping("/v3/orders/{id}")
    public ResponseEntity<Orders.Order> silent(@PathVariable long id, Principal who) {
        return ResponseEntity.of(orders.mine(id, who.getName()));
    }

    @PostMapping("/day/close")
    public String close() {
        return orders.closeTheDay();
    }

    @PostMapping("/day/shortcut")
    public String shortcut() {
        return orders.shortcut();
    }
}
'''
MRULES = RULES.replace('''                        .requestMatchers(HttpMethod.GET, "/menu").permitAll()
                        .requestMatchers(HttpMethod.DELETE, "/menu/*").hasRole("MANAGER")
                        .requestMatchers("/orders").authenticated()
                        .anyRequest().denyAll())''', '''                        .anyRequest().authenticated())''').replace('import org.springframework.http.HttpMethod;\n', '').replace('@Configuration\n', '@Configuration\n@EnableMethodSecurity\n').replace('import org.springframework.security.config.annotation.web.builders.HttpSecurity;', 'import org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity;\nimport org.springframework.security.config.annotation.web.builders.HttpSecurity;')
B_OWN = {'pom.xml': POMS, YML: YAML, SRC + 'DeskApplication.java': MAIN, SRC + 'Orders.java': ORDERS, SRC + 'OrderController.java': OCTRL, SRC + 'SecurityRules.java': MRULES}

# ---- browser
WEBR = '''package com.example.desk;

import java.time.Duration;
import java.util.List;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.crypto.factory.PasswordEncoderFactories;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.provisioning.InMemoryUserDetailsManager;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.web.cors.CorsConfiguration;
import org.springframework.web.cors.UrlBasedCorsConfigurationSource;

@Configuration
public class SecurityRules {

    @Bean
    SecurityFilterChain rules(HttpSecurity http) throws Exception {
        return http
                .authorizeHttpRequests(a -> a.anyRequest().authenticated())
                .formLogin(Customizer.withDefaults())
                .csrf(c -> c.spa())
                .cors(Customizer.withDefaults())
                .build();
    }

    @Bean
    UrlBasedCorsConfigurationSource corsConfigurationSource() {
        var rule = new CorsConfiguration();
        rule.setAllowedOrigins(List.of("https://app.example.com"));
        rule.setAllowedMethods(List.of("GET", "POST"));
        rule.setAllowedHeaders(List.of("Content-Type", "X-XSRF-TOKEN"));
        rule.setAllowCredentials(true);
        rule.setMaxAge(Duration.ofMinutes(10));
        var source = new UrlBasedCorsConfigurationSource();
        source.registerCorsConfiguration("/**", rule);
        return source;
    }

    @Bean
    PasswordEncoder passwords() {
        return PasswordEncoderFactories.createDelegatingPasswordEncoder();
    }

    @Bean
    InMemoryUserDetailsManager people(PasswordEncoder passwords) {
        return new InMemoryUserDetailsManager(User.withUsername("asha").password(passwords.encode("mango-7")).roles("WAITER").build());
    }
}
'''
B_WEB = {**B_BARE, SRC + 'SecurityRules.java': WEBR}

BADR = RULES.replace("""                        .requestMatchers(HttpMethod.GET, "/menu").permitAll()
""", """                        .requestMatchers("/menu/**").permitAll()
""")
B_BAD = {**B_RULES, SRC + 'SecurityRules.java': BADR}
PROB = """package com.example.desk;

import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ProblemDetail;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.AuthenticationException;
import org.springframework.security.oauth2.server.resource.web.BearerTokenAuthenticationEntryPoint;
import org.springframework.security.oauth2.server.resource.web.access.BearerTokenAccessDeniedHandler;
import org.springframework.security.web.AuthenticationEntryPoint;
import org.springframework.security.web.access.AccessDeniedHandler;
import org.springframework.stereotype.Component;
import tools.jackson.databind.json.JsonMapper;

@Component
public class DoorAnswers implements AuthenticationEntryPoint, AccessDeniedHandler {

    private final AuthenticationEntryPoint header401 = new BearerTokenAuthenticationEntryPoint();
    private final AccessDeniedHandler header403 = new BearerTokenAccessDeniedHandler();
    private final JsonMapper json;

    public DoorAnswers(JsonMapper json) {
        this.json = json;
    }

    @Override
    public void commence(HttpServletRequest request, HttpServletResponse response, AuthenticationException e) throws IOException, ServletException {
        header401.commence(request, response, e);
        write(response, HttpStatus.UNAUTHORIZED, "Please log in and send a valid token.");
    }

    @Override
    public void handle(HttpServletRequest request, HttpServletResponse response, AccessDeniedException e) throws IOException, ServletException {
        header403.handle(request, response, e);
        write(response, HttpStatus.FORBIDDEN, "You are logged in, but you may not do this.");
    }

    private void write(HttpServletResponse response, HttpStatus status, String text) throws IOException {
        response.setContentType(MediaType.APPLICATION_PROBLEM_JSON_VALUE);
        response.getOutputStream().write(json.writeValueAsBytes(ProblemDetail.forStatusAndDetail(status, text)));
    }
}
"""
PRULES = JRULES.replace('rules(HttpSecurity http) throws', 'rules(HttpSecurity http, DoorAnswers door) throws').replace("""                .oauth2ResourceServer(o -> o.jwt(Customizer.withDefaults()))
""", """                .oauth2ResourceServer(o -> o.jwt(Customizer.withDefaults()).authenticationEntryPoint(door).accessDeniedHandler(door))
                .exceptionHandling(e -> e.authenticationEntryPoint(door).accessDeniedHandler(door))
""")
TEST = """package com.example.desk;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.jwt;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.HttpMethod;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

@SpringBootTest
@AutoConfigureMockMvc
class DoorTest {

    @Autowired
    MockMvcTester mvc;

    @ParameterizedTest
    @CsvSource({
            "GET,    /menu,          nobody,       200",
            "POST,   /orders,        nobody,       401",
            "POST,   /orders,        orders.write, 200",
            "DELETE, /menu/Idli,     nobody,       401",
            "DELETE, /menu/Idli,     orders.write, 403",
            "DELETE, /menu/Idli,     menu.write,   200",
            "GET,    /reports/today, menu.write,   403",
            "GET,    /not/there,     nobody,       401"})
    void table(HttpMethod method, String path, String scope, int status) {
        var request = mvc.method(method).uri(path);
        if (!scope.equals("nobody")) {
            request = request.with(jwt().jwt(t -> t.subject("asha")).authorities(new SimpleGrantedAuthority("SCOPE_" + scope)));
        }
        int answer = request.exchange().getResponse().getStatus();
        assertThat(answer).as("%s %s for %s must be %s", method, path, scope, status).isEqualTo(status);
    }

    @Test
    void theAnswerIsAProblem() {
        assertThat(mvc.post().uri("/orders")).hasContentType("application/problem+json")
                .bodyJson().extractingPath("$.status").isEqualTo(401);
    }
}
"""
POMT = pom('desk', ['spring-boot-starter-webmvc', 'spring-boot-starter-security-oauth2-resource-server', 'org.springframework.boot:spring-boot-starter-webmvc-test::test', 'org.springframework.boot:spring-boot-starter-security-test::test'])
B_PROB = {**B_JWT, 'pom.xml': POMT, SRC + 'DoorAnswers.java': PROB, SRC + 'SecurityRules.java': PRULES, 'src/test/java/com/example/desk/DoorTest.java': TEST}
B_ROLE = {**B_JWT, YML: JYAML.replace('          audiences: desk\n', '          audiences: desk\n          authorities-claim-name: roles\n          authority-prefix: ROLE_\n'), SRC + 'SecurityRules.java': JRULES.replace('hasAuthority("SCOPE_menu.write")', 'hasRole("MANAGER")'), 'Issuer.java': ISSUER.replace('"scope":"%s"', '"roles":["%s"]')}
TIME = lambda who: curl(f"-s -o /dev/null -w '%{{http_code}} after %{{time_total}} s\\n' -X POST -u {who} localhost:8080/orders")

KEYCMD = 'openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out private.pem 2> /dev/null; openssl pkey -in private.pem -pubout -out public.pem; ls *.pem'
HD = r'^(HTTP|WWW)'
A = '-u asha:mango-7 '
M = '-u meera:river-9 '
NOPE = '^$'
CODES = {
    'bare': boot(B_BARE, [mvn(), start(keep='password:|Started'), curl('-i localhost:8080/menu'), curl('-i localhost:8080/nothing', keep=ST), stop(keep=NOPE), start('--logging.level.org.springframework.security=debug', keep='Will secure')],
                 'One new starter and not a line of security code', keep=['pom.xml'] + JAVA('MenuController'),
                 notes={'pom.xml': [('spring-boot-starter-security', 'The only change in the project.')],
                        SRC + 'MenuController.java': [('Principal who', 'Spring hands over the caller, if there is one.'), ('@DeleteMapping', 'Without protection anybody could empty the menu.')]}),
    'rules': boot(B_RULES, [mvn(), start(keep='password:|Started'), curl('-i localhost:8080/menu', keep=ST + r'|^\['), curl('-i -X POST localhost:8080/orders', keep=HD), curl('-i -X POST ' + A + 'localhost:8080/orders', keep=ST + '|^an order'), curl('-i -u asha:wrong localhost:8080/menu', keep=ST),
                            curl('-i -X DELETE ' + A + 'localhost:8080/menu/Idli', keep=ST), curl('-i -X DELETE ' + M + 'localhost:8080/menu/Idli', keep=ST + '|menu$'), curl('-i ' + M + 'localhost:8080/reports/today', keep=ST), stop(keep=NOPE)],
                  'Four rules and two people', keep=JAVA('SecurityRules'),
                  notes={SRC + 'SecurityRules.java': [('SecurityFilterChain rules', 'Your own chain takes the place of the one that Boot would build.'), ('permitAll()', 'Only this method on this address.'), ('hasRole("MANAGER")', 'One star stands for one piece of the address.'), ('denyAll()', 'Everything that no rule above mentions is closed.'), ('csrf', 'Correct only because no browser with a session cookie uses this service. A later part explains it.'), ('STATELESS', 'No session. Each request proves by itself who is asking.'), ('withUsername("asha")', 'Two people in memory, for learning. Real ones are in a database or in a login service.')]}),
    'bad': boot(B_BAD, [mvn(), start(keep='Started'), curl('-i -X DELETE localhost:8080/menu/Idli', keep=ST + '|menu$'), stop(keep=NOPE)],
                'The first rule is a little wider now', keep=[]),
    'hash': boot(B_HASH, [mvn(), start(wait_exit=True, keep=r'^(\d\.|cost)')], 'The same password twice, and the price of the cost', keep=JAVA('Demo'),
                 notes={SRC + 'Demo.java': [('createDelegatingPasswordEncoder', 'Writes the name of the method in front of each hash.'), ('upgradeEncoding', 'Says whether a stored hash is weaker than what you use today.'), ('repeat(73)', 'BCrypt can read 72 bytes and no more.'), ('new int[] {8, 10, 12, 14}', 'Each step doubles the number of rounds.')]}),
    'login': boot(B_RULES, [mvn(), start(keep='Started'), TIME('asha:mango-7'), TIME('asha:mango-7'), TIME('asha:wrong'), TIME('nobody:wrong'), stop(keep=NOPE)], 'How long does the door think', keep=[]),
    'jwt': boot(B_JWT, [shell(KEYCMD), mvn(), tok('asha.jwt', 'asha', 'orders.write', '0', 'desk'), tok('meera.jwt', 'meera', 'menu.write', '0', 'desk'), shell('cut -d. -f2 asha.jwt | tr "_-" "/+" | base64 -d 2> /dev/null; echo'), start(keep='Started'),
                        bearer('asha.jwt', '-X POST localhost:8080/orders', keep=ST + '|^an order'), bearer('asha.jwt', '-X DELETE localhost:8080/menu/Idli', keep=HD), bearer('meera.jwt', '-X DELETE localhost:8080/menu/Idli', keep=ST + '|menu$'), stop(keep=NOPE)],
                'A service that checks signed tokens', keep=[YML] + JAVA('SecurityRules') + ['Issuer.java'],
                notes={YML: [('public-key-location', 'The key for checking. It is no secret.'), ('audiences: desk', 'Only tokens that were made for this service.')],
                       SRC + 'SecurityRules.java': [('hasAuthority("SCOPE_menu.write")', 'Spring puts SCOPE_ in front of each word of the claim scope.'), ('oauth2ResourceServer', 'A new guard that reads the header Authorization: Bearer.')],
                       'Issuer.java': [('String header', 'Part one says how it is signed.'), ('String claims', 'Part two says who, for whom, what and how long.'), ('initSign', 'Only the owner of the private key can do this.')]}),
    'false': boot({**B_JWT, 'change.sh': CHANGE}, [shell(KEYCMD), mvn(), tok('asha.jwt', 'asha', 'orders.write', '0', 'desk'), tok('edge.jwt', 'asha', 'orders.write', '15', 'desk'), tok('old.jwt', 'asha', 'orders.write', '20', 'desk'), tok('other.jwt', 'asha', 'orders.write', '0', 'shop'), shell('bash change.sh'), start(keep='Started'),
                        bearer('edge.jwt', '-X POST localhost:8080/orders', keep=ST), bearer('old.jwt', '-X POST localhost:8080/orders', keep=HD), bearer('other.jwt', '-X POST localhost:8080/orders', keep=HD), bearer('changed.jwt', '-X DELETE localhost:8080/menu/Idli', keep=HD), bearer('unsigned.jwt', '-X DELETE localhost:8080/menu/Idli', keep=HD), stop(keep=NOPE)],
                  'Your own service has to refuse these', keep=['change.sh'],
                  notes={'change.sh': [('better=', 'Asha writes menu.write into her own token.'), ('changed.jwt', 'The old signature stays, because she cannot make a new one.'), ('unsigned.jwt', 'This one says that it needs no signature.')]}),
    'own': boot(B_OWN, [mvn(), start(keep='Started'), curl(A + 'localhost:8080/v1/orders/2'), curl('-i ' + A + 'localhost:8080/v2/orders/2', keep=ST), curl('-i ' + A + 'localhost:8080/v3/orders/2', keep=ST), curl('-i ' + A + 'localhost:8080/v3/orders/3', keep=ST), curl('-i ' + A + 'localhost:8080/v3/orders/1', keep=ST + '|^{'),
                        curl('-i ' + A + '-X POST localhost:8080/day/close', keep=ST), curl('-i ' + A + '-X POST localhost:8080/day/shortcut', keep=ST + '|^closed'), stop(keep=NOPE)],
                'Three ways to hand out an order, and two ways to close the day', keep=JAVA('Orders', 'OrderController'),
                notes={SRC + 'Orders.java': [('Optional<Order> mine', 'The caller is part of the question. In SQL: where id = ? and guest = ?'), ('@PostAuthorize', 'Runs the method first and then checks what it returned.'), ('@PreAuthorize', 'Checks before the method runs.'), ('this.closeTheDay()', 'From the object to itself, past the guard.')],
                       SRC + 'OrderController.java': [('/v1/orders/{id}', 'Asks for the number only.'), ('ResponseEntity.of', 'An empty Optional becomes 404.')]}),
    'web': boot(B_WEB, [mvn(), start(keep='Started'), curl('-i -c jar.txt localhost:8080/login', keep='^HTTP|^Set'), curl('-i -b jar.txt -c jar.txt localhost:8080/login -H "X-XSRF-TOKEN: $(grep XSRF jar.txt | cut -f7)" -d username=asha -d password=mango-7', keep='^HTTP|^Set-Cookie: J|^Loc'),
                        curl('-i -b jar.txt -X POST localhost:8080/orders', keep=ST), curl('-i -b jar.txt -X POST localhost:8080/orders -H "X-XSRF-TOKEN: $(grep XSRF jar.txt | cut -f7)"', keep=ST + '|^an order'),
                        curl("-i -X OPTIONS localhost:8080/orders -H 'Origin: https://app.example.com' -H 'Access-Control-Request-Method: POST'", keep='^HTTP|^Access'), curl("-i -X OPTIONS localhost:8080/orders -H 'Origin: https://other.example' -H 'Access-Control-Request-Method: POST'", keep='^HTTP|^Access|^Invalid'), stop(keep=NOPE)],
                'Login with a cookie, a second token, and two origins', keep=JAVA('SecurityRules'),
                notes={SRC + 'SecurityRules.java': [('formLogin', 'A login page and a session cookie.'), ('c.spa()', 'The CSRF check in the form that suits a page made with JavaScript.'), ('setAllowedOrigins', 'One exact address. Never a star together with cookies.'), ('setAllowCredentials(true)', 'The page may send its cookies along.'), ('setMaxAge', 'The browser may remember the answer for ten minutes.')]}),
    'door': boot(B_PROB, [shell(KEYCMD), mvn('package', keep='Tests run:.*Skipped: 0$'), tok('asha.jwt', 'asha', 'orders.write', '0', 'desk'), start(keep='Started'), curl('-i -X POST localhost:8080/orders', keep='^HTTP|^WWW|^Content-T|^{'), bearer('asha.jwt', '-X DELETE localhost:8080/menu/Idli', keep='^HTTP|^Content-T|^{'), stop(keep=NOPE)],
                 'Answers in one shape, and a test for the whole table', keep=JAVA('DoorAnswers') + ['src/test/java/com/example/desk/DoorTest.java'],
                 notes={SRC + 'DoorAnswers.java': [('header401 =', 'The class of Spring that writes the header WWW-Authenticate. We keep it and add a body.'), ('public void commence', 'Called for 401.'), ('public void handle', 'Called for 403.')],
                        'src/test/java/com/example/desk/DoorTest.java': [('@CsvSource', 'One line for each question at the door.'), ('jwt()', 'Puts a caller into the test, without a real token.')]}),
    'guard': boot({**B_PROB, SRC + 'SecurityRules.java': PRULES.replace('.requestMatchers(HttpMethod.GET, "/menu").permitAll()', '.requestMatchers("/menu/**").permitAll()')}, [shell(KEYCMD), mvn('test', fail=True, keep=r'^\[ERROR\]   DoorTest|^\[ERROR\] Tests run:.*Skipped: 0$', max=12)],
                  'The same test with the wide rule from the second part', keep=[]),
    'sol-role': boot(B_ROLE, [shell(KEYCMD), mvn(), tok('meera.jwt', 'meera', 'MANAGER', '0', 'desk'), start(keep='Started'), bearer('meera.jwt', '-X DELETE localhost:8080/menu/Idli', keep=ST + '|menu$'), stop(keep=NOPE)],
                     'A login service that sends roles', keep=[YML],
                     notes={YML: [('authorities-claim-name', 'Read this claim and not scope.'), ('authority-prefix', 'Put ROLE_ in front, so that hasRole finds it.')]}),
}
CODES['keyset'] = show('''spring:
  security:
    oauth2:
      resourceserver:
        jwt:
          issuer-uri: https://login.example.com
          audiences: desk
''', 'In production the service fetches the public keys itself', 'yaml')
CODES['cookie'] = show('''server:
  servlet:
    session:
      timeout: 30m
      cookie:
        secure: true
        same-site: lax
''', 'Settings for the session cookie', 'yaml')
CODES['secret'] = show('''spring:
  datasource:
    password: ${DB_PASSWORD}
''', 'A secret without a value in the file', 'yaml')

DG = {
    'token': {'t': 'Who talks to whom, and how often', 'w': 900, 'h': 330, 'mw': 540,
        'n': [['u', 20, 130, 170, 70, 'app of Asha', {'c': 1, 'sub': 'keeps the token'}],
              ['l', 360, 20, 200, 70, 'login service', {'c': 2, 'sub': 'has the private key'}],
              ['d', 360, 230, 200, 70, 'service desk', {'c': 3, 'sub': 'has the public key'}],
              ['o', 690, 230, 190, 70, 'service reports', {'c': 5, 'sub': 'has the public key'}]],
        'e': [['u', 'l', {'id': 'a'}], ['l', 'd', {'id': 'k'}], ['u', 'd', {'id': 'b'}], ['d', 'o', {'id': 'c'}]],
        'st': [[['u', 'l', 'a'], 'Asha logs in once. Only the login service ever sees her password.'],
               [['l', 'u', 'a'], 'It signs a token with its private key. The token says who she is, for which service, what she may do and until when.'],
               [['l', 'd', 'k'], 'At its start or with the first token, the desk fetches the public key. It can check signatures with it and not make any.'],
               [['u', 'd', 'b'], 'The app sends the token with each request. The desk checks it by itself, without asking the login service.'],
               [['d', 'o', 'c'], 'The desk may need another service. That service has its own checks, and a token made for the desk is not made for it.'],
               [['u', 'd', 'b'], 'After 15 minutes the token has run out. The app gets a 401 and asks the login service for a new one.']]},
}

PARTS = [
    part('door', '🚪', 'Who stands at the door: one starter closes everything', '''
<p>A small hotel in the hills has never locked its door. Everybody in the village is known. Then a road is built, and the owner hires a porter. The porter begins on Monday and has received no instructions. What does a good porter do? He lets nobody in. The cook complains, the guests complain, and before noon the owner writes a list: guests with a key may go to the rooms, the postman may go to the desk, the cellar is for staff. A bad porter would have let everybody in until the list was ready, and nobody would have complained. That is why his mistake would have stayed hidden.</p>
<p><b>Spring Security</b> is the good porter. You add one starter, write nothing, and your service is closed. The comparison ends at the memory of the porter. He knows a face after a week. Our porter forgets each visitor at once, because HTTP has no memory. Each request has to show again who it is.</p>
<h3>Two questions that sound alike</h3>
<p>At a door there are two questions. Who are you? This is <b>authentication</b>. And may you do that? This is <b>authorization</b>. The words look so similar that people mix them up in speech, in code and in error messages. Keep the order in mind. First the name, then the permission. A name without a permission is normal, for example a waiter who wants to delete a dish. A permission without a name exists only for what is open to everybody.</p>
<p>We take a small service for the desk of our restaurant. It shows the menu, takes orders, removes dishes and has a report of the day. Four addresses, and four different groups of people for them. In the pom.xml there is one new line. Watch what it does.</p>
[[bare]]
<p>The program started as usual, and it printed a password. Boot has made a user with the name <code>user</code> and a new random password at each start. It is meant for the first hour of development, and the line says so. Then we asked for the menu and got <b>401</b>, although nobody forbade the menu. The second request asks for an address that does not exist. You might expect 404. It is 401 again. A stranger does not even learn which addresses exist.</p>
<p>Look at the headers of the first answer. <code>WWW-Authenticate</code> says how one could log in. <code>X-Content-Type-Options: nosniff</code> forbids the browser to guess the type of a file. <code>Cache-Control: no-store</code> keeps private answers out of caches. <code>X-Frame-Options: DENY</code> forbids other pages to put yours into a frame. You get these protections without asking. A header <code>Set-Cookie</code> with a JSESSIONID is there as well, and we will need it when we talk about browsers.</p>
<h3>The row of guards</h3>
<p>The second start shows how it works inside. With more logging Spring Security prints its <b>filters</b>. You know filters from the chapter on REST. They stand in front of the DispatcherServlet, and each request passes them one by one. There are sixteen here. You do not have to learn them. Four are worth knowing by name.</p>
<ul>
<li><code>CsrfFilter</code> checks whether a changing request really comes from your own page.</li>
<li><code>BasicAuthenticationFilter</code> reads a name and a password from the header <code>Authorization</code>.</li>
<li><code>ExceptionTranslationFilter</code> turns a refusal into 401 or 403.</li>
<li><code>AuthorizationFilter</code> is the last one. It reads your rules.</li>
</ul>
<p>The order has a meaning. First somebody finds out who is calling, and the result is put into a place that belongs to this request, the <b>SecurityContext</b>. At the end somebody reads it and decides. The two do not know each other. That is why you can later replace the password by a token, and the rules stay the same.</p>
<div class="viz" data-viz="jsdoor"></div>
<p>Play it with Asha, who is a waiter and wants to delete a dish. Three guards let her pass, and then the rules stop her. Now choose nobody for the same request. The way is the same, but the answer is 401 and not 403. At last choose the wrong password with the menu. The menu is open to all, and still the answer is 401, because the guard for passwords comes earlier than the rules.</p>
<h3>Walk through one request by hand</h3>
<p>The request <code>DELETE /menu/Idli</code> comes in with the name asha and her password.</p>
<ol>
<li>The guard for passwords finds the header, looks up Asha and compares. It fits. The context now says asha, role WAITER.</li>
<li>The last guard looks for the rule for this address and finds: only MANAGER.</li>
<li>Asha is not a manager. An exception is thrown.</li>
<li>One guard further up catches it. The caller has a name, so a new login would change nothing. The answer is 403.</li>
</ol>
<p>Your controller was never called. This is the first big advantage. A method that is not reached cannot make a mistake. It also explains something from chapter 4. A <code>@RestControllerAdvice</code> works inside the DispatcherServlet, so it never hears of these two answers. We will repair that in the last lesson.</p>
<h3>401 and 403</h3>
<p>The names of the two status codes do not help. 401 is called Unauthorized and means: I do not know who you are. 403 is called Forbidden and means: I know who you are, and the answer is no. For the program on the other side the difference is practical. After 401 it should show the login or fetch a new token. After 403 a new login is useless, and an app that logs in again and again after a 403 turns in circles.</p>
<h3>What it costs, and what it does not do</h3>
<p>The filters themselves cost microseconds, which you will not notice. The check of a password costs much more, and there is a lesson about it. The real price is the time for learning. When something is refused, the answer is short on purpose, and a beginner sits in front of an empty 403. The line from above, <code>logging.level.org.springframework.security=debug</code>, then tells you which guard said no. Use it on your own computer and not in production.</p>
<p>A common wrong belief is that a service in the inner network needs no porter, since only friends are in there. Then one single machine with a problem is enough, and it may ask everybody everything. Treat each service as if it stood on the street. The other wrong belief is that the starter has now made the service safe. It has closed it. Which doors you open, and for whom, is your work, and it begins on the next page.</p>
''', kw=['Spring Security', 'authentication', 'authorization', 'SecurityFilterChain', 'filter chain', '401 Unauthorized', '403 Forbidden', 'generated security password', 'SecurityContext', 'AuthorizationFilter', 'ExceptionTranslationFilter', 'spring-boot-starter-security', 'security headers']),
    part('rules', '📋', 'Rules for addresses: the first one that fits', '''
<p>A swimming pool has a board at the gate. Line one: children under six swim free. Line two: on Mondays everybody pays half. Line three: all others pay five euros. The woman at the desk reads from the top and stops at the first line that fits. A child of four on a Monday swims free, because line one comes first. One day somebody writes a new line at the very top: on public holidays everybody may go in. It was meant for the park. Now the pool is free on holidays, the desk follows the board correctly, and nobody notices until the money is counted.</p>
<p>Rules in Spring Security are read in exactly this way, from the top, and the first one that fits decides. In one point the pool is kinder. There a person sits at the desk, and she would wonder one day. A program never wonders.</p>
<h3>Our four rules</h3>
<p>We want this. Everybody may read the menu. Whoever is logged in may order. Only a manager may remove a dish. And the report is for nobody at the moment, because we have not yet decided about it. This last sentence is the interesting one. What should happen with an address about which nobody has thought? The safe answer is closed. If somebody adds a new controller next month and forgets the rule, he gets a 403 in his first test and asks why. In the other direction nobody would ask.</p>
[[rules]]
<p>The bean of the type <code>SecurityFilterChain</code> replaces what Boot would have built. No generated password is printed any more, since we have our own people. Read the answers from the top.</p>
<p>The menu came without a login. The order without a name was refused with 401, and with Asha it worked. The controller received her as a <code>Principal</code> and wrote her name. Then Asha asked for the open menu with a wrong password and got 401. When she tried to remove a dish, the answer was 403, and for Meera, the manager, it was 200. At last even Meera got a 403 for the report. She is allowed to do much, but this address is not on the list, and the last line says no.</p>
<p>The last answer is worth a second look. A 403 for a manager feels like a mistake, and in a way it is one, because sooner or later somebody will need the report. But it is a mistake that shows itself. Meera calls you, you think for a minute about who may see the numbers of the day, and you add a line. The decision is made by a person at a moment when he is thinking about exactly this question. With an open last line the decision would have been made by nobody.</p>
<p>The list belongs to one more setting, <code>STATELESS</code>. It says that the service keeps no memory of a login between two requests. That suits a service that is used by programs. For a website with a login page you leave this line out, and then a session remembers the person.</p>
<h3>One word too wide</h3>
<p>Now a small change, as it happens in real projects. Somebody wants to open the pictures of the dishes too, under <code>/menu/pictures</code>. So he changes the first rule from <code>HttpMethod.GET, "/menu"</code> to <code>"/menu/**"</code>. Two stars mean everything below. Nothing else is touched, and the rule for managers is still there, directly underneath.</p>
[[bad]]
<p>A caller without any name has removed a dish. The rule for managers was not deleted. It was simply never read, because the line above fits already. The new rule does not name a method, so it is valid for DELETE too. Notice what is missing here: an error, a warning, a red line. The program started, all pages that people use every day work, and even more people are happy than before.</p>
<div class="viz" data-viz="jsrules"></div>
<p>First play the good list with <code>DELETE /menu/Idli</code> and no caller. The second rule fits and says no. Then choose the wide rule on top and play the same request. After that take the third list, in which the last line opens the rest, and ask with GET for <code>/reports/today</code>. Try addresses of your own. Before you press Play, say which rule will be the last one that is read.</p>
<h3>Walk through the list by hand</h3>
<p>Take the good list and <code>POST /menu</code>, which does not exist.</p>
<ol>
<li>Rule one wants GET. The request is a POST, so it does not fit.</li>
<li>Rule two wants DELETE and one more piece behind the slash. It does not fit.</li>
<li>Rule three wants <code>/orders</code>. It does not fit.</li>
<li>Rule four fits everything. It says no. Without a name the answer is 401, with a name 403.</li>
</ol>
<h3>Four habits</h3>
<ol>
<li><b>Narrow rules first, wide ones below.</b> A rule for one address stands above a rule for a whole tree.</li>
<li><b>Name the method</b> when you open something. GET for all rarely means DELETE for all.</li>
<li><b>Close with</b> <code>anyRequest().denyAll()</code> or at least <code>authenticated()</code>. Then a forgotten address is closed. Spring does not even start if a rule stands behind <code>anyRequest()</code>, because it could never be read.</li>
<li><b>Use the simple patterns.</b> There is also a way to write rules as regular expressions, and it is easy to get wrong.</li>
</ol>
<p>The last habit has a real story. In May 2022 the Spring team published the warning CVE-2022-22978 with the level high. Applications that used the class <code>RegexRequestMatcher</code> with a dot in the expression could be bypassed on some servers. The rule looked right to every reader. New versions repaired it. The lesson has two sides. Take the simplest tool that does the job, and update your libraries, because a gap that has been published is known to everybody.</p>
<h3>Roles and authorities</h3>
<p>What a caller may do is a list of words, his <b>authorities</b>. A <b>role</b> is such a word with <code>ROLE_</code> in front. <code>hasRole("MANAGER")</code> looks for <code>ROLE_MANAGER</code>, and <code>hasAuthority</code> looks for the exact word. If a rule never fits although the person has the role, the reason is almost always this prefix. The debug line shows the list of the caller.</p>
<h3>What it costs</h3>
<p>A list of rules is far away from the code it protects. With ten addresses you see everything on one screen, and this is a great advantage in a review. With two hundred the list gets long, and somebody will put a new line in the wrong place. Then group your addresses by their first piece, such as <code>/public</code> and <code>/admin</code>, so that few rules are enough. And one kind of question cannot be answered here at all. The rule sees the address <code>/orders/2</code>. It does not see to whom order 2 belongs. We come back to this.</p>
<p>A common wrong belief is that a page is protected when no link leads to it. Addresses are guessed, they stay in histories and logs, and programs try out thousands of them every day. A door without a sign is still a door.</p>
''', kw=['requestMatchers', 'authorizeHttpRequests', 'permitAll', 'denyAll', 'anyRequest', 'hasRole', 'hasAuthority', 'ROLE_ prefix', 'rule order', 'first match wins', 'deny by default', 'CVE-2022-22978', 'RegexRequestMatcher', 'InMemoryUserDetailsManager', 'Principal']),
    part('hash', '🔑', 'Passwords that you cannot read yourself', '''
<p>A school keeps the lockers of its pupils in the hall. The caretaker has a list with all the numbers of the locks, for the case that somebody forgets his. The list is in a drawer. One evening the drawer is open. Now 600 lockers are open, and because many pupils use the same number for the bicycle and the phone, more than the lockers are open. A better caretaker keeps no list. When somebody forgets his number, he gets a new lock. The caretaker can not betray what he does not know.</p>
<p>Passwords work in the same way. The best way to protect them is not to have them. What you store is something with which you can check a password and from which you cannot read it. The picture has a limit. With a lock somebody can only try slowly, with his fingers. A thief who has your table tries on his own machine, as fast as it can calculate. That is why the second half of this lesson is about time.</p>
<h3>A hash is a one way street</h3>
<p>A <b>hash function</b> turns a text into a value of fixed length. The same text always gives the same value, and nobody can calculate the way back. So you store the hash. At the login you hash what the person typed and compare. This sounds like the end of the story, but two holes are left.</p>
<p>The first hole: two people with the same password have the same hash. A thief sees at once which one is the most popular. And he can calculate the hashes of a million well known passwords once and then look up everybody. The remedy is a <b>salt</b>, a random value that is mixed into each password before the hashing and stored beside the result. It is no secret. It only makes sure that every row needs its own work.</p>
<p>The second hole: usual hash functions such as SHA-256 are made to be fast. A graphics card calculates billions of them in a second. For checking a download that is excellent, for passwords it is terrible. So for passwords one takes functions that are slow on purpose. <b>BCrypt</b> is one of them. It has the salt built in, and it has a setting for how slow it is, the <b>cost</b>.</p>
[[hash]]
<p>Line one and two are the same password, hashed twice. They look completely different, and that is the salt. Still the right password fits both, and the wrong one does not. Now read such a value from the left. <code>{bcrypt}</code> is a word from Spring that names the method. <code>$2a$</code> is the version of BCrypt, <code>10</code> is the cost, then come 22 characters of salt, and the rest is the result. Everything that is needed for checking is in the value itself.</p>
<p>The last four lines show the price. From cost 8 to 10, from 10 to 12 and from 12 to 14 the time grew to about four times as much. Each single step doubles it. The cost is the power of two for the number of rounds: 2 to the power of 10 is 1,024 rounds, and 2 to the power of 14 is 16,384. When you build this page yourself, you will get other milliseconds and the same factors.</p>
<div class="viz" data-viz="jshash"></div>
<p>Play it with the values that are there. Then raise the cost to 14 and look at both sides, at your processor and at the thief. After that keep the cost and raise the logins to 200. You will see where the limit comes from. It is not the thief who sets it, but your busiest second.</p>
<h3>Calculate it by hand</h3>
<p>Suppose one hash takes 60 ms on your machine, and a thief has the table of 10,000 people and a list with the 1,000 most popular passwords. He owns one machine like yours.</p>
<ol>
<li>For one person he needs 1,000 × 60 ms = 60 seconds.</li>
<li>For all he needs 10,000 × 60 seconds = 600,000 seconds. This is about seven days.</li>
<li>With a fast hash without salt he would calculate the 1,000 values once and compare. That is finished before you have read this line.</li>
</ol>
<p>Seven days are not for ever. And with ten machines it is less than a day. So the slow hash does not make bad passwords good. It buys time, in which you can notice the loss, warn people and make them choose new ones. Against a long password that is on no list he has no chance in either case.</p>
<h3>The word in front</h3>
<p>Why does Spring write <code>{bcrypt}</code>? Because one day you will want another method. The <b>delegating encoder</b> reads this word and picks the right method for each row. New passwords are made with the new method, old ones are still checked with the old one. At a successful login you have the password in your hand for a moment. If <code>upgradeEncoding</code> says yes, as in line 5, you hash it again with the new setting and store it. With an account service for a database, Spring can do this for you if you provide a <code>UserDetailsPasswordService</code>. So the table becomes stronger while people simply log in.</p>
<p>The current advice of OWASP, a well known foundation for the security of web applications, names Argon2id as the first choice for new systems, and BCrypt with a cost of at least 10 where that is not available. Spring has an encoder for Argon2 as well, which needs one more library. For most teams BCrypt with a good cost is a decent beginning. Homemade methods are not.</p>
<p>Line 6 shows a limit that surprises many. BCrypt reads only 72 bytes, and Spring refuses anything longer. 72 bytes are not always 72 letters, since letters of many languages take two or three bytes. Check the length when a password is chosen, and say it in a friendly way.</p>
<h3>What it costs at the door</h3>
<p>The slowness meets you too. Here the service from the last lesson is asked four times, and only the status and the time are printed.</p>
[[login]]
<p>The first request is slower because Java is still warming up. After that each one takes the time of one hash. A login once a day does not matter. But with HTTP Basic the password comes with <b>every</b> request, so you pay it every time. A page that loads 20 things would cost more than a second of pure hashing. This is one reason why people log in once and then show something cheaper, a session or a token.</p>
<p>Compare the last two lines as well. The name in the fourth request does not exist, and the answer took about as long as for a wrong password. Spring calculates a hash in this case too, although there is nothing to compare. Otherwise a stranger could measure which names exist. For the same reason your own message must not say that the name is unknown. Say that name or password is wrong.</p>
<h3>What a hash does not do</h3>
<p>It does not stop somebody from trying passwords at your front door. For that you need a limit on attempts for each account and each address, and a message to the person when something looks strange. A second factor helps most of all. A widespread wrong belief is that one should encrypt passwords. Whoever encrypts has a key, and whoever steals the table will look for the key. The best decision of all may be to have no passwords. Let a login service do it, whose people think of nothing else all day. That is the next lesson.</p>
''', kw=['password hashing', 'BCrypt', 'BCryptPasswordEncoder', 'salt', 'cost factor', 'work factor', 'DelegatingPasswordEncoder', '{bcrypt}', 'upgradeEncoding', 'Argon2id', 'OWASP password storage', '72 bytes', 'HTTP Basic', 'user enumeration', 'PasswordEncoder']),
    part('token', '🎫', 'A signed pass: JWT and the resource server', '''
<p>At a festival you show your identity card once, at the entrance. You get a wristband. It has a colour for the area, the date of the day and a seal that only the entrance can press. Later you stand in front of the stage. The guard there does not phone the entrance. He looks at the seal, the date and the colour, and it takes him two seconds. With 20,000 guests this is the only way it can work.</p>
<p>A <b>token</b> is such a wristband. You log in once at a <b>login service</b>, which is the only one that ever sees your password. It gives you a small text with a signature. With each request you show this text, and each service can check it alone. In our language a service that accepts such tokens is called a <b>resource server</b>. The comparison has a gap that you must know. A wristband sits on one wrist. A token is a text, and whoever has a copy is you. For this reason it is only sent over HTTPS, it is never written into a log, and it lives for a short time.</p>
<h3>Three pieces with a dot between them</h3>
<p>The usual format is the <b>JWT</b>, a JSON Web Token. It has three pieces. The first says how it is signed. The second holds the <b>claims</b>, the statements about the person. The third is the signature. The first two are only written in Base64, a way to write any bytes with harmless letters. That is no encryption. Everybody who holds the token can read it, so no secrets belong in there.</p>
<p>For the signature one uses a pair of keys. With the <b>private key</b> one can sign, and only the login service has it. With the <b>public key</b> one can check a signature and nothing else. Each service may have it, and it is no disaster if somebody copies it. The signature is calculated from the exact text. If a single letter changes, it does not fit any more.</p>
<div class="viz" data-viz="flow" data-k="token"></div>
<p>Step through it and count the arrows to the login service. Asha needs it once at the beginning and once again after 15 minutes. All requests in between go directly to the desk. If the login service is down for five minutes, most people notice nothing.</p>
<h3>Our service learns to read passes</h3>
<p>For this we change three things. The starter is now <code>spring-boot-starter-security-oauth2-resource-server</code>. In the settings we say where the public key is and for whom the tokens have to be made. And in the rules <code>httpBasic</code> gives way to <code>oauth2ResourceServer</code>. The rest of the list stays as it was. So that you can see everything on your own computer, a small Java program plays the login service. In real life you do not write this part yourself.</p>
[[jwt]]
<p>First we made a pair of keys, then two tokens. The line in the middle shows the claims of Asha, which anybody can read like this. <code>iss</code> is the issuer, <code>aud</code> the audience, that is the service for which it was made. <code>sub</code> is the person, and <code>scope</code> says what the token is good for. <code>iat</code> and <code>exp</code> are the times of birth and end, counted in seconds since 1970. Subtract them, and you get 900 seconds. These are the 15 minutes.</p>
<p>Then the order went through, and the controller greets asha as before. It does not know that there is no password any more. Removing a dish was refused, and the header says why: <code>insufficient_scope</code>. Meera has a token with <code>menu.write</code>, and for her it worked. Notice how the word from the token became a permission. Spring splits the claim <code>scope</code> at the spaces and puts <code>SCOPE_</code> in front of each word.</p>
<h3>Passes that must not work</h3>
<p>A lock is tested with the wrong key. So we show our own service five tokens that are not in order. Two of them are made by a script that changes the text of a token as a dishonest guest would do.</p>
[[false]]
<p>The first one surprises most people. The token was made exactly 15 minutes ago, so it has run out, and the answer is 200. Spring allows a tolerance of 60 seconds, because the clocks of two machines never agree completely. The second one is 20 minutes old and is refused, with the time in the message. The third is fresh and correctly signed, but made for another service with the name shop. Without the line <code>audiences</code> in the settings it would be accepted, and a small unimportant service could go shopping with your tokens. Do not leave this line out.</p>
<p>In the fourth, Asha has given herself more rights. The text changed, the signature did not, and the service says <code>Invalid signature</code>. The fifth claims that it needs no signature. It says <code>none</code> as its method, and Spring answers that this method is not supported. In 2015 Tim McLean described that several libraries for JWT believed this word. They read in the token how the token should be checked. So the guest told the guard which seal to look for. The rule since then: the service decides about the method and never the token.</p>
<div class="viz" data-viz="jstoken"></div>
<p>Play the correct token first and count five green lines. Then change one thing at a time. Set the minutes to 15, 16 and 20. Write shop as the audience. Remove the signature. At last give it the scope orders.write. In this last case the answer is 403 and not 401, because everything about the person is true, only this door is not hers.</p>
<h3>In production</h3>
<p>A key in a file is fine for learning. In reality the login service changes its keys from time to time, and your service has to notice. So you give the address of the issuer, and Spring finds the public keys there, fetches them and looks again when a token names a key that it does not know yet.</p>
[[keyset]]
<p>With this setting the claim <code>iss</code> is checked as well. In our example with the file it was not. The login service itself can be a product that you run, such as Keycloak, or a service that you rent. Your code looks the same in all cases, because they all speak the same standards, OAuth 2.0 and OpenID Connect.</p>
<h3>The price of not asking</h3>
<p>The strength is also the weakness. The desk does not ask the login service, so it does not hear when Asha has left the company at ten past nine. Her token is valid until it ends. With 15 minutes that is mostly bearable. With a token that lives for 30 days it is not. So make them short, and let the app fetch a new one with a <b>refresh token</b>, at a place where somebody does check. If you need an immediate end, for example in a bank, then ask each time or keep a list of blocked tokens. That is slower, and it is a fair price.</p>
<p>How do you notice trouble? Count the 401 answers. A steady small number is normal, since tokens run out all day. A sudden wave after a change of the keys means that a service has not fetched the new one. A wave from one address means that somebody is trying.</p>
<p>A common wrong belief is that JWT is more modern than a session with a cookie and therefore better. For one website with one server a session is simpler, and you can end it at any moment. Tokens pay off when several services or apps have to believe the same login. In the chapter on authentication in the System Design course you find the same question from the view of a whole system.</p>
''', kw=['JWT', 'JSON Web Token', 'OAuth 2.0', 'OAuth2 resource server', 'bearer token', 'public key', 'private key', 'RS256', 'alg none', 'aud claim', 'exp claim', 'clock skew', 'issuer-uri', 'JWKS', 'refresh token', 'SCOPE_ prefix', 'insufficient_scope', 'Keycloak', 'token revocation']),
    part('owner', '🧳', 'Whose suitcase is it: permission for one row', '''
<p>At the left luggage office of a station you hand over a paper with a number and get a suitcase. The man at the counter checks that you have paper at all. He does not check whether the number is yours. Everybody behind the counter is satisfied, because all people have paper. Then somebody writes a 7 where a 1 was. The man brings suitcase 7. He was polite, he was quick, and he followed his rule. The rule was wrong.</p>
<p>In web services this is the most ordinary of all serious mistakes. The caller is logged in, the address is allowed, and the number in the address belongs to somebody else. The security world calls it <b>IDOR</b>, an insecure direct object reference, or broken object level authorization. The luggage has one advantage over our data. The owner notices in the evening that it is gone. A copied record is still in its place, and nobody misses it.</p>
<h3>Why the list of rules cannot help</h3>
<p>In the second lesson we wrote rules for addresses. <code>/orders/1</code> and <code>/orders/2</code> look the same to them. To know that order 2 belongs to Ravi, somebody has to look into the data. So this check belongs to the place where the data is loaded, and it has to be written by you. No library can guess it. That is why it is forgotten so often. A missing login stands out in the first test. A missing check for the owner never stands out, because everybody tests with his own orders.</p>
<p>A real case shows the size. In 2019 a journalist told the American insurance company First American that documents of its customers were open on the net. The company used links with a document number. The authority of New York wrote later that a test inside the company had found the problem months before: one replaced the number in the address and saw the documents of others, without a login. The American stock exchange authority speaks of more than 800 million images, going back to 2003.</p>
<h3>Three answers to the same question</h3>
<p>Asha asks for order 2, which belongs to Ravi. We have written the method three times.</p>
[[own]]
<p>The first version handed Ravi's order to Asha. The answer was a normal 200. No log contains an error, and no alarm rings.</p>
<p>The second version uses <b>method security</b>. The annotation <code>@EnableMethodSecurity</code> switches it on, and then you may write a condition at a method. <code>@PostAuthorize</code> runs the method, looks at what comes out, and decides whether it may leave. In the condition <code>returnObject</code> is the order and <code>authentication.name</code> is the caller. Asha got 403.</p>
<p>The third version has no condition at all. It searches for an order with this number <b>and</b> this guest. For Asha there is none, so the answer is 404. Look at the next line. Order 3 does not exist at all, and the answer is the same 404. With the second version Asha learns that an order 2 exists. With the third she learns nothing. Her own order 1 arrives as it should.</p>
<div class="viz" data-viz="jsowner"></div>
<p>Start with Asha, number 2 and only logged in. Then change the protection twice and compare the last line. Take number 9, which does not exist, and compare again. At last play Meera, the manager, who may see everything. Which protection would you choose for a bank, and which for a list of public events?</p>
<h3>The third way in practice</h3>
<p>I recommend the search with the name wherever it is possible. In chapter 5 you wrote repositories. There it is a single method name.</p>
<ol>
<li>You had <code>findById(id)</code>, and every caller had to remember the check.</li>
<li>Now you write <code>findByIdAndGuest(id, guest)</code>. The database compares both.</li>
<li>For lists it is <code>findByGuest(guest)</code>, and never all rows with a filter in the browser.</li>
<li>For changes the condition goes into the update as well: <code>where id = ? and guest = ?</code>. If the number of changed rows is 0, the answer is 404.</li>
</ol>
<p>And the name of the guest always comes from the <code>Principal</code> or from the token. It never comes from the address or from the body of the request. A field <code>"guest": "ravi"</code> in the JSON is a wish and no proof.</p>
<p>Some people propose to use long random numbers, so that nobody can guess them. That is good as a second fence. But such addresses end up in emails, in histories and in logs. A number that is hard to guess is no permission.</p>
<h3>Conditions at methods, and the back door</h3>
<p><code>@PreAuthorize</code> checks before a method runs. In the example <code>closeTheDay</code> is only for managers. Asha got 403 at the address <code>/day/close</code>, and this although the rule for addresses would have let her in. This second fence is useful, because a method can be reached on several ways, from a controller, from a timer or from a message.</p>
<p>Now read the last request. Under <code>/day/shortcut</code> Asha closed the day. The method <code>shortcut</code> has no condition, and it calls <code>this.closeTheDay()</code>. You know this trap from <code>@Transactional</code>. The guard sits in the proxy, which is a wrapper around the object. Whoever is already inside calls past it. The annotation is still in the code, everybody sees it in the review, and it does nothing. The remedy is the same as in chapter 5: put the guarded method into another bean, and put the condition on every method that is called from outside.</p>
<p>Without the annotation <code>@EnableMethodSecurity</code> all these conditions are silent decoration too. A test that expects a 403 is the only thing that shows it.</p>
<h3>Cost, and when not</h3>
<p><code>@PostAuthorize</code> works after the method. If the method changes something, the change has already happened when the check says no, so use it only for reading. Conditions in quotation marks are not checked by the compiler, and a typing mistake appears only when the line runs. Keep them short. If a rule needs more than one line, write a method in Java and call it. For shared things, such as a table with four guests, owner is not the right word. Then you need a table that says who may do what, and the search joins it.</p>
<p>A common wrong belief says: our app does not show the orders of others, so all is well. The app is not the only one who can send requests. Everybody can do what we do here with curl. What is not checked on the server is not checked.</p>
''', kw=['IDOR', 'broken object level authorization', 'BOLA', 'method security', '@PreAuthorize', '@PostAuthorize', '@EnableMethodSecurity', 'returnObject', 'ownership check', 'findByIdAndGuest', 'self invocation', 'First American', '404 instead of 403', 'random ids']),
    part('browser', '🌐', 'The helpful browser: cookies, CSRF and CORS', '''
<p>An old gentleman has a very loyal servant. When the servant enters the bank, he always shows the seal of the house, without being asked. One day a stranger gives the servant a letter and says: please take this to the bank. The servant goes, shows the seal, and hands over the letter. In it is an order to pay. The bank sees the right seal and pays. The servant did not lie, and the bank did not make a mistake with the seal. The trouble is that a seal shown out of habit says nothing about who wrote the letter.</p>
<p>The servant is your browser, and the seal is the cookie. In one respect the real browser is a bit better than the servant. It has learned some rules over the years, and we will use them. But you should know the problem, because the rules do not cover everything.</p>
<h3>Cookies go along by themselves</h3>
<p>After a login with a form, the server creates a <b>session</b>. It is a small note in the memory of the server: this number belongs to asha. The number goes to the browser as a cookie. From now on the browser adds the cookie to <b>every</b> request to this address. That is comfortable. You do not have to write any code for it.</p>
<p>Every request means also those that another page causes. Asha is logged in at our shop. In a second tab she opens a page with funny pictures. This page contains a form that is sent by itself, and its target is our shop. The browser adds the cookie. The shop sees Asha and takes the order. This is called <b>CSRF</b>, cross site request forgery. The foreign page cannot read the answer, but the order is placed.</p>
<h3>A second secret that does not go along</h3>
<p>The defence uses a difference. The browser sends cookies by itself, but it never lets a foreign page <b>read</b> them. So the server gives a second random value. Your own page reads it and puts it into a header. The foreign page cannot do that. When a changing request comes without the value, the server refuses it. Spring Security does this without being asked for POST, PUT, PATCH and DELETE. For pages that are built with JavaScript there is the short setting <code>csrf(c -> c.spa())</code>.</p>
[[web]]
<p>Follow it from the top. With the login page came a cookie <code>XSRF-TOKEN</code>. It does not have the word HttpOnly, because the script of our page must be able to read it. After the login came the JSESSIONID, and this one is HttpOnly. No script can read it, not even our own.</p>
<p>Now the two orders. The first had the session cookie and still got 403. This is exactly the request of the foreign page: a valid login and no second value. The second order copied the value into the header <code>X-XSRF-TOKEN</code>, and it was accepted. If you write a page in JavaScript and all your POST requests answer 403 while GET works, you have found the reason.</p>
<div class="viz" data-viz="jsbrowser"></div>
<p>Begin with the foreign form, the cookie and no protection. Asha buys something without knowing it. Switch on the CSRF check and play again. Then switch it off and take SameSite. At last choose the token in the header instead of the cookie, without any protection. The foreign page fails, because nobody adds this header by itself. This is the reason why we could switch off the check in the lessons before.</p>
<h3>When may I switch it off</h3>
<p>You will find <code>csrf.disable()</code> in a thousand examples on the net, often to make a 403 disappear. The rule is simple. Does the browser send the proof of login by itself, as a cookie or with HTTP Basic? Then leave the check on. Does your own code put it into a header each time? Then the check is not needed. A service that only talks to other services does not need it either. If a JWT is in a cookie, it is a cookie, and the check stays on.</p>
<p>The browser helps with <b>SameSite</b>. A cookie with <code>SameSite=Lax</code> is left out when another site sends a POST. Set it together with <code>secure</code>, which sends the cookie only over HTTPS.</p>
[[cookie]]
<p>Take both, the cookie setting and the check. SameSite looks at the site and not at the exact address, so a forgotten page under another name of your own domain counts as a friend. And it does not protect a GET that changes something. For this reason a GET must never change anything, which you know from the chapter on REST.</p>
<h3>CORS is something else</h3>
<p>The second topic is often thrown into the same pot. Browsers have a basic rule: a script may read answers only from the address its page came from. Scheme, name and port together are the <b>origin</b>. If your page is at <code>https://app.example.com</code> and your service at another name, the browser refuses. With <b>CORS</b>, cross origin resource sharing, your server says which other origins may read its answers. So CORS does not close a door. It opens one.</p>
<p>For many requests, for example with JSON, the browser asks before it sends anything. This question has the method <code>OPTIONS</code> and is called <b>preflight</b>. You see two of them in the output. For our own app the answer was 200, with a list of what is allowed. For the other origin it was 403 with the words <code>Invalid CORS request</code>, and a browser would stop here.</p>
<p>The settings must be known to Spring Security, with <code>cors(...)</code> and the bean. If you write only <code>@CrossOrigin</code> at a controller and forget the filter chain, the preflight gets a 401, because it never carries a login. This is the classic hour of confusion for beginners.</p>
<h3>What each of them does not do</h3>
<p>CORS is a rule for browsers. A program such as curl does not ask, and it sends what it likes. So CORS is no protection for your data, and it is no protection against CSRF. A simple form needs no preflight at all. The other way round, the CSRF check does not allow a foreign page to read anything.</p>
<p>The dangerous repair is the star. Somebody has a red message in the browser, finds an answer on the net and allows every origin, with cookies. Spring refuses the star together with <code>allowCredentials</code> when the first request arrives. Some people then write code that sends back any origin that asks. Now every page on the internet may read what Asha can read. Write the exact addresses, one by one. For your computer at home add <code>http://localhost:5173</code> in a profile for development.</p>
<p>Both checks cost almost nothing. A preflight costs one more trip over the network, and with the ten minutes of <code>maxAge</code> it is rare. What they cost is patience, because the messages appear in the console of the browser and not in the log of your server. Look there first.</p>
''', kw=['CSRF', 'cross site request forgery', 'CORS', 'preflight', 'OPTIONS', 'same origin policy', 'SameSite', 'HttpOnly', 'JSESSIONID', 'XSRF-TOKEN', 'X-XSRF-TOKEN', 'csrf.spa()', 'csrf.disable()', 'CorsConfigurationSource', 'Invalid CORS request', 'allowCredentials', 'formLogin', 'session cookie']),
    part('answers', '🧪', 'Clear answers, tested rules and secrets that stay secret', '''
<p>A night watchman walks through a factory. He does not trust that the doors are locked because they were locked yesterday. He presses every handle, every night, and makes a cross on a sheet. It is a boring job. In twenty years he found perhaps thirty open doors. Each time somebody had only carried something out for a moment and meant well.</p>
<p>The rules of your service are such doors. They are correct today, because you have just thought about them. In half a year a colleague will change a line, as in the lesson about the wide rule. This lesson gives you the watchman, and he is faster than the one in the factory. He presses all handles in some seconds, and he does it at each build. What he cannot do is find a door that is not on his sheet. So the sheet is the important part.</p>
<h3>First the answers</h3>
<p>In chapter 4 all errors got one shape, the ProblemDetail. Only 401 and 403 were missing, because the filters answer them before your advice class is reached. The body was empty, or it had another shape. A client then needs two ways to read errors. For the repair Spring Security has two small interfaces. An <code>AuthenticationEntryPoint</code> writes the 401, and an <code>AccessDeniedHandler</code> writes the 403. Our class does both.</p>
[[door]]
<p>The line of Maven says that nine tests ran and none failed. We will look at them in a moment. Below you see the two answers. Both have the type <code>application/problem+json</code>, a status and a sentence for people. The header with the technical reason is still sent, because we call the original classes of Spring first.</p>
<p>Look at what the sentences do not say. They do not name the missing role, they do not say whether the dish exists, and they do not contain the text of an exception. The person outside learns what he can do next. The person inside, who has to find a mistake, reads the log. Never swap these two readers.</p>
<h3>The table as a test</h3>
<p>Now the sheet of the watchman. The test has one line for each question: which method, which address, who, and which status we expect. There is <code>nobody</code>, there is a caller with one scope, and there is one with the other. The helper <code>jwt()</code> comes from the library <code>spring-security-test</code>. It puts a caller into the request without a key and a signature. So this test checks your rules and not the tokens.</p>
<p>The most valuable lines are those that expect a refusal. Everybody notices when an allowed thing does not work, because somebody complains. Nobody complains about a door that is open. Read the last line too. It asks for an address that does not exist and expects 401. With it you test that the last rule is closed.</p>
<p>Does the watchman find something? We put the wide rule from the second lesson into this project and change nothing else.</p>
[[guard]]
<p>Maven stops. Two lines of the table fail, both with DELETE. For nobody the test expected 401, for the waiter with orders.write 403, and both requests went through. The message names the address, and the release does not leave the house. Compare this with the real run in the second lesson, where the same mistake started without a word. This is the whole benefit of such a test, and it cost eight lines.</p>
<h3>How to fill the sheet</h3>
<ol>
<li>Write all addresses of your service one below the other. With 12 addresses and 3 kinds of callers there are 36 questions.</li>
<li>For each address test at least the best forbidden case, that is the caller who is just not allowed.</li>
<li>For data that belongs to somebody, test with two people. Asha asks for the order of Ravi and must get 404.</li>
<li>Whoever adds an address adds its lines in the same change.</li>
</ol>
<h3>Secrets</h3>
<p>A service has a password for the database, perhaps a private key and access to a payment service. None of them belongs into the code or into the repository. Git forgets nothing. If a password was in one commit and you delete it in the next one, it is still in the history, and everybody who has a copy can read it. In such a case only one thing helps: make a new password and make the old one invalid. Removing the line is only tidying up.</p>
[[secret]]
<p>There is no value after the name. If the variable is missing, the program does not start and says which name it could not find. That is much better than a default like <code>admin</code>, with which it would start everywhere. In chapter 5 we had a default for your own computer. In production leave it out. On servers the values come from the platform, for example as a file that only this service can read, or from a program that keeps secrets. Private keys such as our <code>private.pem</code> go into <code>.gitignore</code> before they are made.</p>
<p>The second leak is the log. Do not print the header <code>Authorization</code>, no cookies and no complete request bodies. A log is read by many people and is kept for a long time. If you have to recognise a token, print the name of the person and the last characters of its id.</p>
<h3>Things outside of your code</h3>
<p>Some protections are not in Java. All traffic runs over HTTPS. Attempts to log in are limited, mostly at the gateway in front of your services. Libraries are updated, and that is more important than it sounds. You have seen the warning about the regular expressions. With the parent of Spring Boot it is one number in the pom.xml, and with your tests you dare to change it. The endpoints of Actuator get rules too. Health may be open, and the others may not.</p>
<h3>Cost and limits</h3>
<p>Our nine tests need some seconds, because the whole program is started once for all of them. The table has to be maintained, and with 200 addresses it becomes long. That is a good moment to ask whether all of them are needed. And a green table does not prove that a service is secure. It proves that the doors you thought of are closed. For the others you need a second pair of eyes, for example a review by somebody who did not write the code, and once a year perhaps people who search for gaps as a profession.</p>
<p>A common wrong belief is that security is a phase before the release. It is more like brushing your teeth. A little each day, and it is dull. Whoever does it all at once in one night in December does not get the same result.</p>
''', kw=['ProblemDetail 401', 'AuthenticationEntryPoint', 'AccessDeniedHandler', 'spring-security-test', 'MockMvcTester', 'jwt() post processor', 'authorization matrix test', 'secrets management', 'environment variables', 'git history secret', 'rotate credentials', 'logging tokens', 'dependency updates', 'Actuator security', 'rate limiting login']),
    part('lab', '🧫', 'Hands on lab, assignments and solutions', '''
<p>In this lab you put a porter in front of your own service, check him with wrong passes and write the sheet for the watchman. Plan about 80 minutes. You need JDK 25, curl and <code>openssl</code>. On macOS and Linux openssl is normally there. On Windows it comes with Git, so open Git Bash and use it for all commands of this chapter. Check it with <code>openssl version</code>. Try the wrong tokens and wrong requests only on services that belong to you.</p>
<div class="lab"><p><b>Lab: hire a porter.</b></p>
<ol>
<li>Generate a project at start.spring.io with Spring Web and Spring Security, artifact <code>desk</code>, Java 25. Write the MenuController.</li>
<li>Start it without rules. Log in with <code>curl -u user:PASSWORD localhost:8080/menu</code> and the password from the log.</li>
<li>Write the four rules and the two people. Ask all four addresses as nobody, as Asha and as Meera. Write a table with 12 results, first as a guess and then with curl.</li>
<li>Make the first rule wide, repeat the DELETE without a name, and repair it.</li>
<li>Switch on the debug log for security and find the line that tells you which rule was used.</li>
<li>Change to the resource server. Make keys with the two openssl commands and tokens with Issuer.java. Repeat your table.</li>
<li>Wait until a token has run out, or make an old one with the third argument. Read the header of the answer.</li>
<li>Write the test with the table. Then break one rule on purpose and see whether the test notices.</li>
</ol></div>
<h3>Assignments</h3>
<p>Try each one before you open its solution. The programs in the solutions were run for this page.</p>
<div class="assign">
<div><b class="lv">Easy</b>Which status is right? Nobody sends an order. A waiter opens the page for salaries. A caller sends a token from yesterday. A logged in guest asks for an order of somebody else. A form is sent with a valid session and without the CSRF value.
<details class="sol"><summary>Solution</summary><p>401, 403, 401, 404 and 403. In the first and the third case nobody is known, since a token that has run out proves nothing. The waiter is known and not allowed. For the foreign order 403 would be correct too, but 404 does not tell that the order exists. The last case is refused by the guard for CSRF, although the login is fine. It is tempting to answer 401 whenever something is refused. Then every app sends its people to the login, and they come back to the same closed door.</p></details></div>
<div><b class="lv">Medium</b>Your company has a login service that does not send <code>scope</code>. Its tokens have a claim <code>roles</code> with a list such as <code>["MANAGER"]</code>. Make <code>hasRole("MANAGER")</code> work with it.
<details class="sol"><summary>Solution</summary>[[sol-role]]<p>Two settings are enough. The first names the claim, and the second says what is put in front of each word. <code>hasRole</code> looks for <code>ROLE_MANAGER</code>, and now this word exists. It would be tempting to write <code>hasAuthority("SCOPE_MANAGER")</code> until it works. That works as well if you change only the first setting, but the next reader will look for a scope that nobody ever gave. If the claim is nested deeper, you need a bean of the type <code>JwtAuthenticationConverter</code>.</p></details></div>
<div><b class="lv">Medium</b>A list at <code>GET /orders?guest=asha</code> returns all orders of the guest in the address. The rule for the address says <code>authenticated()</code>. What is wrong, and how do you repair it for guests and for managers?
<details class="sol"><summary>Solution</summary><p>Everybody who is logged in can write another name into the address. The rule sees only that somebody is logged in. For guests the parameter has to go, and the name comes from the <code>Principal</code>: <code>findByGuest(who.getName())</code>. Managers get their own address, for example <code>/admin/orders?guest=asha</code>, with <code>hasRole("MANAGER")</code> in the list. It is tempting to compare the parameter with the name and to go on. That is correct too, but then there is a parameter that may only have one value, and the next colleague will ask what it is for and remove the comparison.</p></details></div>
<div><b class="lv">Hard</b>A team keeps its JWT in a cookie with HttpOnly, so that no script can read it. Somebody has written <code>csrf.disable()</code> with the comment: we use tokens. Is that right?
<details class="sol"><summary>Solution</summary><p>No. What counts is not the format of the proof but who sends it. A cookie goes along by itself, also when a foreign page causes the request. That there is a JWT in it changes nothing. HttpOnly protects from being read and not from being sent. So the CSRF check has to stay on, and SameSite comes on top. It is tempting to rely on SameSite alone. It is a good fence, but it does not count pages under other names of the same domain as foreign.</p></details></div>
<div><b class="lv">Hard</b>A service has 300 logins in its busiest second and four processor cores. One BCrypt hash at cost 10 takes 60 ms. Somebody wants to raise the cost to 12. Calculate and advise.
<details class="sol"><summary>Solution</summary><p>At cost 10 the work is 300 × 60 ms = 18 seconds in each second, so 18 cores would be busy. The four cores can already do only 4 / 0.06, which is about 66 logins in a second. At cost 12 it would be 240 ms for each and about 16 logins in a second. So the present state is a problem already. Find out first whether these are real logins. Very often it is HTTP Basic, with which each request carries the password. Then change to sessions or tokens, and perhaps one real login in a second is left. After that cost 12 is no problem. It is tempting to lower the cost. That repairs the load and makes the table weaker for everybody, for ever.</p></details></div>
</div>
<h3>What you take with you</h3>
<p>First the name and then the permission, 401 and then 403. Rules are read from the top, so write narrow ones first and close the rest. Store no passwords that you could read. A token is believed only when method, signature, time and audience are right. Ask for each row to whom it belongs, best of all in the search itself. Cookies need the CSRF check. And test the refusals, because nobody complains about an open door. In the next chapter you test a whole service, with a real database that lives only for the test.</p>
''', kw=['security lab', 'assignments', 'solutions', 'authorities-claim-name', 'authority-prefix', 'roles claim', 'JwtAuthenticationConverter', 'JWT in cookie', 'openssl genpkey', 'bcrypt capacity']),
]

INFO = {'title': 'A good porter lets nobody in until there is a list', 'panels': [
    panel([['e', '📋'], ['t', 'anyRequest().denyAll()', {'b': 1, 'size': 9}]], 'Rules', 'The first one that fits.', 'Close the rest.'),
    panel([['e', '🔑'], ['t', '{bcrypt}$2a$10$...', {'b': 1, 'size': 10}]], 'Passwords', 'Slow, with a salt.', 'Nobody can read them.'),
    panel([['e', '🎫'], ['t', 'alg, sig, exp, aud', {'b': 1, 'size': 10}]], 'The pass', 'Checked with a public key.', 'Short, because it stays valid.'),
    panel([['e', '🧳'], ['t', 'id = ? and guest = ?', {'b': 1, 'size': 10}]], 'The owner', 'Logged in is not enough.', 'Ask for each row.')],
    'remember': 'Who are you comes before may you do that: 401, then 403. Rules are read from the top and the last line closes the rest. A token counts only if method, signature, time and audience fit. Put the caller into the search. Cookies go along by themselves, so they need the CSRF check. Test above all what must be refused.'}

REAL = [
    ['📄', 'First American, 2019', 'Links with a document number worked with other numbers too, without a login. The authority speaks of more than 800 million images, and a test inside the company had found it months before. <a href="https://www.sec.gov/news/press-release/2021-102">SEC, press release 2021-102</a>'],
    ['🎫', 'JWT libraries, 2015', 'Several libraries let the token itself say how it should be checked, and accepted the method none. Tim McLean described it, and the libraries were repaired. <a href="https://auth0.com/blog/critical-vulnerabilities-in-json-web-token-libraries">Critical vulnerabilities in JSON Web Token libraries</a>'],
    ['📋', 'Spring Security, May 2022', 'A rule written as a regular expression with a dot could be bypassed on some servers. The remedy was an update. The usual simple patterns are another class. <a href="https://spring.io/security/cve-2022-22978">CVE-2022-22978</a>'],
]

SAY = [
    say('top', 'Welcome', 'Welcome to Spring Security. You will close every door first, and then open the right ones.',
        'Spring Security में स्वागत है। पहले सारे दरवाज़े बंद करेंगे, फिर सही दरवाज़े खोलेंगे।',
        'Spring Security ಗೆ ಸ್ವಾಗತ. ಮೊದಲು ಎಲ್ಲ ಬಾಗಿಲು ಮುಚ್ಚಿ, ನಂತರ ಸರಿಯಾದವನ್ನು ತೆರೆಯೋಣ.',
        'Spring Security କୁ ସ୍ୱାଗତ। ପ୍ରଥମେ ସବୁ ଦ୍ୱାର ବନ୍ଦ କରିବା, ପରେ ଠିକ୍ ଦ୍ୱାର ଖୋଲିବା।',
        'مرحبًا بك في Spring Security. سنغلق كل الأبواب أولًا ثم نفتح الأبواب الصحيحة.',
        'Willkommen bei Spring Security. Du schließt zuerst alle Türen und öffnest dann die richtigen.'),
    say('door', 'The porter', 'First comes the name, then the permission. Unknown means 401, known but not allowed means 403.',
        'पहले पहचान, फिर अनुमति। अनजान को 401, और जिसे अनुमति नहीं उसे 403।',
        'ಮೊದಲು ಗುರುತು, ನಂತರ ಅನುಮತಿ. ಗೊತ್ತಿಲ್ಲದವರಿಗೆ 401, ಅನುಮತಿ ಇಲ್ಲದವರಿಗೆ 403.',
        'ପ୍ରଥମେ ପରିଚୟ, ପରେ ଅନୁମତି। ଅଜଣା ପାଇଁ 401, ଅନୁମତି ନଥିଲେ 403।',
        'الاسم أولًا ثم الإذن. المجهول يحصل على 401، والمعروف غير المسموح له على 403.',
        'Erst der Name, dann die Erlaubnis. Unbekannt heißt 401, bekannt und nicht erlaubt heißt 403.'),
    say('rules', 'The list', 'Rules are read from the top, and the first one that fits decides. Close everything else in the last line.',
        'नियम ऊपर से पढ़े जाते हैं और पहला मेल खाने वाला नियम फैसला करता है। आखिरी line में बाकी सब बंद कीजिए।',
        'ನಿಯಮಗಳನ್ನು ಮೇಲಿನಿಂದ ಓದಲಾಗುತ್ತದೆ. ಹೊಂದುವ ಮೊದಲನೆಯದು ನಿರ್ಧರಿಸುತ್ತದೆ.',
        'ନିୟମ ଉପରୁ ପଢ଼ାଯାଏ। ପ୍ରଥମ ମେଳ ଖାଉଥିବା ନିୟମ ନିଷ୍ପତ୍ତି ନିଏ।',
        'تُقرأ القواعد من الأعلى، وأول قاعدة تنطبق هي التي تقرر. أغلق كل ما تبقى في السطر الأخير.',
        'Regeln werden von oben gelesen, und die erste passende entscheidet. Schließe in der letzten Zeile alles andere.'),
    say('hash', 'Passwords', 'Store a slow hash with a salt. Then nobody can read the passwords, not even you.',
        'Salt के साथ धीमा hash रखिए। तब passwords कोई नहीं पढ़ सकता, आप भी नहीं।',
        'Salt ಇರುವ ನಿಧಾನ hash ಉಳಿಸಿ. ಆಗ password ಯಾರೂ ಓದಲಾರರು.',
        'Salt ସହ ଧୀର hash ରଖନ୍ତୁ। ତାହେଲେ password କେହି ପଢ଼ିପାରିବେ ନାହିଁ।',
        'خزّن تجزئة بطيئة مع ملح، فلا يستطيع أحد قراءة كلمات المرور، ولا حتى أنت.',
        'Speichere einen langsamen Hash mit Salt. Dann kann niemand die Passwörter lesen, auch du nicht.'),
    say('token', 'The pass', 'A signed token is checked with the public key. Method, signature, time and audience have to fit.',
        'Signed token को public key से जाँचते हैं। तरीका, signature, समय और audience सही होने चाहिए।',
        'Signed token ಅನ್ನು public key ಯಿಂದ ಪರೀಕ್ಷಿಸುತ್ತೇವೆ. Signature, ಸಮಯ ಮತ್ತು audience ಹೊಂದಬೇಕು.',
        'Signed token କୁ public key ରେ ଯାଞ୍ଚ କରାଯାଏ। Signature, ସମୟ ଓ audience ଠିକ୍ ହେବା ଦରକାର।',
        'يُفحص الرمز الموقّع بالمفتاح العام، ويجب أن تصح الطريقة والتوقيع والوقت والجهة المقصودة.',
        'Ein signiertes Token wird mit dem öffentlichen Schlüssel geprüft. Verfahren, Signatur, Zeit und Empfänger müssen passen.'),
    say('owner', 'The owner', 'Logged in is not enough. Ask for each row whether it belongs to the caller, best in the search itself.',
        'Login काफी नहीं है। हर row के लिए पूछिए कि वह किसकी है, सबसे अच्छा search में ही।',
        'Login ಸಾಕಾಗದು. ಪ್ರತಿ row ಯಾರದು ಎಂದು search ನಲ್ಲೇ ಪರಿಶೀಲಿಸಿ.',
        'Login ଯଥେଷ୍ଟ ନୁହେଁ। ପ୍ରତି row କାହାର, ତାହା search ରେ ହିଁ ଯାଞ୍ଚ କରନ୍ତୁ।',
        'تسجيل الدخول لا يكفي. اسأل عن كل صف هل يخص المتصل، والأفضل داخل البحث نفسه.',
        'Angemeldet sein reicht nicht. Frage bei jeder Zeile, wem sie gehört, am besten schon in der Suche.'),
    say('browser', 'The browser', 'Cookies go along by themselves, so they need the CSRF check. CORS opens a door and does not close one.',
        'Cookies अपने आप साथ जाती हैं, इसलिए CSRF जाँच चाहिए। CORS दरवाज़ा खोलता है, बंद नहीं करता।',
        'Cookies ತಾವಾಗಿಯೇ ಹೋಗುತ್ತವೆ, ಆದ್ದರಿಂದ CSRF ಪರೀಕ್ಷೆ ಬೇಕು. CORS ಬಾಗಿಲು ತೆರೆಯುತ್ತದೆ.',
        'Cookies ନିଜେ ନିଜେ ଯାଏ, ତେଣୁ CSRF ଯାଞ୍ଚ ଦରକାର। CORS ଦ୍ୱାର ଖୋଲେ, ବନ୍ଦ କରେ ନାହିଁ।',
        'تُرسل ملفات الارتباط تلقائيًا، لذلك تحتاج إلى فحص CSRF. أما CORS فيفتح بابًا ولا يغلقه.',
        'Cookies gehen von selbst mit, darum brauchen sie die CSRF Prüfung. CORS öffnet eine Tür und schließt keine.'),
    say('answers', 'The watchman', 'Test above all what must be refused. Nobody complains about an open door.',
        'सबसे पहले वह जाँचिए जो मना होना चाहिए। खुले दरवाज़े की शिकायत कोई नहीं करता।',
        'ನಿರಾಕರಿಸಬೇಕಾದದ್ದನ್ನು ಪರೀಕ್ಷಿಸಿ. ತೆರೆದ ಬಾಗಿಲಿನ ಬಗ್ಗೆ ಯಾರೂ ದೂರು ಕೊಡುವುದಿಲ್ಲ.',
        'ଯାହା ମନା ହେବା ଉଚିତ୍ ତାହା ପରୀକ୍ଷା କରନ୍ତୁ। ଖୋଲା ଦ୍ୱାର ବିଷୟରେ କେହି ଅଭିଯୋଗ କରନ୍ତି ନାହିଁ।',
        'اختبر قبل كل شيء ما يجب رفضه، فلا أحد يشتكي من باب مفتوح.',
        'Teste vor allem, was abgelehnt werden muss. Über eine offene Tür beschwert sich niemand.'),
    say('lab', 'Lab', 'Put a porter in front of your service, show him wrong passes, and write a test for the whole table.',
        'अपनी service के आगे पहरेदार रखिए, उसे गलत pass दिखाइए और पूरी table का test लिखिए।',
        'ನಿಮ್ಮ service ಮುಂದೆ ಕಾವಲುಗಾರನನ್ನು ಇರಿಸಿ, ತಪ್ಪು pass ತೋರಿಸಿ, test ಬರೆಯಿರಿ.',
        'ନିଜ service ଆଗରେ ଜଗୁଆଳି ରଖନ୍ତୁ, ଭୁଲ pass ଦେଖାନ୍ତୁ, ଏବଂ test ଲେଖନ୍ତୁ।',
        'ضع حارسًا أمام خدمتك، واعرض عليه تصاريح خاطئة، واكتب اختبارًا للجدول كله.',
        'Stelle einen Pförtner vor deinen Dienst, zeige ihm falsche Ausweise und schreibe einen Test für die ganze Tabelle.'),
]

QUIZ = spread([
    quiz('e', 'You add the security starter and write no rules. What does a stranger get at GET /menu?', ['401', '200 and the menu', '404', 'The program does not start'], 0, 'What does a good porter do without a list?', 'Everything is closed until you open it. Even an address that does not exist answers 401, so a stranger does not learn what exists.'),
    quiz('e', 'A waiter with a correct password wants to delete a dish and may not. Which status fits?', ['403', '401', '404', '500'], 0, 'Would a new login help?', 'We know who it is, and the answer is no. 401 would send the app to the login, and nothing would be better afterwards.'),
    quiz('e', 'Two people have the same password. Why are their BCrypt hashes different?', ['Each hash has its own random salt', 'BCrypt encrypts with the name', 'The cost is different', 'One of the hashes is wrong'], 0, 'What is mixed in?', 'The salt is new for each hash and is stored inside the value. So a thief cannot see who shares a password, and he has to work for each row.'),
    quiz('e', 'Who can read the claims of a JWT?', ['Everybody who holds the token', 'Only the owner of the private key', 'Only the service in aud', 'Nobody'], 0, 'Base64 is a way of writing.', 'The claims are signed and not encrypted. The signature protects from changes and not from reading.'),
    quiz('m', 'The first rule is "/menu/**" permitAll, the second is DELETE "/menu/*" hasRole MANAGER. What happens with DELETE /menu/Idli without a login?', ['It is allowed', '401', '403', 'Spring does not start'], 0, 'Which line is read first?', 'The first rule fits, and the second is never read. Spring only complains about rules behind anyRequest(), and here there is no warning.'),
    quiz('m', 'A token is correctly signed, fresh, and made for the service shop. The service desk has audiences: desk. What is the answer?', ['401, because the audience does not fit', '403, because the scope is missing', '200, because the signature is right', '404'], 0, 'For whom was the pass made?', 'The pass is real but not for this house, so the desk does not believe it at all. Without the setting audiences it would be accepted.'),
    quiz('m', 'Asha is dismissed at 9:10. Her JWT was made at 9:05 and lives for 15 minutes. Services only check the signature and the claims. Until when, roughly, can she use it?', ['9:20, plus a short tolerance', '9:10', '9:25', 'Until the keys are changed'], 0, 'Nobody asks the login service.', 'The token ends 15 minutes after it was made. Spring adds 60 seconds of tolerance. This is the price of checking without asking, and the reason for short lifetimes.'),
    quiz('m', 'GET /orders/2 is allowed for everybody who is logged in, and the method calls findById. What is missing?', ['A check that order 2 belongs to the caller', 'A longer password', 'The CSRF check', 'A CORS setting'], 0, 'The man at the luggage counter.', 'The rule for addresses cannot know the owner. Use findByIdAndGuest with the name from the Principal. A GET does not need the CSRF check.'),
    quiz('m', 'Your app sends its token in the header Authorization with each request and uses no cookies. Is the CSRF check needed?', ['No, because the browser never adds this header by itself', 'Yes, always', 'Only for GET', 'Only with HTTPS'], 0, 'What does the browser add on its own?', 'A foreign page can cause a request, but it cannot add the header. As soon as the token is in a cookie, the check is needed again.'),
    quiz('h', 'closeTheDay() has @PreAuthorize for managers. shortcut() in the same class calls this.closeTheDay() and has no annotation. A waiter calls shortcut() through a controller. What happens?', ['The day is closed, since the call does not go through the proxy', '403 at the inner call', 'The program does not start', '401'], 0, 'Where does the guard sit?', 'The check is in the wrapper around the object, and a call to this stays inside. It is the same trap as with @Transactional.'),
    quiz('h', 'A team fears CSRF and therefore allows only its own origin with CORS. Is that enough?', ['No, a simple form is sent without asking first', 'Yes, CORS stops foreign requests', 'Yes, but only with HTTPS', 'No, because CORS is only for GET'], 0, 'Does a form make a preflight?', 'CORS decides who may read answers. A plain form is sent anyway, with the cookie, and the damage is done even if nobody can read the answer. The CSRF check and SameSite help here.'),
    quiz('h', 'Which line in a test for rules is worth most?', ['A caller who is just not allowed must get 403', 'A manager can delete', 'Everybody can read the menu', 'The program starts'], 0, 'Who complains about an open door?', 'If something allowed does not work, people tell you the same day. An open door is reported by nobody, so only a test that expects a refusal finds it.'),
])

CALC = [
    calc('e', 'A token was made at 14:05 and lives for 15 minutes. A request arrives at 14:12. How many minutes is the token still valid?', '8', 'First the end, then the difference.', ['It ends at 14:20.', '<span class="eq">20 − 12 = 8</span>']),
    calc('e', 'A service has 12 addresses and 4 kinds of callers, counting nobody. How many lines has the complete table for the test?', '48', 'Each caller at each door.', ['<span class="eq">12 × 4 = 48</span>', 'If you cannot test all, begin with those that must be refused.']),
    calc('m', 'One BCrypt hash takes 60 ms at cost 10. How many milliseconds does it take at cost 13?', '480', 'Each step doubles.', ['Three steps up: <span class="eq">2 × 2 × 2 = 8</span>', '<span class="eq">60 × 8 = 480 ms</span>']),
    calc('m', 'A page with HTTP Basic makes 25 requests, and each one checks the password in 80 ms. How many seconds of processor time are spent on passwords?', '2', 'Requests times hash.', ['<span class="eq">25 × 80 = 2,000 ms = 2 s</span>', 'With a session or a token it would be one hash at the login.']),
    calc('m', 'In a token iat is 1798219211 and exp is 1798222811. How many minutes does it live?', '60', 'The numbers are seconds.', ['<span class="eq">1798222811 − 1798219211 = 3,600 s</span>', '<span class="eq">3,600 / 60 = 60</span>']),
    calc('h', 'A thief has 5,000 salted hashes and wants to try 2,000 passwords on each. One guess takes 60 ms, and he uses 10 machines. How many hours does he need? Round to a whole number.', '17', 'All guesses first, then divide by the machines.', ['<span class="eq">5,000 × 2,000 = 10,000,000 guesses</span>', '<span class="eq">10,000,000 × 0.06 s = 600,000 s</span>', '<span class="eq">600,000 / 10 / 3,600 ≈ 16.7</span>, so 17']),
    calc('h', 'A service has 4 cores and does nothing but check passwords at 80 ms each. How many logins can it do in one second?', '50', 'How many hashes fit into a second on one core?', ['One core: <span class="eq">1,000 / 80 = 12.5</span>', '<span class="eq">12.5 × 4 = 50</span>']),
]

T = {
    'slug': 'java-spring-security', 'title': 'Spring Security 7: filters, tokens and permissions', 'short': 'Security', 'emoji': '🚪', 'module': MODULE, 'minutes': 100, 'added': '2026-12-25', 'spring': True,
    'lead': 'One starter closes your whole service, and then you open it again, door by door. You will see why one rule that is a little too wide opens more than it should, how to store passwords that nobody can read, how a service checks a signed pass without asking anybody, and why being logged in is not enough to see an order. At the end a test presses every handle at each build.',
    'desc': 'Spring Security 7 with Spring Boot 4.2: the filter chain, 401 and 403, rules for requests and their order, BCrypt with salt and cost, a JWT resource server with RSA keys and tokens it has to refuse, scopes and roles, method security and ownership checks against IDOR, CSRF and CORS for browsers, ProblemDetail answers, tests for the whole table of permissions, and secrets. Every output comes from a real run.',
    'summary': 'The row of filters, rules read from the top, slow hashes for passwords, signed tokens and five checks, whose row is it, cookies with CSRF and CORS, clear answers for 401 and 403, and tests that expect a refusal, with a lab, assignments and solutions.',
    'keywords': ['Spring Security 7', 'Spring Boot security', 'SecurityFilterChain', 'JWT resource server', 'OAuth2', 'BCrypt', 'CSRF', 'CORS', 'PreAuthorize', 'IDOR', '401 vs 403', 'authorization test'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
