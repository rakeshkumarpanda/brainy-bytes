package com.example.prime;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/** Only here so that "mvn package" also downloads the Maven plugins the chapters use. */
@SpringBootApplication
public class PrimeApplication {
    public static void main(String[] args) {
        SpringApplication.run(PrimeApplication.class, args);
    }
}
