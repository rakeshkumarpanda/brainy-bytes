//@note The container reads the types of the constructor parameters with reflection, as Spring does it. The false clock extends the real one, because the constructor asks for a Clock.
// Dependency injection by hand and by a container of a few lines.
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    static class Config {
        final String db = "db.internal";
    }

    static class Pool {
        final String name;

        Pool(Config config) { name = "pool to " + config.db; }
    }

    static class Clock {
        String today() { return "Monday"; }
    }

    static class Orders {
        private final Pool pool;
        private final Clock clock;

        Orders(Pool pool, Clock clock) {
            this.pool = pool;
            this.clock = clock;
        }

        String place() { return "saved with " + pool.name + " on " + clock.today(); }
    }

    // by a container: it reads the parameters of each class and builds what is needed first
    static <T> T get(Class<T> type, Map<Class<?>, Object> ready) throws ReflectiveOperationException {
        if (!ready.containsKey(type)) {
            var constructor = type.getDeclaredConstructors()[0];
            List<Object> needs = new ArrayList<>();
            for (Class<?> need : constructor.getParameterTypes()) needs.add(get(need, ready));
            ready.put(type, constructor.newInstance(needs.toArray()));
            System.out.println("built    : " + type.getSimpleName() + " from " + Arrays.stream(constructor.getParameterTypes()).map(Class::getSimpleName).toList());
        }
        return type.cast(ready.get(type));
    }

    // in a test: the same class, handed a false clock
    static class Sunday extends Clock {
        @Override String today() { return "Sunday"; }
    }

    public static void main(String[] args) throws ReflectiveOperationException {
        // by hand: one place that builds everything
        Orders byHand = new Orders(new Pool(new Config()), new Clock());
        System.out.println("by hand  : " + byHand.place());
        System.out.println("container: " + get(Orders.class, new HashMap<>()).place());
        System.out.println("in a test: " + new Orders(new Pool(new Config()), new Sunday()).place());
    }
}
