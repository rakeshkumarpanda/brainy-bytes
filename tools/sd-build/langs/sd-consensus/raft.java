//@note The method timeout is called startElection here. The logs are lists of records, and two records with the same term and value are equal without extra code.
//@varies The storms use the random numbers of Java and not those of Python, so the number in the last line is another one. The first six lines and the 0 are the same.
// Raft on one page: votes, copying the log, and a test that breaks everything it can.
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Random;

public class Main {
    record Entry(int term, int value) {}

    static class Server {
        final int name;
        boolean up = true, leader = false;
        int term = 0;
        int vote = 0;                                      // the number of a server, or 0 for nobody
        List<Entry> log = new ArrayList<>();
        int commit = 0;                                    // so many entries are confirmed

        Server(int name) {
            this.name = name;
        }

        int lastTerm() {
            return log.isEmpty() ? 0 : log.getLast().term();
        }
    }

    static class Cluster {
        final boolean careful;
        final List<Server> servers = new ArrayList<>();
        int[] side = new int[5];                           // servers with the same number can talk to each other
        final List<Integer> told = new ArrayList<>();

        Cluster(boolean careful) {
            this.careful = careful;
            for (int name = 1; name <= 5; name++) servers.add(new Server(name));
        }

        /** The servers that a can talk to, a itself included. */
        List<Server> reach(Server a) {
            return servers.stream().filter(b -> a.up && b.up && side[a.name - 1] == side[b.name - 1]).toList();
        }

        void startElection(int n) {
            Server c = servers.get(n - 1);
            if (!c.up || c.leader) return;
            c.term++;
            c.vote = n;
            int votes = 0;
            for (Server v : reach(c)) {
                if (v.term > c.term) {                     // somebody is further ahead: give up
                    c.term = v.term;
                    c.vote = 0;
                    return;
                }
                if (v.term < c.term) {
                    v.term = c.term;
                    v.vote = 0;
                    v.leader = false;
                }
                boolean asNew = c.lastTerm() != v.lastTerm() ? c.lastTerm() > v.lastTerm() : c.log.size() >= v.log.size();
                if ((v.vote == 0 || v.vote == n) && (asNew || !careful)) {
                    v.vote = n;
                    votes++;
                }
            }
            if (votes >= 3) {
                c.leader = true;
                copy(c);
            }
        }

        /** The leader sends its log. A follower keeps the common part and takes over the rest. */
        void copy(Server l) {
            List<Server> have = new ArrayList<>();
            for (Server f : reach(l)) {
                if (f.term > l.term) {
                    l.term = f.term;
                    l.vote = 0;
                    l.leader = false;
                    return;
                }
                if (f != l) {
                    f.term = l.term;
                    f.leader = false;
                    int same = 0;
                    while (same < Math.min(f.log.size(), l.log.size()) && f.log.get(same).equals(l.log.get(same))) same++;
                    if (same < l.log.size()) f.log = new ArrayList<>(l.log);   // the common part is the same in both
                }
                have.add(f);
            }
            if (have.size() >= 3 && !l.log.isEmpty() && l.lastTerm() == l.term) {
                for (int i = l.commit; i < l.log.size(); i++) told.add(l.log.get(i).value());   // only now the client hears ok
                for (Server f : have) f.commit = l.log.size();
            }
        }

        /** A client writes a value, at the newest leader or at a certain one. 0 means any leader. */
        void set(int value, int at) {
            servers.stream().filter(s -> s.leader && s.up && (at == 0 || at == s.name))
                    .max(Comparator.comparingInt(s -> s.term))
                    .ifPresent(l -> {
                        l.log.add(new Entry(l.term, value));
                        copy(l);
                    });
        }

        /** Is there a position at which two servers have carried out different values? */
        boolean broken() {
            for (Server a : servers) {
                for (Server b : servers) {
                    int both = Math.min(Math.min(a.commit, b.commit), Math.min(a.log.size(), b.log.size()));
                    for (int i = 0; i < both; i++) {
                        if (!a.log.get(i).equals(b.log.get(i))) return true;
                    }
                }
            }
            return false;
        }

        void show(String text) {
            StringBuilder line = new StringBuilder();
            for (Server s : servers) {
                StringBuilder values = new StringBuilder();
                for (Entry e : s.log) values.append(e.value());
                line.append(String.format("  S%d%s%-4s", s.name, s.leader ? "*" : " ", values));
            }
            System.out.printf("%-27s%s   told: %s%n", text, line, told);
        }
    }

    static boolean storm(int seed, boolean careful) {
        Random random = new Random(seed);
        Cluster c = new Cluster(careful);
        for (int step = 0; step < 60; step++) {
            double what = random.nextDouble();
            int n = random.nextInt(1, 6);
            Server server = c.servers.get(n - 1);
            if (what < 0.35) {
                c.set(step, 0);
            } else if (what < 0.6) {
                c.startElection(n);
            } else if (what < 0.75) {
                for (int i = 0; i < 5; i++) c.side[i] = random.nextInt(2);
            } else if (what < 0.85) {
                server.up = false;
                server.leader = false;
            } else {
                server.up = true;
            }
            if (c.broken()) return true;
        }
        return false;
    }

    public static void main(String[] args) {
        Cluster c = new Cluster(true);
        c.startElection(1);
        c.show("server 1 is elected");
        c.set(5, 0);
        c.show("a client writes 5");
        c.side = new int[] {1, 1, 0, 0, 0};
        c.set(7, 1);
        c.show("cut 1 2 | 3 4 5, write 7");
        c.startElection(3);
        c.show("server 3 is elected");
        c.set(8, 3);
        c.show("a client writes 8");
        c.side = new int[5];
        c.copy(c.servers.get(2));
        c.show("the line is back");

        System.out.println();
        for (boolean careful : new boolean[] {true, false}) {
            int bad = 0;
            for (int seed = 0; seed < 2000; seed++) if (storm(seed, careful)) bad++;
            System.out.println((careful ? "voters compare logs: " : "voters do not look:  ") + bad + " of 2000 storms ended with two truths");
        }
    }
}
