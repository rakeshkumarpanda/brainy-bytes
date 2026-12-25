# Chapter 37: migrations. Flyway and its history table, changed and broken files, old and new code at the same time,
# expand and contract, locks and lock_timeout, filling a column in small steps, production habits, and a lab.
# Tried on Spring Boot 4.2.1 (Flyway 12.11.0, PostgreSQL 16) in December 2026. Every program runs at build time.
from kit import part, j, show, say, quiz, calc, panel, boot, mvn, start, curl, log, stop, shell
from springkit import MODULE, pom, app_main, spread

PK = 'com.example.menu'
SRC = 'src/main/java/com/example/menu/'
RES = 'src/main/resources/'
YML = RES + 'application.yaml'
MIG = RES + 'db/migration/'
PGDEP = 'org.postgresql:postgresql::runtime'
FLY = 'org.flywaydb:flyway-database-postgresql::runtime'
POMF = pom('menu', ['spring-boot-starter-jdbc', 'spring-boot-starter-flyway', FLY, PGDEP])
POMW = pom('menu', ['spring-boot-starter-webmvc', 'spring-boot-starter-jdbc', 'spring-boot-starter-flyway', FLY, PGDEP])
MAIN = app_main(PK, 'MenuApplication')
CONN = '''spring:
  datasource:
    url: jdbc:postgresql://localhost:5432/menu
    username: app
    password: ${DB_PASSWORD:secret}
'''
JAVA = lambda *names: [SRC + n + '.java' for n in names]
V1 = '''create table dish (
    id    bigint generated always as identity primary key,
    name  text    not null unique,
    price integer not null check (price >= 0)
);
'''
V2 = '''alter table dish add column veg boolean not null default false;

insert into dish (name, price, veg) values ('Idli', 60, true), ('Biryani', 260, false);
'''
V3BAD = '''create table review (
    id      bigint generated always as identity primary key,
    dish_id bigint not null references dish (id),
    stars   integer not null
);

alter table dishes add column rating integer;
'''
HIST = shell('psql -c "select installed_rank as rank, version, description, checksum, success from flyway_schema_history order by 1"')
B1 = {'pom.xml': POMF, YML: CONN, MIG + 'V1__create_dish.sql': V1, MIG + 'V2__add_veg.sql': V2, SRC + 'MenuApplication.java': MAIN}
FL = r'(o\.f|flyway|Migrat|Success|up to date)'

CTRL = '''package com.example.menu;

import java.util.List;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class DishController {

    record Dish(String name, int price) {}

    private final JdbcClient db;

    public DishController(JdbcClient db) {
        this.db = db;
    }

    @GetMapping("/dishes")
    public List<Dish> all() {
        return db.sql("select name, price from dish order by id").query(Dish.class).list();
    }

    @PostMapping("/dishes")
    public void add(@RequestBody Dish dish) {
        db.sql("insert into dish (name, price) values (?, ?)").params(dish.name(), dish.price()).update();
    }
}
'''
V2REN = '''alter table dish rename column price to price_paise;
update dish set price_paise = price_paise * 100;
'''
B_REN = {'pom.xml': POMW, YML: CONN, MIG + 'V1__create_dish.sql': V1 + "\ninsert into dish (name, price) values ('Idli', 60), ('Vada', 40);\n", MIG + 'V2__price_in_paise.sql': V2REN, SRC + 'MenuApplication.java': MAIN, SRC + 'DishController.java': CTRL}

E2 = '''alter table dish add column price_paise integer check (price_paise >= 0);
'''
E3 = '''update dish set price_paise = price * 100 where price_paise is null;
'''
E4 = '''alter table dish alter column price_paise set not null;
alter table dish alter column price drop not null;
'''
E5 = '''alter table dish drop column price;
'''
PHASE = '''package com.example.menu;

import java.util.List;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class DishController {

    enum Release { A, B, C, D }

    record Dish(String name, int paise) {}

    private final JdbcClient db;
    private final Release release;

    public DishController(JdbcClient db, @Value("${menu.release}") Release release) {
        this.db = db;
        this.release = release;
    }

    @GetMapping("/dishes")
    public List<Dish> all() {
        String paise = switch (release) {
            case A, B -> "price * 100";
            case C, D -> "price_paise";
        };
        return db.sql("select name, " + paise + " as paise from dish order by id").query(Dish.class).list();
    }

    @PostMapping("/dishes")
    public void add(@RequestBody Dish dish) {
        switch (release) {
            case A -> db.sql("insert into dish (name, price) values (:name, :paise / 100)").paramSource(dish).update();
            case B, C -> db.sql("insert into dish (name, price, price_paise) values (:name, :paise / 100, :paise)").paramSource(dish).update();
            case D -> db.sql("insert into dish (name, price_paise) values (:name, :paise)").paramSource(dish).update();
        }
    }
}
'''
B_EXP = {'pom.xml': POMW, YML: CONN, MIG + 'V1__create_dish.sql': V1 + "\ninsert into dish (name, price) values ('Idli', 60), ('Vada', 40);\n",
         MIG + 'V2__add_price_paise.sql': E2, MIG + 'V3__fill_price_paise.sql': E3, MIG + 'V4__swap_the_duty.sql': E4, MIG + 'V5__drop_price.sql': E5,
         SRC + 'MenuApplication.java': MAIN, SRC + 'DishController.java': PHASE}
def rel(r, t): return start(f'--menu.release={r} --spring.flyway.target={t}', keep=r'(Migrating schema|Started)')
def add(n, p): return curl("-s -o answer.json -w '%{http_code}\\n' localhost:8080/dishes -H 'Content-Type: application/json' -d '" + '{"name":"%s","paise":%d}' % (n, p) + "'")
TBL = shell('psql -c "select * from dish order by id"')
GET = curl('-s localhost:8080/dishes')

LOCKS = r'''#!/bin/bash
# four sessions on one table, with the seconds since the start
begin=$(date +%s.%N)
say() { printf '%4.1f s  %s\n' "$(echo "$(date +%s.%N) - $begin" | bc)" "$1"; }

psql -qAt -c "create table visit (id bigint)" -c "insert into visit select generate_series(1, 1000)"

(say "report: starts a long query"
 psql -qAt -c "begin" -c "select count(*) from visit" -c "select pg_sleep(3)" -c "commit" > /dev/null
 say "report: finished") &
sleep 0.5
(say "migration: wants to add a column"
 psql -qAt -c "set lock_timeout = '$1'" -c "alter table visit add column note text" 2>&1 | sed 's/^/        /'
 say "migration: over") &
sleep 0.5
(say "guest: reads one row"
 psql -qAt -c "select id from visit where id = 7" > /dev/null
 say "guest: has the answer") &
wait
psql -qAt -c "drop table visit"
'''
B_LOCK = {'locks.sh': LOCKS}

FILL = '''package com.example.menu;

import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicLong;
import org.springframework.boot.CommandLineRunner;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

@Component
public class Demo implements CommandLineRunner {

    private final JdbcClient db;

    public Demo(JdbcClient db) {
        this.db = db;
    }

    @Override
    public void run(String... args) throws Exception {
        db.sql("select count(*) from sale").query(Long.class).single();
        measure("one big update", this::allAtOnce);
        db.sql("update sale set paise = null").update();
        db.sql("vacuum analyze sale").update();
        measure("packets of 5000", this::inPackets);
        System.out.println("rows without a value: " + db.sql("select count(*) from sale where paise is null").query(Long.class).single());
    }

    void allAtOnce() {
        db.sql("update sale set paise = rupees * 100 where paise is null").update();
    }

    void inPackets() {
        long last = 0;
        long max = db.sql("select max(id) from sale").query(Long.class).single();
        while (last < max) {
            db.sql("update sale set paise = rupees * 100 where id > ? and id <= ? and paise is null")
                    .params(last, last + 5000).update();
            last += 5000;
        }
    }

    private void measure(String name, Runnable fill) throws Exception {
        var running = new AtomicBoolean(true);
        var longest = new AtomicLong();
        Thread cashier = Thread.ofPlatform().start(() -> {
            long id = 1;
            while (running.get()) {
                long begin = System.nanoTime();
                db.sql("update sale set note = 'paid' where id = ?").param(id).update();
                longest.accumulateAndGet(System.nanoTime() - begin, Math::max);
                id = id % 300_000 + 997;
            }
        });
        Thread.sleep(200);
        long begin = System.nanoTime();
        fill.run();
        long total = System.nanoTime() - begin;
        running.set(false);
        cashier.join();
        System.out.printf("%-16s took %5d ms, longest wait of the cashier %5d ms%n", name, total / 1_000_000, longest.get() / 1_000_000);
    }
}
'''
SALE = '''create table sale (
    id     bigint generated always as identity primary key,
    rupees integer not null,
    note   text
);
insert into sale (rupees) select 100 + n % 900 from generate_series(1, 300000) n;
'''
B_FILL = {'pom.xml': POMF, YML: CONN, MIG + 'V1__create_sale.sql': SALE, MIG + 'V2__add_paise.sql': 'alter table sale add column paise integer;\n', SRC + 'MenuApplication.java': MAIN, SRC + 'Demo.java': FILL}
SLOWV = "alter table dish add column veg boolean not null default false;\nselect pg_sleep(4);\n"
TWO = r'''java -jar $JAR > one.log & java -jar $JAR > two.log & wait; for f in one two; do echo "copy $f:"; grep -oE "(Migrating schema|Successfully applied|Schema .public. is up to date|Current version).*" $f.log; done'''
B_TWO = {'pom.xml': POMF, YML: CONN, MIG + 'V1__create_dish.sql': V1, MIG + 'V2__add_veg.sql': SLOWV, SRC + 'MenuApplication.java': MAIN}
B_CONC = {'pom.xml': POMF, YML: CONN, MIG + 'V1__create_dish.sql': V1, MIG + 'V2__index_price.sql': 'create index concurrently dish_price on dish (price);\n', SRC + 'MenuApplication.java': MAIN}
RUN = lambda keep=FL, **kw: start(wait_exit=True, keep=keep, **kw)
V2IDX = '''drop index concurrently if exists dish_price;
create index concurrently dish_price on dish (price);
'''
B_CONC[MIG + 'V2__index_price.sql'] = V2IDX
WAITS = '''java -jar $JAR > app.log & sleep 12
grep -o "Migrating schema.*" app.log
psql -c "select state, wait_event_type as waits_for, left(query, 60) as query from pg_stat_activity where datname = current_database() and query ~ 'concurrently|nspname' and pid <> pg_backend_pid()"
kill -9 %1 2> /dev/null; sleep 1'''
B_CONC['wait.sh'] = '#!/bin/bash\nset -m\n' + WAITS.replace('$JAR', 'target/menu-1.0.0.jar') + '\n'

