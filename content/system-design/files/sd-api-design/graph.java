// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Program "graph" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql and com.google.code.gson:gson and com.graphql-java:graphql-java (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" graph.java (Java 21 or newer).

// One GraphQL query on a real Postgres, first with the naive way to load authors, then with a DataLoader.
import com.google.gson.GsonBuilder;
import graphql.ExecutionInput;
import graphql.ExecutionResult;
import graphql.GraphQL;
import graphql.schema.DataFetchingEnvironment;
import graphql.schema.idl.RuntimeWiring;
import graphql.schema.idl.SchemaGenerator;
import graphql.schema.idl.SchemaParser;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import org.dataloader.DataLoader;
import org.dataloader.DataLoaderFactory;
import org.dataloader.DataLoaderRegistry;

public class Main {
    record Author(int id, String name) {}

    record Book(int id, String title, int authorId) {}

    static final String SCHEMA = """
            type Author { id: Int!  name: String! }
            type Book   { id: Int!  title: String!  author: Author  price: Int }
            type Query  { books(first: Int = 10): [Book!]! }
            """;
    static final List<String> log = new ArrayList<>();
    static Connection db;

    static ResultSet ask(String sql, Object value) throws SQLException {        // every query of this program goes through here
        log.add(sql);
        var query = db.prepareStatement(sql);
        query.closeOnCompletion();
        query.setObject(1, value);
        return query.executeQuery();
    }

    static List<Author> authorsById(List<Integer> ids) {                        // as many answers as keys, in the same order
        Map<Integer, Author> found = new HashMap<>();
        try (var rows = ask("SELECT id, name FROM author WHERE id = ANY(?)", ids.toArray(Integer[]::new))) {
            while (rows.next()) found.put(rows.getInt("id"), new Author(rows.getInt("id"), rows.getString("name")));
        } catch (SQLException e) {
            throw new IllegalStateException(e);
        }
        return ids.stream().map(found::get).toList();
    }

    static List<Book> books(DataFetchingEnvironment field) throws SQLException {
        List<Book> books = new ArrayList<>();
        try (var rows = ask("SELECT id, title, author_id FROM book ORDER BY id LIMIT ?", field.getArgument("first"))) {
            while (rows.next()) books.add(new Book(rows.getInt("id"), rows.getString("title"), rows.getInt("author_id")));
        }
        return books;
    }

    static Object author(DataFetchingEnvironment field) {
        Book book = field.getSource();
        DataLoader<Integer, Author> loader = field.getDataLoader("authors");
        if (loader == null) return authorsById(List.of(book.authorId())).getFirst();
        return loader.load(book.authorId());
    }

    static int price(DataFetchingEnvironment field) {
        Book book = field.getSource();
        if (book.id() == 2) throw new IllegalStateException("the price service is down");
        return 100 + book.id();
    }

    static DataLoaderRegistry batched() {
        DataLoader<Integer, Author> loader = DataLoaderFactory.newDataLoader(ids -> CompletableFuture.completedFuture(authorsById(ids)));
        return new DataLoaderRegistry().register("authors", loader);
    }

    static ExecutionResult show(GraphQL graphql, String name, String query, DataLoaderRegistry loaders) {
        log.clear();
        var result = graphql.execute(ExecutionInput.newExecutionInput(query).dataLoaderRegistry(loaders));
        System.out.println(name + ": " + log.size() + " queries at the database");
        return result;
    }

    public static void main(String[] args) throws SQLException {
        db = DriverManager.getConnection(System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
        try (var setup = db.createStatement()) {
            setup.execute("CREATE TABLE author (id int PRIMARY KEY, name text)");
            setup.execute("CREATE TABLE book (id int PRIMARY KEY, title text, author_id int REFERENCES author)");
            setup.execute("INSERT INTO author SELECT g, 'Author ' || g FROM generate_series(1, 20) g");
            setup.execute("INSERT INTO book SELECT g, 'Book ' || g, g % 20 + 1 FROM generate_series(1, 100) g");
        }
        var wiring = RuntimeWiring.newRuntimeWiring()
                .type("Query", type -> type.dataFetcher("books", Main::books))
                .type("Book", type -> type.dataFetcher("author", Main::author).dataFetcher("price", Main::price))
                .build();
        var graphql = GraphQL.newGraphQL(new SchemaGenerator().makeExecutableSchema(new SchemaParser().parse(SCHEMA), wiring)).build();
        var none = new DataLoaderRegistry();

        String list = "{ books(first: 50) { title author { name } } }";
        show(graphql, "one by one", list, none);
        show(graphql, "DataLoader", list, batched());
        show(graphql, "titles only", "{ books(first: 50) { title } }", none);
        System.out.println(log.getLast());
        System.out.println();
        var half = show(graphql, "small query", "{ books(first: 2) { title price author { name } } }", batched());
        System.out.println(new GsonBuilder().serializeNulls().create().toJson(half.<Object>getData()));
        half.getErrors().forEach(error -> System.out.println("errors: " + error.getMessage() + " " + error.getPath()));
        var wrong = show(graphql, "wrong field", "{ books { colour } }", none);
        System.out.println("errors: " + wrong.getErrors().getFirst().getMessage() + " | data: " + wrong.getData());
        db.close();
    }
}
