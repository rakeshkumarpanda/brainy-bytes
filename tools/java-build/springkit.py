"""Shared parts of the Spring Boot chapters (topics 32 and up): the module, the pom builder and small app files.
A topic file imports what it needs: from springkit import MODULE, pom, app_main"""
from spring import pom, BOOT  # noqa: F401

MODULE = ('🍃', 'Spring Boot', 'spring', 'Real Spring Boot 4.2 services, built with Maven and started while each page was built: starters and auto configuration, beans and dependency injection, REST controllers, validation and errors, then data, security, tests, telemetry and shipping.')

SPRINGDOC = 'org.springdoc:springdoc-openapi-starter-webmvc-api:3.3.1'


def app_main(pkg, cls, extra_imports='', annotations='', body=''):
    """The main class every Boot app has. body goes inside the class after main."""
    return f'''package {pkg};

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;{extra_imports}

@SpringBootApplication{annotations}
public class {cls} {{

    public static void main(String[] args) {{
        SpringApplication.run({cls}.class, args);
    }}{body}
}}
'''


def spread(quiz, places=(1, 3, 0, 2, 2, 0, 3, 1)):
    """Quiz questions are written with the right answer first. This moves it to a different place in each question."""
    for i, q in enumerate(quiz):
        right = q['o'].pop(q['a'])
        q['a'] = min(places[i % len(places)], len(q['o']))
        q['o'].insert(q['a'], right)
    return quiz