# ---------- everything the page runs ----------
FLYK = r'(FlywayExecutor|SchemaHistory|DbMigrate|DbValidate|Started)'
CODES = {
    'first': boot(B1, [mvn(), RUN(FLYK), HIST, RUN(FLYK)], 'Two files, two starts', keep=['pom.xml', MIG + 'V1__create_dish.sql', MIG + 'V2__add_veg.sql'], pg='menu',
                  notes={'pom.xml': [('spring-boot-starter-flyway', 'Runs Flyway at the start, before any bean that uses the database.'), ('flyway-database-postgresql', 'Flyway has one extra jar for each kind of database.')],
                         MIG + 'V1__create_dish.sql': [('create table dish', 'The table from the last chapter, without a drop in front of it.')],
                         MIG + 'V2__add_veg.sql': [('not null default false', 'The rows that exist need a value too, so the new column has a default.')]}),
    'edited': boot(B1, [mvn(), RUN('Successfully'), shell("sed -i 's/>= 0/> 0/' " + MIG + 'V1__create_dish.sql'), mvn(), start(wait_exit=True, fail=True, keep=r'^(Migration checksum|->)', max=3)],
                   'Somebody edits V1 after it was applied', keep=[], pg='menu'),
    'broken': boot({**B1, MIG + 'V3__add_review.sql': V3BAD}, [mvn(), start(wait_exit=True, fail=True, keep=r'(DbMigrate :|^(Message|Location|Line) )', max=7), shell(r'psql -c "\dt"'), HIST],
                   'A file whose last statement is wrong', keep=[MIG + 'V3__add_review.sql'], pg='menu',
                   notes={MIG + 'V3__add_review.sql': [('create table review', 'This statement is correct.'), ('alter table dishes', 'The table is called dish. This one fails.')]}),
    'rename': boot(B_REN, [mvn(), start('--spring.flyway.target=1', keep='Started'), curl('-i localhost:8080/dishes', keep=r'^(HTTP|\[|\{)'), shell('psql -f ' + MIG + 'V2__price_in_paise.sql'), curl('-i localhost:8080/dishes', keep=r'^(HTTP|\[|\{)'), log(keep=r'^org\.postgresql'), stop(keep='^$')],
                   'The old program is running while the column gets a new name', keep=[MIG + 'V2__price_in_paise.sql'] + JAVA('DishController'), pg='menu',
                   notes={MIG + 'V2__price_in_paise.sql': [('rename column', 'Quick, tidy and fatal for the program that is running.')], SRC + 'DishController.java': [('select name, price from dish', 'The old name is part of the program.')]}),
    'expand': boot(B_EXP, [mvn(), rel('A', 1), add('Dosa', 12000), stop(keep='^$'), rel('B', 2), add('Tea', 1500), TBL, stop(keep='^$'), rel('C', 3), add('Coffee', 2550), GET, TBL, stop(keep='^$'), rel('D', 4), add('Lassi', 4500), stop(keep='^$'), rel('D', 5), GET, TBL, stop(keep='^$')],
                   'The same change in five small steps', keep=[MIG + 'V2__add_price_paise.sql', MIG + 'V3__fill_price_paise.sql', MIG + 'V4__swap_the_duty.sql', MIG + 'V5__drop_price.sql'] + JAVA('DishController'), pg='menu',
                   notes={MIG + 'V2__add_price_paise.sql': [('add column price_paise', 'Without not null, because release A will go on writing rows without it.')],
                          MIG + 'V3__fill_price_paise.sql': [('where price_paise is null', 'Only the gaps. It may run twice without harm.')],
                          MIG + 'V4__swap_the_duty.sql': [('set not null', 'From now on the new column must have a value.'), ('drop not null', 'Release D will not write the old one any more.')],
                          SRC + 'DishController.java': [('enum Release', 'In real life these are four versions of your code. One setting plays all four here, so that you can compare them.'), ('case A, B ->', 'The first two read the old column.'), ('case C, D ->', 'The last two read the new one.'), ('case B, C ->', 'The two in the middle write both.')]}),
    'locks': boot(B_LOCK, [shell('bash locks.sh 0'), shell('bash locks.sh 800ms')], 'A report, a migration and a guest', keep=['locks.sh'], pg='menu',
                  notes={'locks.sh': [('begin=$(date', 'All times are counted from here.'), ('pg_sleep(3)', 'A report that keeps its transaction open for three seconds.'), ('set lock_timeout', 'The first argument of the script. 0 means wait for ever.'), ('where id = 7', 'A guest who reads a single row.')]}),
    'index': boot(B_CONC, [mvn(), shell('bash wait.sh', keep=r'^(Migr| |-|\()'), start('--spring.flyway.postgresql.transactional-lock=false', wait_exit=True, keep=r'DbMigrate : (Migrating|Success)'), shell(r'psql -c "\di dish*"')],
                  'An index that is built while the shop is open', keep=[MIG + 'V2__index_price.sql', 'wait.sh'], pg='menu',
                  notes={MIG + 'V2__index_price.sql': [('drop index concurrently if exists', 'A build that was interrupted leaves a broken index behind. Clean up first.'), ('create index concurrently', 'Slower, but others may go on writing.')],
                         'wait.sh': [('sleep 12', 'Give the program twelve seconds.'), ('pg_stat_activity', 'The view in which PostgreSQL shows who does what and who waits.'), ('kill -9', 'End it by force, because it would wait for ever.')]}),
    'fill': boot(B_FILL, [mvn(), RUN(r'^(one|pack|rows)')], '300,000 rows, and a cashier who goes on working', keep=[MIG + 'V1__create_sale.sql'] + JAVA('Demo'), pg='menu',
                 notes={SRC + 'Demo.java': [('void allAtOnce', 'One statement, one transaction.'), ('id > ? and id <= ?', 'A packet is a range of ids, found through the primary key. The last condition skips what is done, so the work can begin again after a break.'), ('Thread cashier', 'Changes one row after another and notes the longest wait.')]}),
    'two': boot(B_TWO, [mvn(), shell(TWO)], 'Two copies start at the same moment on an empty database', keep=[MIG + 'V2__add_veg.sql'], pg='menu',
                notes={MIG + 'V2__add_veg.sql': [('pg_sleep(4)', 'Makes the migration slow, so that both copies surely meet.')]}),
    'sol-base': boot({**B1, 'old.sql': V1}, [mvn(), shell('psql -q -f old.sql'), start(wait_exit=True, fail=True, keep='^Caused'), start('--spring.flyway.baseline-on-migrate=true --spring.flyway.baseline-version=1', wait_exit=True, keep=r'(baselined|DbMigrate : (Migrating|Success))'), HIST],
                     'A database that is older than Flyway', keep=[], pg='menu'),
    'sol-late': boot({**B1, MIG + 'V3__add_note.sql': 'alter table dish add column note text;\n'}, [mvn(), RUN('Successfully applied'), shell("echo 'alter table dish add column spicy boolean;' > " + MIG + 'V2_1__add_spicy.sql'), mvn(), start(wait_exit=True, fail=True, keep=r'^(Detected|To ignore)', max=2)],
                     'A file with an older number arrives late', keep=[], pg='menu'),
}
V_NN = '''alter table dish add constraint paise_set check (price_paise is not null) not valid;
alter table dish validate constraint paise_set;
alter table dish alter column price_paise set not null;
alter table dish drop constraint paise_set;'''
CODES['notnull'] = show(V_NN, 'Make a large column required without a long lock', 'sql')

DG = {
    'rolling': {'t': 'Five minutes in which two programs share one table', 'w': 900, 'h': 330, 'mw': 540,
        'n': [['lb', 20, 130, 170, 60, 'requests', {'c': 1, 'sub': 'they never stop'}],
              ['a1', 270, 30, 180, 60, 'copy 1', {'c': 2, 'sub': 'old release'}],
              ['a2', 270, 130, 180, 60, 'copy 2', {'c': 2, 'sub': 'old release'}],
              ['n1', 270, 230, 180, 60, 'new copy', {'c': 3, 'sub': 'new release'}],
              ['fly', 510, 230, 160, 60, 'Flyway', {'c': 5, 'sub': 'runs at its start'}],
              ['pg', 720, 120, 160, 80, 'PostgreSQL', {'c': 0, 'sh': 'db', 'sub': 'one table dish'}]],
        'e': [['lb', 'a1', {'id': 'a'}], ['lb', 'a2', {'id': 'b'}], ['lb', 'n1', {'id': 'c'}], ['a1', 'pg', {'id': 'd'}], ['a2', 'pg', {'id': 'e'}], ['n1', 'fly', {'id': 'f'}], ['fly', 'pg', {'id': 'g'}], ['n1', 'pg', {'id': 'h', 'via': [[480, 200]]}]],
        'st': [[['lb', 'a1', 'a2', 'pg', 'a', 'b', 'd', 'e'], 'Two copies of the old release answer the requests. Both use the table dish.'],
               [['n1'], 'A new copy is started beside them. It gets no requests yet.'],
               [['fly', 'f', 'g', 'pg'], 'At its start Flyway changes the table. The old copies know nothing of it.'],
               [['a1', 'a2', 'd', 'e', 'pg'], 'The old copies go on with the changed table. This is the moment in which a rename breaks them.'],
               [['n1', 'c', 'h', 'lb', 'pg'], 'The new copy is ready and gets its share of the requests.'],
               [['a2', 'n1', 'pg', 'e', 'h'], 'For a while both releases read and write the same rows. The table has to suit both.'],
               [['n1', 'pg', 'h'], 'The old copies are stopped one after the other. Only now may you remove what they needed.']]},
}

PARTS = [
    part('diary', '📔', 'A diary for the database', '''
<p>An old house has been rebuilt many times. Somebody moved a wall in 1970, somebody put in a second bathroom, and nobody wrote it down. Now a plumber stands in the hall and asks where the pipes are. The owner shows him a plan from 1950. The plumber sighs and begins to knock on walls. A second house in the same street has a thick notebook in the kitchen. Each change is in it, with a number and a date. With this notebook you could build the same house again.</p>
<p>A database has a shape, the tables, columns and rules. This shape is called the <b>schema</b>, and it changes as long as the program lives. In the last chapter we threw all tables away at each start and made them new. That is fine for practice, and for real data it would be a catastrophe. So we need another way: a list of changes, each done exactly once. One such change is a <b>migration</b>. The comparison with the house limps a little. A house exists once. Your database exists on your computer, on those of your colleagues, in the test system and in production, and all of them have to end in the same shape.</p>
<h3>What goes wrong without the diary</h3>
<p>Many teams begin like this. Somebody needs a column, opens <code>psql</code> on the server and types one line. It works. Two weeks later a colleague starts the program on her machine and gets an error, because her table does not have the column. In the test system it exists with a slightly different type. After a year with 40 changes on 4 databases there should be 160 identical steps, and nobody knows which are missing where. This state is called <b>drift</b>. The dangerous part is that everything seems to work until a release relies on something that is true in three places out of four.</p>
<p>What we want follows from this. The changes must be files in the repository, beside the code that needs them, so that a review sees both. They need an order. Each database has to know by itself which of them it has already received. And the applying must be done by a machine, because people forget.</p>
<h3>Files with a number</h3>
<p><b>Flyway</b> is a small library that does exactly this. The files are in <code>src/main/resources/db/migration</code>, and the name says everything: <code>V2__add_veg.sql</code>. A capital V for version, the number, two underscores, and a few words for people. With only one underscore the file is not recognised. Inside is plain SQL.</p>
<p>In the pom.xml there are two things, the starter <code>spring-boot-starter-flyway</code> and the part for our database. In older articles you find only <code>flyway-core</code>. Since Boot 4 the starter is needed, otherwise nothing runs. We start the program twice, and between the two starts we look into the database.</p>
[[first]]
<p>Read the first start from the top. Flyway connects and looks for its own table, <code>flyway_schema_history</code>. It does not exist, so Flyway creates it. The schema is empty. Then come the two files in the order of their numbers, each with a line, and at last the program starts. The order matters. The database is ready before your code asks for anything.</p>
<p>The table in the middle is the notebook in the kitchen. Each file has a row with its number, its description, a checksum and the word whether it worked. The <b>checksum</b> is a number that is calculated from the text of the file. If one character changes, the number is a different one. The next part is about what it is for.</p>
<p>The second start found two files and two rows, compared them and wrote that no migration is necessary. Nothing was changed. That is why the same program can be started a hundred times, on a full or on an empty database, and the result is the same. You do not have to think about which state a database is in. The database knows.</p>
<h3>Walk through one start by hand</h3>
<p>Suppose a colleague has version 1 and pulls your change with V2.</p>
<ol>
<li>Flyway reads the folder and finds the versions 1 and 2.</li>
<li>It reads the history and finds version 1. The checksums of file and row are equal.</li>
<li>2 is higher than 1 and not in the history, so it is due.</li>
<li>Flyway begins a transaction, runs the two statements of V2 and writes the row for version 2 in the same transaction.</li>
<li>Commit. The table has the column, the notebook has the line, and neither can exist without the other.</li>
</ol>
<p>The fourth step is the heart of it. Imagine the two were separate, first the change and then the note about it. If the power fails between them, the column exists and the notebook knows nothing. At the next start Flyway would run V2 again, and the database would answer that the column already exists. With both in one transaction this state cannot come about. You know the idea from the sale and the stock in the last chapter. Here the sale is a change of the table, and the stock is the entry about it.</p>
<h3>What belongs into a file</h3>
<p>One file should hold one thought. A new table with its indexes is one thought. A new table and, by the way, a longer limit for a name in another table are two. Small files are easy to review, and when one fails, you know what failed. The words after the underscores are the first thing that somebody reads who looks for a reason two years later, so <code>V14__allow_long_names.sql</code> is better than <code>V14__changes.sql</code>. Data may be in a file as well, if every database needs it, for example a list of countries. Test data does not belong there. It would arrive in production with the next release.</p>
<h3>Flyway and Hibernate</h3>
<p>In the last chapter <code>ddl-auto: validate</code> compared classes and tables. Now it finds its partner. Flyway changes the tables, and Hibernate checks afterwards whether they fit. If you add a field to an entity and forget the migration, the program does not start on your own machine, long before anybody else sees it. Never let both of them change tables. And delete <code>schema.sql</code>. Its content becomes V1.</p>
<h3>What it costs</h3>
<p>You write SQL that a tool could have generated. The start takes a few hundredths of a second longer. And you accept a small discipline: nobody types changes into a database by hand, not even once and not even at night. This discipline is the actual price, and it pays off on the day a new colleague has a working database after one command. A common belief is that a young project with one table does not need this yet. In truth it is the cheapest moment to begin. Later you have to describe a house that already stands, and an assignment at the end shows how.</p>
''', kw=['Flyway', 'database migration', 'schema', 'schema drift', 'flyway_schema_history', 'V1__create.sql', 'versioned migration', 'checksum', 'spring-boot-starter-flyway', 'flyway-database-postgresql', 'ddl-auto validate', 'db/migration', 'Liquibase alternative']),
    part('refuse', '🧾', 'When Flyway says no: edited, broken and late files', '''
<p>A bookkeeper finds a mistake in the entry of last March. He does not take an eraser. He writes a new entry with today's date that corrects the old one. Anybody who has already copied the page of March still has a true copy, and everybody can see what happened and when. An eraser would be faster. But then two people could hold the same page with different numbers, and nobody would know which is right.</p>
<p>A migration that has been applied anywhere is such an entry. It is history. Most of the trouble people have with Flyway comes from treating it as a file like any other. In one way a file is even stricter than the bookkeeper. He could decide whether a tiny blot matters. The checksum knows no tiny. A space at the end of a line in the wrong place is a change like any other.</p>
<h3>An edit after the fact</h3>
<p>In the next run somebody thinks that a price of 0 makes no sense, opens V1 and changes <code>&gt;= 0</code> into <code>&gt; 0</code>. On his own machine he deletes the database and all is well. On ours V1 has been applied long ago.</p>
[[edited]]
<p>The program did not start. The message names the version and two numbers. The first was written down when the file was applied here, the second belongs to the file as it is now. Think about what would happen without this check. New databases would refuse a price of 0 and old ones would accept it. The tests, which build a new database each time, would be green. In production the rule would not exist. This is the drift from before, only that now both sides have the same version number.</p>
<p>The repair is a new file, V3, which drops the old rule and adds the new one. Then every database gets it, the new ones and the old ones. Flyway also has a command named <code>repair</code>, which replaces the checksum in the history. Use it only if you are sure that the shape is the same, for example when somebody has corrected a comment. If you use it to silence the message, you have put the eraser on the table.</p>
<h3>A file that breaks in the middle</h3>
<p>The second kind of trouble is an ordinary mistake. The file below creates a table and then changes another one, whose name is misspelled. The first statement is right and the second is wrong. The question is what the database looks like afterwards.</p>
[[broken]]
<p>The versions 1 and 2 were applied. Version 3 failed, and the line says that the changes were rolled back. The list of tables proves it. There is <code>dish</code> and the notebook, but no <code>review</code>, although its statement was correct. In the history there is no row for version 3. You correct the file and start again, and because it was never applied anywhere, you may edit it.</p>
<p>This comfort is a gift of PostgreSQL. It can take back a <code>create table</code> inside a transaction, like an insert. MySQL and Oracle cannot. There each such statement is final at once, and a file that breaks in the middle leaves half a change, which you have to clean up by hand. If you work with one of them, put only one change into each file. It is a good habit everywhere, since a small file is easier to review and to repeat.</p>
<h3>Try the three kinds of trouble</h3>
<p>Set the database to version 2 and switch the mistakes on, one at a time. Before you press Play, say what will be in the right list at the end.</p>
<div class="viz" data-viz="jflyway"></div>
<p>With the edited file nothing was run at all, not even the new file V3. The check comes first. With the mistake in V3 the database stayed at version 2. And the late file was refused, although nothing is wrong with it. That one needs a word.</p>
<h3>The late file</h3>
<p>Two people work on two branches. Asha writes V5 on Monday, Ravi writes V6 on Tuesday. Ravi is finished first, and his change goes to production on Wednesday. On Thursday Asha's file arrives. Production is at version 6, and now there is a V5 that was never applied. On Asha's machine the order was 5, 6. In production it would be 6, 5. Perhaps that makes no difference, perhaps it does. Flyway does not guess. It refuses.</p>
<p>The simple cure is that Asha gives her file the number 7 before merging. If this happens every week, use the time instead of a counter, for example <code>V20261225_1430__add_review.sql</code>. Two people rarely choose the same minute, and the numbers grow by themselves. The late arrival can still happen, but the clash of two files with one number does not. There is also the setting <code>out-of-order</code>, which allows late files. With it, two databases may have had their changes in different orders. Take it only if your files truly do not depend on each other.</p>
<h3>Files that may change</h3>
<p>Views and functions are different. You do not change them step by step, you write the whole text anew. For these Flyway has <b>repeatable</b> migrations. The name begins with R and has no number, as in <code>R__menu_view.sql</code>. Flyway runs such a file each time its checksum has changed, after all numbered ones. The file has to be written in a way that it can run again, with <code>create or replace view</code>. Then the current text of a view is always in one place and not spread over eleven files.</p>
<h3>How to notice this before production</h3>
<p>A checksum error is annoying on your machine and expensive in the evening on the server. Let the build find it. Start a PostgreSQL, apply the migrations of the main branch, then those of your branch, and start the program. That is exactly what production will do. A test that always begins with an empty database cannot find an edited file, because for an empty database every file is new. This is the most common hole in otherwise careful projects.</p>
''', kw=['checksum mismatch', 'FlywayValidateException', 'flyway repair', 'edited migration', 'failed migration', 'transactional DDL', 'out of order', 'outOfOrder', 'timestamp version', 'repeatable migration', 'R__', 'create or replace view', 'merge conflict version', 'MySQL DDL commit']),
    part('rolling', '🔁', 'Two programs, one table: why a rename breaks the shop', '''
<p>A hospital changes its forms. From Monday on, the box for the weight is called mass. The new forms are printed, the new computers know the word. But the night shift, which came on Sunday evening, still has the old forms, and a hospital cannot send everybody home for an hour. So on Monday morning half the nurses look for a box that is not there any more. The new form was fine and the old one was fine. Only the moment in which both existed was forgotten.</p>
<p>Your service has this moment at each release. In production there are several copies of it, so that one can fail. A new release does not replace all of them at the same time. A new copy is started, gets its share of the requests, then an old one is stopped, then comes the next. This is a <b>rolling deployment</b>. For some minutes old and new run side by side, and there is only one database for both. The night shift, however, could be told. A running program cannot. It has the names of the columns inside, and it will use them until its last second.</p>
<h3>Watch who is there at which time</h3>
<p>The diagram shows one rollout. Look at the fourth step, when the table has already changed and the old copies have not.</p>
<div class="viz" data-viz="flow" data-k="rolling"></div>
<p>Why does nobody just stop everything for these minutes? Because the shop would be closed for that time, at every release, and teams release often. Some do it every day. Rolling deployments made it possible to release at noon without anybody noticing. The price is this overlap, and it is paid by the one part that cannot exist twice, the database.</p>
<p>There are two transitions, and most people see only one. The new code has to work with the new table. That is obvious, and your tests check it. But the old code has to work with the new table as well. No test of the new release checks this, because the old code is no longer in the branch.</p>
<h3>See it break</h3>
<p>Our menu stores the price in whole rupees. Now somebody wants to sell coffee for 25 rupees and 50 paise. The best way to store money is in the smallest unit, so the column should hold paise, and it should be named so. One line renames the column and another multiplies by 100. The program below is the old release, and it is running. Then the migration of the new release is applied by hand, as a new copy would do at its start.</p>
[[rename]]
<p>The first request got the two dishes. The migration was done in an instant and reported success. The second request, sent to the same program, got a 500. In the log there is a short sentence: the column price does not exist. Nobody has touched the program. It fails with each request until it is stopped.</p>
<p>How bad is that? Work it out for a normal day. The rollout takes 4 minutes, and the service gets 50 requests a second. At the beginning all requests go to old copies, at the end none, so on average it is half. That makes 4 × 60 × 50 / 2 = 6,000 failed requests, for a change that was correct, tested and reviewed.</p>
<h3>There is no way back either</h3>
<p>Now imagine that the new release has a different mistake, and you want the old one back. This is normally the best thing about rolling deployments. You start the old version again and have peace. But the old version needs the column <code>price</code>, and that is gone. By renaming you have burned the bridge. You would need another migration in the middle of the trouble, and in a hurry.</p>
<p>So a second reason joins the first. A migration must fit the running release for the time of the rollout. And it must go on fitting it for as long as you may want to return, which is usually some days.</p>
<h3>Which changes are harmless</h3>
<p>Ask for each change what the old code would say about it.</p>
<ul>
<li>A new table is unknown to it. It does not mind.</li>
<li>A new column that may be empty or has a default does not disturb it either. Its inserts do not name the column, and the database fills it in.</li>
<li>A new column without a default that must not be empty breaks each old insert.</li>
<li>A removed or renamed column breaks each query that names it.</li>
<li>A new strict rule breaks the old code if it still writes what the rule forbids.</li>
</ul>
<p>Take the third line and follow it once, since it is the one that catches careful people. Somebody adds <code>veg boolean not null</code> to a table that is empty in the test system. It works there. In production the table has 50 rows, and PostgreSQL refuses at once, because these rows would have no value. So the author adds the values and tries again. Now the table is changed. A minute later an old copy inserts a dish. Its sentence names <code>name</code> and <code>price</code> and nothing else. The database looks for a value for <code>veg</code>, finds neither a value nor a default, and refuses the row. With <code>default false</code> both problems would not have existed.</p>
<p>There is a pattern in this. Adding is harmless, taking away and becoming stricter are not. One small warning belongs to the second line. If the old code uses <code>select *</code> and counts on the number or the order of the columns, even an addition can hurt it. Name your columns. JPA always does so.</p>
<h3>How to find it before the guests do</h3>
<p>Since your tests run the new code, you need one more test that runs the old code against the new table. It is simpler than it sounds. In the build, take the image or the jar of the release that is running in production, start it on a database to which the new migrations have been applied, and send it the ten most important requests. If all come back with 200, the overlap is safe. If this is too much work for your team, let the reviewer ask one question for each migration, and write it into the template of the review. Can the release that is running now live with this?</p>
<h3>A pause for maintenance</h3>
<p>There is an honest alternative. Put up a sign, stop the service, change the table, start the new version. For an internal tool that nobody uses at night this is perfectly good, and cheaper than everything that follows. Do it consciously and announce it. The wrong way is the one in the middle, where you believe that the change is so quick that nobody will notice. The change took a millisecond. It was not the duration that hurt.</p>
''', kw=['rolling deployment', 'zero downtime', 'rename column', 'backward compatible migration', 'column does not exist', 'BadSqlGrammarException', 'rollback of a release', 'maintenance window', 'spring.flyway.target', 'store money in paise', 'select *', 'additive change']),
    part('expand', '🌉', 'Expand and contract: the same change without broken requests', '''
<p>A town has an old bridge that is too narrow. Nobody would tear it down on Friday and begin the new one on Monday. The new bridge is built beside the old one. When it stands, the traffic is led over it, lane by lane. The old bridge stays for a while, empty. When everybody is sure, it is taken away. For some weeks the town pays for two bridges, and in return nobody ever had to swim.</p>
<p>The pattern for databases is the same and is called <b>expand and contract</b>. First you add the new beside the old, that is the expanding. Then the code moves over. At the end the old is removed, that is the contracting. The picture is weak in one point, and it is the point that costs the most work. A car uses one bridge at a time. But a price has to be right in both columns as long as anybody may read either of them.</p>
<h3>Find the steps by asking what each release needs</h3>
<p>We want to come from <code>price</code> in rupees to <code>price_paise</code>. Let us not learn a list by heart, but find it.</p>
<p>Release A is running. It knows only <code>price</code>. We may add the new column, but it has to be allowed to be empty, since A will go on inserting rows without it. That is migration V2.</p>
<p>Next, a release should read the new column. It cannot do so yet, because the old rows have nothing in it. We could fill them. But as long as A is running, it creates new rows with a gap. So we first need a release that writes <b>both</b> columns and still reads the old one. This is B. When the last copy of A is gone, no new gaps can appear, and only then is it time to fill the old ones. That is V3.</p>
<p>Now all rows have both values, and a release can read the new column. This is C. It must go on writing the old one, because copies of B are still running and read it. When the last B is gone, nobody reads the old column. V4 allows it to be empty, and release D stops writing it. When the last C is gone and some days have passed, V5 drops it.</p>
<p>So the order comes from one question: who is still running? Between two steps there has to be a complete rollout.</p>
<h3>The five steps in a real run</h3>
<p>To keep the program short, one setting chooses which release it plays. Look at the two <code>switch</code> blocks before you read the output. The first says who reads what, the second who writes what.</p>
[[expand]]
<p>Release A took in a dosa for 120 rupees. Then B arrived with V2, and the table shows what we predicted. The three old dishes have a gap in the new column. The tea, written by B, has both values. Nobody noticed the gaps, because B reads <code>price</code>.</p>
<p>With C came V3, and all gaps are filled, 60 rupees became 6000. C reads the new column, and all dishes have a price. Look at the coffee. It costs 2550 paise, and in the old column it says 25. A whole number of rupees cannot hold the 50 paise. As long as the old column exists, the new one can express things that the old one cannot. You have to decide what the old code should see in this case. Here it is a coffee that is a little too cheap on the pages of B, for the few minutes of the rollout. If that were not acceptable, you would forbid prices with paise until B is gone.</p>
<p>D wrote a lassi with the new column alone, after V4 had lifted the duty from the old one. And after V5 the table has the shape that we wanted from the start. No request failed at any step.</p>
<h3>Be hasty on purpose</h3>
<p>The animation shows the columns and the running copies side by side. First take the way of the rename. Then take the five steps, and after that add one of the two typical mistakes.</p>
<div class="viz" data-viz="jexpand"></div>
<p>If you fill while A is still running, all looks well for days. The error appears one release later, for the one dish that A wrote after the filling. That is what makes it nasty. If you drop the old column while C is still running, the error appears at once. Of the two, the quiet one is worse.</p>
<h3>What it costs, and when to skip it</h3>
<p>One rename has become three releases and four migrations. For a week the code contains a double write that every reader asks about. And somebody has to remember the last step. Many databases are full of columns that were meant to be dropped last spring. Write the ticket for V5 on the day you write V2.</p>
<p>So ask first whether the change is worth it. A column with an unlucky name may keep it. In JPA you can write <code>@Column(name = "price")</code> on a field called <code>priceRupees</code>, and the code is readable without touching the database. For a new meaning, as here from rupees to paise, there is no such shortcut. The general idea, with other kinds of data and with larger moves, is the topic of the chapter on changing data while the system runs in System Design. You do not need it to go on here.</p>
<h3>The belief that a flag is enough</h3>
<p>Some say that a feature flag solves all this, since the new code can be switched off. A flag chooses the code. The database has no such switch. If the old column is gone, no flag brings it back. Flags are a good tool to go from B to C without a rollout, just as our program does with its setting. They do not replace the order of the steps.</p>
''', kw=['expand and contract', 'parallel change', 'dual write', 'backfill', 'zero downtime migration', 'rename column safely', 'drop column safely', 'not null later', 'feature flag', '@Column name', 'price in paise', 'release order', 'compatibility window']),
    part('locks', '🚧', 'The queue in front of the table: locks that stop everybody', '''
<p>In a library any number of people can read in the big hall at the same time. Once a year the floor is polished, and for this the hall must be empty. The polisher comes at ten. One reader is deep in his book. The polisher waits politely at the door, and the rule of the house is that nobody may enter past him. So the next visitor, who only wants to look up one word, waits behind him. Soon there are forty people on the stairs. Inside sits one man who reads. The polishing would take one minute.</p>
<p>PostgreSQL works by the same rule. Whoever reads a table takes a weak <b>lock</b> on it, one that gets along with other readers and with writers. Most forms of <code>ALTER TABLE</code> need the strongest lock, <code>ACCESS EXCLUSIVE</code>, which gets along with nobody. It has to wait for everyone who is inside, and everyone who comes later waits behind it. The library is kinder in one respect. The people on the stairs can see the reason. In your service there are only slow requests, and the database reports no error.</p>
<h3>A short lock that is long</h3>
<p>Adding an empty column to a table takes a few milliseconds, even for a hundred million rows. Since PostgreSQL 11 that is also true if it has a fixed default value, because the value is noted in one place and not written into each row. So people think that the change is harmless. The work is short. The waiting is what hurts, and its length is decided by somebody else, by the longest transaction that happens to be open.</p>
<p>The following script plays this with three sessions. A report reads the table and keeps its transaction open for 3 seconds. After half a second the migration arrives. After another half a second a guest wants to read a single row.</p>
[[locks]]
<p>In the first run the guest came at 1.0 seconds and had his answer at 3.1. He waited for two seconds to read one row, and he would have got along with the report perfectly. He waited because the migration stood in front of him. In the second run the migration was given a limit, a <code>lock_timeout</code> of 800 milliseconds. It gave up with an error before the report was finished, the queue was gone, and the guest had his answer after less than half a second, while the report was still reading. The table has not changed. You try again a little later, and at some point the hall is empty.</p>
<div class="scenario"><b>A real event</b><p>The payment company GoCardless described how a migration stopped their API for about 15 seconds. It added a foreign key, which needs a strong lock on both tables. A long query was running on one of them. The migration waited behind the query, and normal requests waited behind the migration until they timed out. One of their conclusions is to set a lock timeout for migrations. <a href="https://gocardless.com/blog/zero-downtime-postgres-migrations-the-hard-parts/">Zero-downtime Postgres migrations, the hard parts</a></p></div>
<h3>Move the times yourself</h3>
<p>Give the report 10 seconds in the animation, and look at the last guest. Then set a limit of 800 milliseconds. At last let the report be shorter than half a second.</p>
<div class="viz" data-viz="jlock"></div>
<p>Without a limit the wait of the guests grew with the report. With a limit it could never be longer than the limit. This is why the line belongs into every migration, whether it looks harmless or not. In Spring you can set it for all of them at once, with <code>spring.flyway.init-sqls: "set lock_timeout = '2s'"</code>. The statement is run on the connection of Flyway before the files.</p>
<h3>Changes that read the whole table</h3>
<p>Some changes hold the strong lock for real work. If you make a column required with <code>set not null</code>, PostgreSQL has to look at each row, whether one is empty. On a large table this takes seconds or minutes, with the door closed. For this there is a detour in several statements.</p>
[[notnull]]
<p>The first adds a rule that holds only for new rows. <code>not valid</code> means that the old rows are not checked yet, so it is done at once. The second checks the old rows, but with a weak lock that lets others read and write. The third then finds the proof ready and needs no look at the rows. The fourth removes the helper. Put the second into a file of its own, because locks are kept until the end of the transaction, and one file is one transaction. The same detour works for foreign keys.</p>
<h3>An index while the shop is open</h3>
<p>A normal <code>create index</code> lets others read and stops all writing until it is finished. On a large table that can take minutes. The word <code>concurrently</code> builds it more slowly and lets writing go on. It cannot run inside a transaction, and here a trap is waiting that costs many people an evening. The next run shows it, together with the way out.</p>
[[index]]
<p>Flyway noticed the special statement and wrote non-transactional behind it. And then nothing happened. After twelve seconds the view of PostgreSQL shows two sessions of our program. One has an open transaction and does nothing. The other builds the index and waits for a lock. The first is Flyway itself, which guards its history table with a transaction, so that no second copy migrates at the same time. The build waits until all older transactions are finished. Each waits for the other, for ever.</p>
<p>With the setting <code>spring.flyway.postgresql.transactional-lock: false</code> the guard uses another kind of lock without an open transaction. The second start was finished at once. The <a href="https://documentation.red-gate.com/fd/flyway-postgresql-transactional-lock-setting-277579114.html">documentation of Flyway</a> asks for it with exactly this kind of statement. Set it from the first day.</p>
<h3>What to look at</h3>
<p>If your service becomes slow during a release, ask <code>pg_stat_activity</code> for sessions with <code>wait_event_type = 'Lock'</code>, before you suspect the code. And look for the reader in the hall. A transaction that has been open for an hour, perhaps because somebody left a tool open and went to lunch, turns each small migration into an outage.</p>
''', kw=['ACCESS EXCLUSIVE', 'lock_timeout', 'lock queue', 'ALTER TABLE blocks', 'CREATE INDEX CONCURRENTLY', 'transactional-lock', 'flyway hangs', 'pg_stat_activity', 'NOT VALID', 'VALIDATE CONSTRAINT', 'set not null large table', 'init-sqls', 'GoCardless', 'invalid index', 'long running transaction']),
    part('fill', '🪣', 'Fill a million rows without closing the door', '''
<p>A road of ten kilometres needs a new surface. You could close all of it for a month. The work would be done without interruption, and nobody could drive to work. Road builders close one kilometre at a time. The traffic slows down at one place, moves on, and in the end the road is new. The whole takes a few days longer, because the machines have to be moved nine times. No driver ever waited for longer than a few minutes.</p>
<p>Filling a new column in all existing rows is called a <b>backfill</b>. It is the step V3 from before, and with three dishes it was one line. With three hundred thousand rows it is a road. A closed kilometre is a set of rows that are <b>locked</b>. An <code>update</code> locks each row that it changes, and it lets go only at the commit. There is one difference to the road, and it is in our favour. Readers are not disturbed. In PostgreSQL they see the old value of a row until the new one is final. Only those who want to change the same row have to wait.</p>
<h3>Measure the wait and not the work</h3>
<p>The program fills a column twice, once with one large update and once in packets of 5,000 rows. During that time a second thread plays a cashier. She changes single rows all over the table, one after the other, and notes how long she had to wait at most. Before you look, guess for both ways how long the filling takes and how long the cashier waits.</p>
[[fill]]
<p>Compare the two columns of numbers. For the work there is hardly a difference. The packets needed about as long as the single update. For the cashier the difference is large. With the single update she waited nearly as long as the whole work took, since she met a row that was already changed and not yet final. With the packets her longest wait was a few hundredths of a second at most. The last line shows that no row was forgotten.</p>
<p>This was a small table on a fast machine, and all rows were already in memory. Now calculate with 100 million rows. If a row takes 2.4 thousandths of a millisecond, that makes 100,000,000 × 0.0024 = 240,000 milliseconds, or 4 minutes. In real life it is more, because the data has to be read from the disk. A guest who waits for four minutes is a guest who has left. With packets of 5,000 it stays at about 5,000 × 0.0024 = 12 milliseconds for each.</p>
<h3>Choose the size of a packet</h3>
<p>Smaller is not always better, since each commit costs something too. Play with the size and look at the comparison at the end. Try 100, and then 50,000.</p>
<div class="viz" data-viz="jfill"></div>
<p>Very small packets make the whole work longer, because the commits begin to dominate. Very large ones bring the waiting back. In between there is a wide valley in which everything is good enough. Start with a few thousand rows and look at how long one packet takes. If it is below a tenth of a second, leave it.</p>
<h3>Three things that make a backfill calm</h3>
<p>First, find the packets by the primary key, as our program does with <code>id &gt; ? and id &lt;= ?</code>. A loop that asks each time for the next 5,000 rows without a value looks simpler. But it has to search for them, and towards the end, when most rows are done, it searches for longer and longer.</p>
<p>Second, make it possible to begin again. The condition <code>paise is null</code> leaves out what is finished. If the program is stopped in the middle, all complete packets are safe, and the next run fills the rest. With a single update a stop after 3 minutes and 50 seconds throws everything away.</p>
<p>Third, take a breath. A pause of some milliseconds between two packets gives the disk and the copies of the database time to follow. PostgreSQL also keeps the old version of each changed row for a while and has to clean up. If you change all rows at once, the table is nearly twice as large for a time. In packets the space of the first ones can be used again by the later ones.</p>
<h3>Where such a program should run</h3>
<p>Flyway runs each file as one transaction, before the application starts. A long backfill in a file therefore has two faults. It is one single packet, and it delays the start. The platform may think that the new copy is dead and stop it in the middle. So split the task. The shape of the table is changed by Flyway, in milliseconds. The filling is done by a job, for example a <code>CommandLineRunner</code> that you start once with a special setting, or a scheduled method. When it is finished, the next migration only checks that no gap is left, and makes the column required. For a few thousand rows all this is exaggerated. Then one line in a file is right.</p>
<h3>The mistake that is made with good intentions</h3>
<p>People like to put the whole loop into one method and write <code>@Transactional</code> above it, because writing methods should have it. Then all packets are in one transaction. All rows stay locked until the last one is done, and the effort was for nothing. In this case the missing annotation is right. Each statement commits by itself. If you want a method for a packet with several statements, put it into another bean, and you know from chapter 5 why.</p>
<h3>Watch while it runs</h3>
<p>Write a line to the log every hundred packets, with the last id and the time for a packet. If a packet suddenly takes ten times as long, stop the job and look for the reason. Stopping has to be cheap, and with these three habits it is.</p>
''', kw=['backfill', 'batch update', 'row lock', 'packet size', 'resume', 'idempotent job', 'primary key range', 'long transaction', 'bloat', 'vacuum', 'CommandLineRunner job', 'replication lag', 'large table update', '@Transactional on a loop']),
    part('practice', '🧭', 'In production: many copies, old databases and the way back', '''
<p>On a ship two officers take over the watch at midnight. If both write into the log book at once, the page becomes unreadable. If neither does, because each thinks the other will, the page stays empty. So there is a rule. Whoever gets the pen first writes. The other waits, reads what was written, and signs.</p>
<p>When a new release starts with three copies, all three find a migration that is due. They need such a rule. We have seen the pen already, in the last part it caused a problem. It is a lock on the database that Flyway takes before it looks. A ship has two officers who know each other. Your copies do not, and it works just the same, because the lock is in the one place that all of them share.</p>
<h3>Two copies at the same moment</h3>
<p>Here two copies of the same jar are started together on an empty database. The second migration is slowed down by four seconds, so that they surely meet.</p>
[[two]]
<p>One copy found an empty schema and did both migrations. The other waited for more than four seconds. When it got the pen, it looked into the history, found version 2 and had nothing to do. Which copy is first is chance. Nothing was done twice, and you did not have to configure anything for it.</p>
<p>You can also read something else from this output. The second copy took more than four seconds longer to start, although it did nothing. With ten copies and a migration of two minutes, nine copies stand in line for two minutes, and a platform that expects an answer after one minute will stop and restart them. Then it looks as if the release had failed, while the first copy is still working. This is the practical reason to keep migrations short.</p>
<h3>At the start, or before it</h3>
<p>It is convenient that the application migrates by itself. On your own machine and in small services it should stay like that. Larger teams often separate the two. A step in the delivery runs the migrations once, and only then are new copies started, with <code>spring.flyway.enabled: false</code>. There are three reasons. A failed migration then stops the release before anything has been replaced. A long one does not delay the start. And the rights can be separated. The user for migrations may change tables, while the user of the application may only read and write rows. If somebody finds a hole in the application, he cannot drop a table with it. For this case Boot has <code>spring.flyway.user</code> and <code>spring.flyway.password</code>, so the two users can also differ inside one program.</p>
<h3>Why there is no undo button</h3>
<p>Beginners look for a command that takes back the last migration. Flyway has something like that only in its paid editions, and even there it is a second file that you write yourself. The reason is not greed. Think of V5, which dropped the column. An undo could create the column again, but not the values in it. For everything that destroys data, undo is a wish and not a function.</p>
<p>The usual answer is called <b>roll forward</b>. If a migration was wrong, write a new one that repairs it. With expand and contract you will rarely need this in a hurry, because after each step the old release still works. You go back with the code and leave the table alone. The way back was paid for in advance.</p>
<h3>The backup that you have tried</h3>
<p>Before a step that removes something, you want a backup. And a backup is worth only as much as the last attempt to restore it.</p>
<div class="scenario"><b>A real event</b><p>On 31 January 2017 somebody at GitLab removed the wrong database directory during a repair. Then the team turned to the backups. The place where the daily copies should have been was empty. The backup program had an older version than the database and failed each time, and the mails about it had been rejected by the mail server. About six hours of changes were lost, with an estimate of 5,000 projects, 5,000 comments and 700 new accounts. <a href="https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/">Postmortem of the database outage</a></p></div>
<p>So put a date for it into the calendar. Once a month, restore the last backup into an empty database and start your application against it. Flyway then tells you with its first lines which version the backup has. If it takes three hours, you also know how long an emergency would last.</p>
<h3>Try it with as many rows as production has</h3>
<p>A migration that takes 8 milliseconds on a test table with 50 rows says nothing about a table with 50 million. The mistakes of the last two parts are all invisible with little data. Keep one copy of the database with a realistic size, with made up or masked names, and run each migration there first with a clock beside it. Also test against the real PostgreSQL and not against a small replacement in memory such as H2. H2 has other locks, other types, and it does not know <code>concurrently</code>. Chapter 8 shows tests with a real database.</p>
<p>There is one more use for this copy. Run the migration there while a small program sends requests, as our cashier did in the last part. The duration of a migration is interesting, but what your guests feel is the longest wait of a request during that time. If you write down only one number, take that one.</p>
<h3>A checklist for the review</h3>
<p>These questions fit on a card beside the screen. Together they cover this chapter.</p>
<div class="tw"><table class="jt"><tr><th>Question</th><th>If the answer is no</th></tr>
<tr><td>Can the running release live with it?</td><td>split it into expand and contract</td></tr>
<tr><td>Is it a new file with a higher number?</td><td>do not edit what was applied</td></tr>
<tr><td>Is there a lock_timeout?</td><td>set it for all migrations</td></tr>
<tr><td>Does it finish without reading all rows?</td><td>use not valid, concurrently or a job</td></tr>
<tr><td>Can we go back with the code alone?</td><td>wait with the removal</td></tr></table></div>
<p>If all five are answered with yes, the change is boring, and that is the highest praise a migration can get. The belief that migrations are dangerous by nature comes from doing several of these steps at once, on a Friday, in one file. In small steps, each of them is dull, and you can do them at eleven in the morning.</p>
''', kw=['several instances', 'advisory lock', 'spring.flyway.enabled', 'migration job', 'roll forward', 'undo migration', 'least privilege', 'spring.flyway.user', 'backup restore test', 'GitLab 2017', 'H2 versus PostgreSQL', 'migration review checklist', 'production sized data']),
    part('lab', '🧪', 'Hands on lab, assignments and solutions', '''
<p>In this lab you give the shop from chapter 5 a diary, break it on purpose and change a column while the program is running. Plan about 70 minutes. You need JDK 25, curl and PostgreSQL with <code>psql</code>. Chapter 1 and chapter 5 show how to install them on Windows, macOS and Linux. The script with the locks needs a Bash shell. On Windows use Git Bash, or open three windows of psql and type the lines by hand, which is even more instructive.</p>
<div class="lab"><p><b>Lab: change the wheel while driving.</b></p>
<ol>
<li>Generate a project at start.spring.io with Spring Web, JDBC API, Flyway Migration and PostgreSQL Driver, artifact <code>menu</code>, Java 25. Create an empty database <code>menu</code>.</li>
<li>Write V1 and V2 from the first part. Start twice and read the lines of Flyway.</li>
<li>Look into <code>flyway_schema_history</code> with psql.</li>
<li>Change one character in V1 and start. Then undo it.</li>
<li>Write a V3 with a mistake in its second statement. Check with <code>\\dt</code> that nothing was left behind. Repair the file and start again.</li>
<li>Start the program in one terminal and rename the column by hand in another. Send a request. Rename it back.</li>
<li>Now do it with expand and contract. Write down for each step which releases may be running.</li>
<li>Open a transaction in psql with <code>begin</code> and a select, and leave it open. Start a migration in a second window, with and without <code>lock_timeout</code>.</li>
</ol></div>
<h3>Assignments</h3>
<p>Try each one before you open its solution. The programs in the solutions were run for this page.</p>
<div class="assign">
<div><b class="lv">Easy</b>Sort these changes into harmless for the running release and not harmless: a new table, a new column with a default, a new required column without a default, a longer limit for a name, a shorter limit for a name, a dropped column that no code has used for a month.
<details class="sol"><summary>Solution</summary><p>Harmless are the new table, the new column with a default, the longer limit and the dropped column that is not used. The required column without a default breaks each old insert. The shorter limit breaks the old code as soon as somebody enters a long name, and before that the existing rows may already violate it. The dropped column is tempting to call dangerous. The danger is only in the word used, so prove it by searching the code of all running releases and all reports.</p></details></div>
<div><b class="lv">Medium</b>Your company has a database that was built by hand and has never seen Flyway. Its shape is the one of V1. Bring it under Flyway without losing data, and let V2 be applied.
<details class="sol"><summary>Solution</summary>[[sol-base]]<p>The first start refuses, since Flyway finds tables but no diary, and it does not guess. With a <b>baseline</b> you tell it that this database is already at version 1. It writes one row for that and goes on with V2. New databases get V1 as a normal file. It would be tempting to leave out V1 and to begin with V2. Then nobody could build a new database any more. Switch the setting off again when all old databases have been treated, otherwise a wrong address in the settings would be accepted without a word.</p></details></div>
<div><b class="lv">Medium</b>A colleague merges a file with the number 2.1 after version 3 has been applied. Show what happens and name two ways out.
<details class="sol"><summary>Solution</summary>[[sol-late]]<p>Flyway lists the late file and does not start. The better way is a new number above 3, since this file was never applied anywhere that matters. The other way is <code>spring.flyway.out-of-order: true</code>, which the message also names. It is tempting because it is quick. But from then on two databases can have had the same files in different orders, and some day this will make a difference.</p></details></div>
<div><b class="lv">Hard</b>The column <code>name</code> should be split into <code>name</code> and <code>language</code>, where the language is required for new dishes. Plan the releases and the migrations. Say after each step whether you could go back to the release before.
<details class="sol"><summary>Solution</summary><p>First V1 adds <code>language</code>, allowed to be empty. Release A does not notice it, and you can go back. Release B writes the language with each new dish and can read rows without one. Going back to A is possible, but A will create gaps again. When no A is running, a job fills the old rows. Then a migration makes the column required. From now on A cannot be used any more, since its inserts would fail, so wait until you trust B. No column has to be dropped, because <code>name</code> stays. It is tempting to add the column with <code>not null default 'en'</code> at once. That is quick and does not break A, but it claims something about old dishes that nobody has checked, and later nobody can tell a true value from a guess.</p></details></div>
<div><b class="lv">Hard</b>A migration consists of the lines <code>alter table orders add column note text;</code> and <code>update orders set note = '';</code> in one file. The table has 20 million rows. Explain what the guests experience and write a better plan.
<details class="sol"><summary>Solution</summary><p>Both lines are in one transaction. The first takes the strongest lock and is finished in a moment, but locks are kept until the commit. The update then runs for minutes, and during all this time nobody can read or write the table. Each line alone would have been bearable, for readers at least. The better plan has a file with the first line and a <code>lock_timeout</code>, and a job that fills in packets. Best of all is to ask whether the empty text is needed. An empty column says no note just as well, and then the update disappears. It is tempting to repair this only with the lock timeout. It limits the waiting for the lock and not the time for which you keep it.</p></details></div>
</div>
<h3>What you take with you</h3>
<p>Each change is a file that runs once, and an applied file is never edited. A migration has to fit the release that is running. So add first, move the code, and remove last. A waiting <code>ALTER TABLE</code> stops everybody behind it, and a limit protects you. Large fillings are done in packets, outside of the start. In the next chapter somebody stands at the door of your service and asks who you are.</p>
''', kw=['migration lab', 'assignments', 'solutions', 'baseline-on-migrate', 'baselineVersion', 'existing database', 'out-of-order', 'split a column', 'lock kept until commit']),
]

INFO = {'title': 'Change the house while people live in it', 'panels': [
    panel([['e', '📔'], ['t', 'V2__add_veg.sql', {'b': 1, 'size': 11}]], 'A diary', 'Each file runs once.', 'Never edit an applied one.'),
    panel([['e', '🌉'], ['t', 'add, move, remove', {'b': 1, 'size': 11}]], 'Two bridges', 'Old code must still work.', 'Remove it last.'),
    panel([['e', '🚧'], ['t', "lock_timeout = '2s'", {'b': 1, 'size': 10}]], 'The queue', 'A waiting ALTER stops all.', 'Give up and try again.'),
    panel([['e', '🪣'], ['t', '5,000 rows, commit', {'b': 1, 'size': 10}]], 'In packets', 'Short locks, many commits.', 'Begin again at the gaps.')],
    'remember': 'The history table knows what each database has received. Correct with a new file and never with an eraser. For some minutes the old and the new release use the same table, so add first and remove last, with a full rollout in between. Limit the wait for locks, build indexes concurrently, and fill large tables in packets.'}

REAL = [
    ['⏳', 'GoCardless, an API stopped by a waiting migration', 'A foreign key needed a strong lock, a long query was in the way, and all requests queued behind the migration for about 15 seconds. <a href="https://gocardless.com/blog/zero-downtime-postgres-migrations-the-hard-parts/">The hard parts</a>'],
    ['💾', 'GitLab, 31 January 2017', 'After a wrong delete the daily backups turned out to be empty, because the backup program was older than the database and its warnings never arrived. About six hours of changes were lost. <a href="https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/">Postmortem</a>'],
    ['🔒', 'Flyway and concurrently', 'The documentation asks for transactional-lock false when a file builds an index concurrently. On this page you can see the program wait for itself without it. <a href="https://documentation.red-gate.com/fd/flyway-postgresql-transactional-lock-setting-277579114.html">Flyway setting</a>'],
]

SAY = [
    say('top', 'Welcome', 'Welcome to migrations. You will change tables while the program is running, and nobody will notice.',
        'Migrations में स्वागत है। Program चलता रहेगा और हम tables बदलेंगे।',
        'Migrations ಗೆ ಸ್ವಾಗತ. Program ನಡೆಯುತ್ತಿರುವಾಗಲೇ tables ಬದಲಿಸೋಣ.',
        'Migrations କୁ ସ୍ୱାଗତ। Program ଚାଲୁଥିବାବେଳେ tables ବଦଳାଇବା।',
        'مرحبًا بك في ترحيل قاعدة البيانات. ستغير الجداول والبرنامج يعمل دون أن يلاحظ أحد.',
        'Willkommen bei den Migrationen. Du änderst Tabellen, während das Programm läuft, und niemand merkt es.'),
    say('diary', 'The diary', 'Each change is a file with a number. The database writes down which files it has received.',
        'हर बदलाव एक number वाली file है। Database लिख लेता है कि कौन सी files लग चुकी हैं।',
        'ಪ್ರತಿ ಬದಲಾವಣೆ ಒಂದು ಸಂಖ್ಯೆಯ file. Database ಅದನ್ನು ದಾಖಲಿಸುತ್ತದೆ.',
        'ପ୍ରତି ପରିବର୍ତ୍ତନ ଗୋଟିଏ ନମ୍ବର ଥିବା file। Database ତାହା ଲେଖି ରଖେ।',
        'كل تغيير ملف له رقم، وقاعدة البيانات تسجل الملفات التي طُبقت عليها.',
        'Jede Änderung ist eine Datei mit einer Nummer. Die Datenbank schreibt auf, welche sie schon bekommen hat.'),
    say('refuse', 'Saying no', 'An applied file is history. Correct it with a new file and not with an eraser.',
        'जो file लग चुकी है वह इतिहास है। सुधार नई file से कीजिए।',
        'ಹಳೆಯ file ಅನ್ನು ಬದಲಿಸಬೇಡಿ, ಹೊಸ file ಬರೆಯಿರಿ.',
        'ପୁରୁଣା file ବଦଳାନ୍ତୁ ନାହିଁ, ନୂଆ file ଲେଖନ୍ତୁ।',
        'الملف المطبق صار تاريخًا، فصححه بملف جديد لا بممحاة.',
        'Eine angewendete Datei ist Geschichte. Berichtige sie mit einer neuen Datei und nicht mit dem Radiergummi.'),
    say('rolling', 'Two programs', 'During a rollout old and new copies use the same table. A rename breaks the old ones.',
        'Rollout के समय पुरानी और नई copies एक ही table इस्तेमाल करती हैं। नाम बदलने से पुरानी टूट जाती है।',
        'Rollout ಸಮಯದಲ್ಲಿ ಹಳೆಯ ಮತ್ತು ಹೊಸ copies ಒಂದೇ table ಬಳಸುತ್ತವೆ.',
        'Rollout ବେଳେ ପୁରୁଣା ଓ ନୂଆ copies ଗୋଟିଏ table ବ୍ୟବହାର କରନ୍ତି।',
        'أثناء النشر تستخدم النسخ القديمة والجديدة الجدول نفسه، وإعادة التسمية تكسر القديمة.',
        'Während des Ausrollens nutzen alte und neue Kopien dieselbe Tabelle. Ein Umbenennen macht die alten kaputt.'),
    say('expand', 'Two bridges', 'Add the new column, write both, fill the gaps, read the new one, and drop the old one last.',
        'नया column जोड़िए, दोनों में लिखिए, खाली जगह भरिए, नया पढ़िए और पुराना सबसे अंत में हटाइए।',
        'ಹೊಸ column ಸೇರಿಸಿ, ಎರಡಕ್ಕೂ ಬರೆಯಿರಿ, ಹಳೆಯದನ್ನು ಕೊನೆಗೆ ತೆಗೆಯಿರಿ.',
        'ନୂଆ column ଯୋଡ଼ନ୍ତୁ, ଦୁଇଟିରେ ଲେଖନ୍ତୁ, ପୁରୁଣା ଶେଷରେ ହଟାନ୍ତୁ।',
        'أضف العمود الجديد واكتب في الاثنين واملأ الفراغات ثم اقرأ الجديد واحذف القديم أخيرًا.',
        'Füge die neue Spalte hinzu, schreibe beide, fülle die Lücken, lies die neue und lösche die alte zuletzt.'),
    say('locks', 'The queue', 'An ALTER TABLE that waits stops everybody behind it. Give it a time limit.',
        'जो ALTER TABLE इंतज़ार करता है, वह अपने पीछे सबको रोकता है। उसे समय सीमा दीजिए।',
        'ಕಾಯುವ ALTER TABLE ಎಲ್ಲರನ್ನೂ ತಡೆಯುತ್ತದೆ. ಸಮಯ ಮಿತಿ ಕೊಡಿ.',
        'ଅପେକ୍ଷା କରୁଥିବା ALTER TABLE ସମସ୍ତଙ୍କୁ ଅଟକାଏ। ସମୟ ସୀମା ଦିଅନ୍ତୁ।',
        'أمر ALTER TABLE المنتظر يوقف كل من خلفه، فضع له مهلة.',
        'Ein wartendes ALTER TABLE hält alle hinter sich auf. Gib ihm eine Zeitgrenze.'),
    say('fill', 'In packets', 'Fill large tables in packets with a commit after each. Nobody waits longer than one packet.',
        'बड़ी tables को packets में भरिए और हर packet के बाद commit कीजिए।',
        'ದೊಡ್ಡ tables ಅನ್ನು packets ನಲ್ಲಿ ತುಂಬಿ, ಪ್ರತಿ ಬಾರಿ commit ಮಾಡಿ.',
        'ବଡ଼ tables କୁ packets ରେ ଭରନ୍ତୁ ଏବଂ ପ୍ରତି ଥର commit କରନ୍ତୁ।',
        'املأ الجداول الكبيرة على دفعات مع تثبيت بعد كل دفعة، فلا ينتظر أحد أكثر من دفعة.',
        'Fülle große Tabellen in Paketen mit einem Commit nach jedem. Niemand wartet länger als ein Paket.'),
    say('practice', 'In production', 'Several copies share one lock. There is no undo, so keep the old release working and test your backup.',
        'कई copies एक lock साझा करती हैं। Undo नहीं है, इसलिए backup को आज़माइए।',
        'Undo ಇಲ್ಲ, ಆದ್ದರಿಂದ backup ಅನ್ನು ಪರೀಕ್ಷಿಸಿ.',
        'Undo ନାହିଁ, ତେଣୁ backup କୁ ପରୀକ୍ଷା କରନ୍ତୁ।',
        'تتشارك النسخ قفلًا واحدًا. لا يوجد تراجع، فأبقِ الإصدار القديم صالحًا وجرّب النسخة الاحتياطية.',
        'Mehrere Kopien teilen sich eine Sperre. Es gibt kein Zurück, also halte die alte Version lauffähig und probiere dein Backup aus.'),
    say('lab', 'Lab', 'Give the shop a diary, break it on purpose, and change a column while it runs.',
        'Shop को diary दीजिए, जान बूझकर तोड़िए और चलते हुए column बदलिए।',
        'Shop ಗೆ diary ಕೊಡಿ, ನಡೆಯುತ್ತಿರುವಾಗ column ಬದಲಿಸಿ.',
        'Shop କୁ diary ଦିଅନ୍ତୁ, ଚାଲୁଥିବାବେଳେ column ବଦଳାନ୍ତୁ।',
        'امنح المتجر دفترًا، واكسره عمدًا، وغيّر عمودًا أثناء عمله.',
        'Gib dem Laden ein Tagebuch, mache es mit Absicht kaputt und ändere eine Spalte im Betrieb.'),
]

QUIZ = spread([
    quiz('e', 'How does Flyway know that a file has already been applied to a database?', ['It looks into a table in that database', 'It looks at the date of the file', 'It asks git', 'It keeps a list inside the jar'], 0, 'Where is the notebook?', 'The table flyway_schema_history is in the same database as your tables, so each database knows its own state. The jar is the same everywhere and cannot know it.'),
    quiz('e', 'Which file name does Flyway accept as version 3?', ['V3__add_note.sql', 'V3_add_note.sql', '3__add_note.sql', 'add_note_V3.sql'], 0, 'Count the underscores.', 'It needs the capital V, the number and two underscores. With one underscore the file is not recognised as a migration, and that is the most common slip.'),
    quiz('e', 'You find a mistake in V4, which runs in production. What do you do?', ['Write V5 that corrects it', 'Correct V4 and deploy again', 'Delete the row for V4 in the history', 'Rename V4 to V5'], 0, 'The bookkeeper has no eraser.', 'Only a new file reaches the databases that already have V4. An edit leads to a checksum error there, and deleting the row would run the file a second time.'),
    quiz('e', 'Why can a release not simply rename a column during a rolling deployment?', ['Old copies are still running and use the old name', 'PostgreSQL cannot rename columns', 'A rename takes hours', 'Flyway forbids it'], 0, 'The night shift still has the old forms.', 'The rename itself is quick and allowed. The old copies ask for a column that is gone, and each of their requests fails until they are stopped.'),
    quiz('m', 'Which release has to be completely gone before you fill the gaps in the new column?', ['The one that writes only the old column', 'The one that writes both', 'The one that reads the new column', 'None, the order does not matter'], 0, 'Who can still make new gaps?', 'As long as it runs, it inserts rows without the new value, also after the filling. The gap shows up only when a later release reads the new column, and that makes it hard to find.'),
    quiz('m', 'An ALTER TABLE needs 5 ms of work. Why can it stop a service for 20 seconds?', ['It waits for a long transaction, and everybody else waits behind it', 'It copies the table', 'PostgreSQL restarts afterwards', 'Flyway makes a pause'], 0, 'The polisher at the door of the library.', 'The strong lock gets along with nobody. While it is waiting, new readers are queued behind it. Adding a column does not copy the table.'),
    quiz('m', 'What does lock_timeout = 2s protect you from?', ['From waiting longer than 2 seconds for a lock', 'From holding a lock longer than 2 seconds', 'From statements longer than 2 seconds', 'From two migrations at once'], 0, 'Read the name slowly.', 'It limits the waiting in the queue. Once the lock is there, the statement may take as long as it wants. For the duration of a statement there is statement_timeout.'),
    quiz('m', 'A migration file fails at its third statement on PostgreSQL. What is left?', ['Nothing of this file', 'The first two statements', 'An entry in the history that says failed', 'The database is locked'], 0, 'One file, one transaction.', 'PostgreSQL takes back create and alter as well. With MySQL the first two would stay, and that is what many people remember.'),
    quiz('h', 'create index concurrently hangs for ever when Flyway runs it. Why?', ['It waits for the open transaction with which Flyway guards its history', 'The table is too large', 'The index already exists', 'Hibernate holds a lock'], 0, 'Who is idle in transaction?', 'The build waits for all older transactions, and one of them belongs to Flyway itself. With transactional-lock set to false the guard needs no open transaction. An existing index would give an error and not silence.'),
    quiz('h', 'Two people fill a table with 50 million rows. One uses a single update, one uses packets of 5,000. What differs most?', ['How long others wait for a locked row', 'The result', 'The number of rows that are written', 'Whether readers see half values'], 0, 'Look at the cashier.', 'The work and the result are nearly the same. The single update keeps every changed row locked until the end. Readers see the last final value of each row in both cases.'),
    quiz('h', 'The loop with the packets is inside one @Transactional method. What is the effect?', ['All rows stay locked until the last packet is done', 'It becomes faster and is otherwise the same', 'Each packet gets its own transaction', 'The method fails'], 0, 'When are locks released?', 'Locks are kept until the commit, and there is only one commit. The packets are then only decoration. The missing annotation is right here.'),
    quiz('h', 'V5 has dropped the old column, and then a mistake is found in release D. What is the best move?', ['Repair D and release it, since release C can no longer run', 'Start release C again', 'Undo V5 and get the values back', 'Restore the backup of last night'], 0, 'The bridge is gone.', 'C writes the dropped column and would fail. An undo could bring back the column but not its values, and a backup would throw away a day. That is why the last step waits for some days.'),
])

CALC = [
    calc('e', 'A team has 4 databases and has made 35 changes by hand. How many single steps had to be done without a mistake?', '140', 'Every change on every database.', ['<span class="eq">4 × 35 = 140</span>', 'With Flyway it is 35 files, and each database does the rest by itself.']),
    calc('e', 'A database is at version 6. The jar contains the versions 1 to 9. How many files are applied at the start?', '3', 'Only the higher ones.', ['Due are 7, 8 and 9.', '<span class="eq">9 − 6 = 3</span>']),
    calc('m', 'A rename breaks all old copies. The rollout takes 6 minutes, the service gets 40 requests a second, and on average half of them reach old copies. How many requests fail?', '7200', 'All requests, then half of them.', ['<span class="eq">6 × 60 × 40 = 14,400</span>', '<span class="eq">14,400 / 2 = 7,200</span>']),
    calc('m', 'A report has been running for 2 seconds and needs 9 seconds in all. Now an ALTER TABLE arrives without a lock_timeout. How many seconds does a guest wait who comes 1 second after it?', '6', 'When does the report end?', ['The report needs 9 − 2 = 7 more seconds.', 'The guest comes 1 second later: <span class="eq">7 − 1 = 6</span>', 'The few milliseconds of the ALTER TABLE come on top.']),
    calc('m', 'A table has 1,200,000 rows, filled in packets of 5,000. How many commits are made?', '240', 'Rows by packet size.', ['<span class="eq">1,200,000 / 5,000 = 240</span>']),
    calc('h', 'Each of these 240 packets takes 30 ms, and there is a pause of 20 ms after each. How many seconds does the filling take?', '12', 'Add work and pause first.', ['<span class="eq">30 + 20 = 50 ms</span>', '<span class="eq">240 × 50 = 12,000 ms = 12 s</span>', 'Nobody waits longer than about 30 ms.']),
    calc('h', 'With expand and contract a change needs the releases B, C and D. You release once a week, on Mondays, and drop the old column one week after D. B goes out on the 1st. On which day of the month is the column dropped?', '22', 'Three steps of a week.', ['B on the 1st, C on the 8th, D on the 15th.', '<span class="eq">15 + 7 = 22</span>']),
]

T = {
    'slug': 'java-spring-migrations', 'title': 'Database migrations with Flyway in Spring Boot', 'short': 'Migrations with Flyway', 'emoji': '📔', 'module': MODULE, 'minutes': 90, 'added': '2026-12-25', 'spring': True,
    'lead': 'Tables change as long as a program lives, and the shop does not close for it. This chapter gives your database a diary, shows what happens when somebody edits it, breaks a running program with one correct line, and then makes the same change in five steps that nobody notices. You will watch a queue grow in front of a table and fill 300,000 rows while others go on working.',
    'desc': 'Flyway 12 in Spring Boot 4.2 on real PostgreSQL: versioned migrations, the history table and checksums, edited, broken and late files, repeatable migrations, rolling deployments and why a rename breaks them, expand and contract in five steps, ACCESS EXCLUSIVE locks and lock_timeout, NOT VALID constraints, create index concurrently and the Flyway lock setting, backfills in packets, several copies at once, baseline, roll forward and tested backups. Every output comes from a real run.',
    'summary': 'Files with a number and a history table, what Flyway refuses and why, old and new code on one table, expand and contract, lock queues with lock_timeout, indexes without stopping writes, filling large tables in packets, and habits for production, with a lab, assignments and solutions.',
    'keywords': ['Flyway', 'database migration', 'Spring Boot Flyway', 'expand and contract', 'zero downtime', 'rolling deployment', 'lock_timeout', 'backfill', 'CREATE INDEX CONCURRENTLY', 'checksum mismatch', 'baseline', 'PostgreSQL ALTER TABLE'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
