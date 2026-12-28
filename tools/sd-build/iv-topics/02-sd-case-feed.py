# Interviews 8.2: news feed and notifications. Checked against High Scalability, "The Architecture Twitter Uses to Deal with
# 150M Active Users" (8 July 2013, a report of Raffi Krikorian's talk "Timelines at Scale": 300,000 timeline reads and 6,000 writes
# per second, feeds built when somebody writes and kept in Redis with at most 800 entries, 3 copies, inactive users left out, 3.5 s
# for the median delivery to 1 million followers and up to 5 minutes at the 99th percentile, merging of very large accounts at read
# time as a plan), LinkedIn, "FollowFeed" (March 2016: fan-out on read, writing would need 62 times the data), Facebook, "Serving
# Facebook Multifeed" (10 March 2015: aggregators ask about 20 leaves that hold recent actions in memory), LinkedIn, "Air Traffic
# Controller" (1 March 2018: over a billion requests per day, partitioned by recipient, complaints cut in half), Apple, "Sending
# notification requests to APNs" (one stored notification for each app, 4 KB, apns-collapse-id up to 64 bytes) and the Firebase Cloud
# Messaging documentation (four collapse keys, 100 stored messages, at most 28 days). The load numbers are assumptions of our
# design. The programs ran on Postgres 16 and Redis 7. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-case-feed')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


def answer(q, weak, good, why):
    return (f'<h4>{q}</h4><p><b>A weak answer.</b> &ldquo;{weak}&rdquo;</p><p><b>A good answer.</b> &ldquo;{good}&rdquo;</p><p>{why}</p>')


K.code('estimate', r'''
# The feed in numbers: is it cheaper to deliver every post or to collect at every reading?
people = 100_000_000                 # open the app on a normal day
opens = 10                           # feeds opened by each of them per day
posts = 20_000_000                   # new posts per day
followers = follows = 200            # on average
DAY = 86_400

reads = people * opens / DAY
writes = posts / DAY
deliver = writes * followers
collect = reads * follows
print(f"feeds opened      {reads:12,.0f} per second, {reads * 5:12,.0f} in the busy hour")
print(f"new posts         {writes:12,.0f} per second, {writes * 5:12,.0f} in the busy hour")
print(f"deliver: writes   {deliver:12,.0f} per second, {deliver * 5:12,.0f} in the busy hour")
print(f"collect: looks    {collect:12,.0f} per second, {collect * 5:12,.0f} in the busy hour")
print(f"collecting is {collect / deliver:.0f} times as much work")
print(f"stored feeds      {people * 800 * 16 / 1e12:.2f} TB for 800 entries of 16 bytes each")
''')

K.code('rank', r'''
# From candidates to a page: a score for each post, and never two posts of one author in a row.
candidates = [
    # author, hours old, closeness 0..1, likes
    ("asha", 1, 0.9, 12), ("asha", 2, 0.9, 40), ("asha", 3, 0.9, 5),
    ("star", 1, 0.2, 9000), ("star", 6, 0.2, 20000),
    ("carl", 20, 0.8, 3), ("dev", 4, 0.5, 30),
]


def score(post):
    author, hours, closeness, likes = post
    interest = closeness + 0.1 * len(str(likes))       # digits: 10 times the likes count only a little more
    return interest / (hours + 2) ** 0.8               # an old post sinks


ranked = sorted(candidates, key=score, reverse=True)
for post in ranked:
    print(f"{score(post):.3f}  {post[0]:4s} {post[1]:2d} h old, {post[3]:,} likes")

page, rest = [], ranked
while rest:
    pick = next((p for p in rest if not page or p[0] != page[-1][0]), rest[0])
    page.append(pick)
    rest = [p for p in rest if p is not pick]
print("by score:    ", " ".join(p[0] for p in ranked))
print("on the page: ", " ".join(p[0] for p in page))
''')

FANOUT = r'''
# Three ways to build the same feed, on a real Redis: deliver everything, collect everything, or a mix.
import os
import random

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
random.seed(7)
USERS, STAR, PAGE, KEEP = 2000, 0, 20, 800
follows = {u: {STAR} | set(random.sample(range(1, USERS), 20)) - {u} for u in range(1, USERS)}
follows[STAR] = set()
followers = {u: [f for f in follows if u in follows[f]] for u in range(USERS)}
posts = [(n, STAR if n % 20 == 0 else random.randrange(1, USERS)) for n in range(1, 401)]
print(f"{USERS:,} people, star has {len(followers[STAR]):,} followers, the others {sum(len(followers[u]) for u in range(1, USERS)) / (USERS - 1):.0f} on average")
print(f"{len(posts)} posts, {sum(a == STAR for _, a in posts)} of them by star\n")


def write(way, limit):
    """Save each post in the list of its author. Up to limit followers, put its number into their feeds too."""
    done, pipe = 0, r.pipeline(transaction=False)
    for n, author in posts:
        pipe.zadd(f"{way}:own:{author}", {n: n})
        done += 1
        if len(followers[author]) <= limit:
            for f in followers[author]:
                pipe.zadd(f"{way}:feed:{f}", {n: n})
                pipe.zremrangebyrank(f"{way}:feed:{f}", 0, -KEEP - 1)
                done += 1
    pipe.execute()
    return done


def read(way, user, limit):
    """The feed itself, and the lists of all authors who are not delivered."""
    keys = [f"{way}:feed:{user}"] if limit else []
    keys += [f"{way}:own:{a}" for a in follows[user] if len(followers[a]) > limit]
    found = []
    for key in keys:
        found += r.zrange(key, 0, PAGE - 1, desc=True)
    return sorted(map(int, found), reverse=True)[:PAGE], len(keys)


readers = random.sample(range(1, USERS), 300)
pages = {}
print("way                       writes   lists looked at for one page")
for name, way, limit in (("deliver everything", "push", 10 ** 9), ("collect everything", "pull", 0), ("deliver up to 1,000", "mix", 1000)):
    done = write(way, limit)
    got = [read(way, u, limit) for u in readers]
    pages[way] = [page for page, _ in got]
    print(f"{name:22s} {done:9,}   {sum(k for _, k in got) / len(got):6.1f}")
print("\nall three give every reader the same page:", pages["push"] == pages["pull"] == pages["mix"])
'''

NOTIFY = r'''
# Notifications on a real Postgres: a repeated event, a bundle of likes, and a worker that dies at the worst moment.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "postgresql://localhost/postgres"), autocommit=True)
db.execute("CREATE TABLE seen (event_id text PRIMARY KEY)")
db.execute("""
    CREATE TABLE notice (
        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        user_id text, topic text, people int, last_who text, state text DEFAULT 'waiting')""")
db.execute("CREATE UNIQUE INDEX one_open_bundle ON notice (user_id, topic) WHERE state = 'waiting'")


def event(event_id, user, topic, who):
    with db.transaction():                                   # both rows or none
        new = db.execute("INSERT INTO seen VALUES (%s) ON CONFLICT DO NOTHING RETURNING event_id", (event_id,)).fetchone()
        if not new:
            return print(f"  {event_id} known already, nothing to do")
        n = db.execute("""
            INSERT INTO notice (user_id, topic, people, last_who) VALUES (%s, %s, 1, %s)
            ON CONFLICT (user_id, topic) WHERE state = 'waiting'
            DO UPDATE SET people = notice.people + 1, last_who = excluded.last_who
            RETURNING people""", (user, topic, who)).fetchone()[0]
        print(f"  {event_id} {who} likes {topic}: the bundle holds {n}")


screen = {}                                                  # what the phone shows: one line for each collapse id
sounds = 0


def push_service(collapse_id, text):
    global sounds
    sounds += 1
    screen[collapse_id] = text


def worker(name, dies=False):
    row = db.execute("SELECT id, user_id, topic, people, last_who FROM notice WHERE state = 'waiting' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED").fetchone()
    if row is None:
        return print(f"  {name}: nothing waits")
    number, user, topic, people, who = row
    text = f"{who} likes {topic}" if people == 1 else f"{who} and {people - 1} others like {topic}"
    push_service(f"{user}/{topic}", text)
    print(f"  {name} sent: {text}")
    if dies:
        return print(f"  {name} dies before it can write that down")
    db.execute("UPDATE notice SET state = 'sent' WHERE id = %s", (number,))


print("events arrive")
for number, who in ((1, "asha"), (2, "carl"), (2, "carl"), (3, "dev")):
    event(f"e{number}", "ben", "your photo", who)
print("the workers")
worker("worker 1", dies=True)
worker("worker 2")
worker("worker 2")
print("the phone of Ben made", sounds, "sounds and shows", list(screen.values()))
'''

K.lesson('feel', 'What is new among your friends', f'''
<h3>A newspaper for each house</h3>
<p>Imagine a village in which everybody writes little notes: a new baby, a photo of a cake, a goat that ran away. There is a printer who makes a newspaper every morning. But it is a strange newspaper. Each house gets an edition of its own, and in it are only the notes of those people whom this house has asked for. Ben wants to hear about Asha and Carl, and about the famous singer who once lived here. His neighbour wants other names. When Ben opens his door, his paper must lie there, complete and up to date, with the best notes on top.</p>
<p>This is a news feed. The notes are posts, the people Ben has asked for are the accounts he follows, and his edition is the page that he sees when he opens the app. The comparison breaks when we look at the clock. A newspaper comes once a day. Ben opens the app ten times a day, and each time he expects a new edition within the blink of an eye, including a note that was written a minute ago.</p>
<h3>What it feels like when it works</h3>
<p>Ben pulls the screen down with his thumb, and twenty posts appear. He scrolls, and the next twenty are there before he reaches the end. A post that he has seen does not come again. Asha posts a photo, and when she opens her own page a second later, it is there. She would be worried if it were not. Whether Ben sees it after one second or after ten makes no difference to him, because he does not know that it exists. Keep this difference in mind. It gives us ten seconds of freedom, and the whole design lives on them.</p>
<p>And then there is the second half of the product. When somebody answers him, Ben&rsquo;s telephone makes a sound although the app is closed. This is a notification. If it comes at the right time it is the best part of the product, and if there are forty of them during dinner, it is the reason why he deletes the app.</p>
<h3>The simple version and the hour in which it dies</h3>
<p>We begin with one database. A table holds the posts, another holds who follows whom, and the feed is a single question: give me the newest twenty posts of all the people whom Ben follows. For a village this is perfect. It is always correct, there is nothing to keep in step, and you can build it in a day.</p>
<p>Now look at the work behind the question. If Ben follows 200 people, the database walks to 200 places in the index of posts, picks up the newest of each and sorts them. Say that this costs 10 ms of work for one processor core, which is modest. A machine with 32 cores then manages 3,200 feeds per second. At the evening peak we expect almost 58,000 per second, as we will calculate in a moment. That would be 18 large machines that do nothing but answer the same question again and again, and most of the answers have not changed since a minute ago. We are cooking the same soup from raw vegetables for every spoon.</p>
<p>Could we not simply cache the finished page of each person for a minute? It helps when Ben opens the app twice in the same minute, but he does not. He comes back after an hour, and by then the page is old. The cache would be filled ten times a day for each person and be used almost never. And a few people make the question even worse than the average. Somebody who follows 5,000 accounts costs 25 times as much as Ben, and he is usually the one who opens the app most often. So the average looks bad, and the slowest pages look terrible, and they belong to our best customers.</p>
<h3>The questions before the drawing</h3>
<p>You ask how many people use it on a day, and propose 100 million. You ask how often they open the feed, and propose 10 times. You ask how fresh it must be, and the interviewer says that a few seconds are fine. You ask about the largest account, because you have a suspicion. He smiles and says 30 million followers. You ask in which order the posts appear. By interest and not only by time, but the ranking model itself is the work of another team. You ask what happens when a post is deleted or a person is blocked. It must disappear at once, since anything else is a scandal.</p>
{cfg('what we agreed on', """Functions      write a post     open the feed and scroll     get notified on the phone
Not now        the ranking model, advertising, stories that vanish
Load (a)       100 million people a day, 10 feeds each, 20 million new posts, 200 follows on average
Largest case   one account with 30 million followers
Speed          a feed page within 200 ms, a new post visible to followers within 5 s
Correctness    own posts at once, deleted or blocked posts never again
May be wrong   the order, a like count, a post that arrives a few seconds late""", None, 'text')}
<p>The last line is as important as the others. A feed is a suggestion. Nobody can say which post should be on place 7, so nobody can prove that we were wrong. That is the opposite of a bank account, and it allows us many shortcuts. The line above it lists the exceptions. A post that appears although it was deleted is not a small error in the order. It is a broken promise.</p>
<p>There is one more thing hidden in the list. The two halves of the product have opposite wishes. The feed waits until Ben comes, and it may be generous, because he can scroll past what he does not like. The notification goes to Ben while he is doing something else, and it must be stingy, because every wrong one costs a piece of his trust. The same event, a photo by Asha, may therefore belong into the feed of everybody and ring for nobody. We will design two paths which share only the beginning.</p>
<h3>What makes this problem special</h3>
<p>In the last chapter one link was read by many people, and everybody got the same answer, so a cache solved nearly everything. Here every person gets another answer. A copy of Ben&rsquo;s feed is of no use to anybody else. So the question is no longer where to keep copies. It is <em>when</em> to do the work, in the moment when somebody writes or in the moment when somebody reads. Many people believe that this is a question of taste. It is a question of arithmetic, and we do the arithmetic next.</p>
''', kw=['news feed', 'timeline', 'requirements', 'followers', 'case study', 'home feed'])

K.lesson('numbers', 'Deliver or collect: the arithmetic decides', f'''
<h3>The milk and the bakery</h3>
<p>In some streets the milkman puts a bottle in front of every door before breakfast. In the same streets nobody delivers cake. For cake you walk to the bakery. The reason is simple. Everybody drinks milk every morning, so one tour saves two hundred walks. Cake is bought rarely and by few, so a daily tour with cake would mostly carry it past closed doors.</p>
<p>A post can travel in both ways. We can put it into the feed of each follower as soon as it is written. This is called <b>fan-out on write</b>, or push. One thing becomes many, like the folds of a fan that opens. Or we leave the post with its author, and when Ben opens his feed we collect from everybody he follows. This is <b>fan-out on read</b>, or pull. The picture of the milk is right about the main point, which is to compare how often something is made with how often it is wanted. It does not show that some milkmen would have to serve 30 million doors with a single bottle, and we will come to them.</p>
<h3>Let people do the work, and count</h3>
<p>The animation has two authors. Asha is followed by Ben and Carl, and Star is followed by all six. Play the first setting and count the writes. Then play the second and look at what happens each time Ben reads.</p>
{viz('sdiafan')}
<p>With delivery, three posts cost 13 writes: one for each post itself, and then 2, 6 and 2 for the followers. Each reading was a single look. With collecting there were only 3 writes, but every reading cost 2 looks, because Ben follows two people. If he followed 200, it would be 200. Now play the last setting. Star writes four times and Ben looks once. There are 31 writes, and five of six feeds were filled for nobody. So neither way is better by nature. It depends on how many writes and how many reads there are, and on how many people stand between them.</p>
<h3>Our village by hand</h3>
<p>100 million people open the feed 10 times. That is 1,000 million per day, and divided by 86,400 seconds it is about 11,600 per second, or about 58,000 in the busy hour with our usual factor of five. There are 20 million new posts per day, 231 per second. If each author has 200 followers on average, delivery means 231 × 200, about 46,000 small writes per second. Collecting means 11,600 × 200, about 2.3 million looks per second.</p>
{run('estimate')}
<p>The program confirms it and adds the busy hour. Look at the last but one line. Collecting is 50 times as much work as delivering. The 200 appears on both sides, so it cancels out, and what is left is the relation between feeds opened and posts written, 1,000 million against 20 million. This is the rule to remember: <b>deliver when reading is much more frequent than writing</b>. If you set opens to 1 and posts to 200 million, the relation turns round, and collecting wins by a factor of two.</p>
<p>The last line is the price of delivery. We store a feed for everybody. Not the posts themselves, only their numbers, 16 bytes for each entry with its author and time. With the newest 800 entries for each of 100 million people that is 1.28 terabytes. It should lie in memory, since it is written and read all day. With two copies it is about 2.6 terabytes, some 40 machines with 64 gigabytes each. Costly and possible.</p>
<h3>The calls and the tables</h3>
{cfg('the calls of the feed', """POST /v1/posts
Idempotency-Key: 91ab...
{"text": "The goat is back", "photo": "p/77/3f2a.jpg"}
201 Created
{"id": 9114, "created_at": "2026-12-25T18:03:11Z"}

GET /v1/feed?limit=20
200 OK
{"posts": [...20 of them...], "next": "eyJiZWZvcmUiOjkwNTV9"}

GET /v1/feed?limit=20&after_bookmark=eyJiZWZvcmUiOjkwNTV9""", None, 'text')}
<p>The feed is read in pages. The answer carries a bookmark, a sealed text that says where the next page begins. We do not use page numbers. While Ben reads page 1, three new posts arrive on top, and page 2 would then begin with three posts that he has just seen. The chapter on API styles shows this accident step by step. The photo is not part of the call. The phone uploads it to the object store first and names only the place.</p>
<p>Behind the calls are three kinds of data, and each has its own question.</p>
{table(['Data', 'The question', 'Key', 'Where'], [
    ['Post', 'Give me these 20 posts by number', 'post id, ordered by time', 'Database, split by post id, with a cache in front'],
    ['Posts of one author', 'The newest posts of Star', 'author, then post id', 'Database, the newest ones also in memory'],
    ['Who follows whom', 'All followers of Asha. And: whom does Ben follow', 'Two tables, one for each direction', 'Database, split by the first person'],
    ['Feed', 'The newest entries for Ben', 'user, then post id', 'Memory. It can be built again from the others']])}
<p>Two rows deserve a word. The follow table exists twice, because the two questions run in opposite directions, and a table that is sorted by follower cannot quickly answer who the followers are. And the feed is only a convenience. If a machine with feeds dies, we lose nothing that matters. We build the feed of Ben again by collecting once, which is slow for him alone and only once. So we need no expensive promises for this memory, no waiting for a disk and no backup.</p>
<p>The posts themselves are the smallest part of the bill, which surprises many people. 20 million posts per day with 1 kilobyte of text and data are 20 gigabytes per day, or about 7 terabytes per year. That fits on a handful of database machines, split by post number. The photos are far larger, but they lie in the object store and travel through a CDN, as you learned in the chapters on both. So the expensive thing in a news feed is not what people write. It is the sorting of who should see it.</p>
<h3>Leave out the sleepers</h3>
<p>There is a simple way to save much of the work. Many accounts have not opened the app for a month. Filling their feeds is cake in front of closed doors. So we deliver only to people who were here in the last 30 days. If a sleeper comes back, we collect once to build his feed, and from then on he gets deliveries. In a report about Twitter from 2013, which we look at in the next lesson, exactly this rule appears.</p>
<p>It is a common mistake to choose one of the two ways because a large company does so. A company with the same product and other habits of its users may be right with the opposite choice, and you will see two that were. Take your own two numbers, divide them, and say the result aloud.</p>
''', kw=['fan-out on write', 'fan-out on read', 'push', 'pull', 'estimate', 'feed storage', 'bookmark', 'pagination', 'data model'])

K.lesson('star', 'Thirty million letters from one author', f'''
<h3>The post office on the day of the prize</h3>
<p>A small post office handles the letters of a town without trouble. Then the national lottery decides to send a letter to every household in the country, and it brings all of them to this one counter. The clerks work without a break. It takes two days. The lottery does not mind. But behind its thirty million letters stands an old woman with a birthday card for her grandson, and she waits for two days too.</p>
<p>The lottery is an author with 30 million followers, and the clerks are the workers that put posts into feeds. The queue between them is our message queue. The birthday card is a post by a girl with 150 followers, and it shows what is really bad about this day. A famous post that arrives late is a pity. Ordinary posts that arrive late because of it are a failure of the whole product. The only thing that does not fit is the solution of a real post office, which would open a second counter for ordinary letters. We will do that too, and something better.</p>
<h3>Calculate the wait</h3>
<p>We planned 231,000 deliveries per second for the busy hour. Let us give the workers 300,000. The post of the star alone needs 30,000,000 ÷ 300,000 = 100 seconds. We promised five. In the animation several people post in the same moment, and the workers take one post after the other. Look at the third author, who has only 150 followers.</p>
{viz('sdiaburst')}
<p>In the first setting the star is ready after 1.7 minutes, and so is everybody who stood behind. The girl with 150 followers needed less than a thousandth of a second of work and waited 100 seconds for it. In the second setting we buy nearly seven times as many workers. The wait falls to 15 seconds, which is still too long, and on all other days these machines stand idle. In the third setting we change the rule instead of the power. Authors with more than 100,000 followers are not delivered. Their posts stay in one place, and readers collect them. Now the slowest delivery ends after 0.3 seconds.</p>
<h3>Why the mix works</h3>
<p>This is called the <b>hybrid</b> way. It works because of how fame is distributed. Perhaps one account in ten thousand has more than 100,000 followers. A normal reader follows a handful of them, say five. So for most posts we deliver, and at reading time we look at one stored feed and at five lists of famous authors, six looks in place of two hundred. And these five lists are wonderful to cache, because millions of readers ask for the same ones. The famous are bad for delivery for the very reason that makes them good for collecting: everybody wants the same thing.</p>
<p>The next program does all three ways on a real Redis, with 2,000 people, one star whom everybody follows and 400 posts. It counts the writes and the lists that are looked at. At the end it compares the pages of 300 readers, because a clever method that shows something else would be worthless.</p>
{real('fanout', FANOUT, at(FANOUT, ('follows = {', 'Everybody follows the star and 20 others.'), ('followers = {', 'The other direction, which we need for delivery.'), ('zremrangebyrank', 'Keep only the newest 800 entries of a feed.'), ('if len(followers[a]) > limit', 'Whoever was not delivered must be collected.'), ('for name, way, limit in', 'A single number, the limit, turns one way into the other.')),
       needs=('redis',), why='It builds the same feeds in three ways and counts the work of a real Redis.')}
<p>Delivering everything took 47,851 writes for 400 posts, and 40,000 of them belonged to the star, who wrote only 20 of these posts. Each page then needed a single look. Collecting everything took 400 writes, one for each post, and every page needed 21 looks, since each person follows 20 others and the star. The mix took 7,871 writes and 2 looks. So one additional look for each page saved 84 percent of the writes. This is an unusually good trade, and the reason lies in the numbers of the star, not in the program.</p>
<p>Look at the last line before you believe anything else. All 300 pages were equal in all three ways. That is what allows us to change the limit on a running system, up or down, without anybody noticing. If you set the limit to 10, a part of the ordinary authors becomes collected too, and the looks per page go up while the writes go down. The limit is a dial between two bills.</p>
{story('Timelines with 800 entries', '8 July 2013, a report of a talk by Raffi Krikorian of Twitter', '<p>The site High Scalability wrote down what Twitter told about its home timelines at that time. About 300,000 timelines were read per second, against some 6,000 writes. So a new post was put into the timelines of the followers, which lay in Redis with at most 800 entries and three copies. People who had not logged in for 30 days were left out. Reaching 1 million followers took 3.5 seconds in the middle case and up to five minutes in the worst one percent. Merging the posts of very large accounts only at reading time was described as a plan.</p>', 'https://highscalability.com/the-architecture-twitter-uses-to-deal-with-150m-active-users/')}
{story('The other choice, also with reasons', 'March 2016, LinkedIn', '<p>LinkedIn described its system FollowFeed, which builds the feed when somebody reads. Two reasons stand out. In their measurements, delivering would have needed 62 times as much stored data. And their order depends on a ranking model that is improved all the time. With delivered feeds in a fixed order, every new model would mean rebuilding them. So each index node keeps the recent actions of its members, scores them when asked and returns only its best ones.</p>', 'https://engineering.linkedin.com/blog/2016/03/followfeed--linkedin-s-feed-made-faster-and-smarter')}
<p>Both were right. The first had 50 times as many reads as writes and an order by time. The second had a ranking that changed with each experiment. If somebody asks you for the best way to build a feed, the honest answer is a question about these two things.</p>
<h3>Under the surface: how delivery is done safely</h3>
<p>A post is first saved in the database, together with a note in an outbox table, so that no post is saved without being announced. The outbox is the pattern from the chapter on delivery: both rows are written in one transaction, and a separate program carries the note into the queue. Then the followers are divided into parts of 1,000, and each part is one message. If a worker dies in the middle, only its part is done again. Doing it twice is harmless, because an entry with the same post number is written over itself. And the parts of large authors go into a second queue with its own workers, so that the birthday card never waits behind the lottery again.</p>
<p>What about a person who is famous since this morning? The limit is checked at each post. For the posts before the change the entries stay in the feeds, for those after it they are collected, and at reading the two are merged and doubles are removed. So nothing has to be moved. Whoever removes the doubles by post number is safe in every such in-between state.</p>
<h3>What it costs and how you notice trouble</h3>
<p>The mix has two paths where there was one, and both must be tested, watched and explained to new colleagues. For a product in which nobody has more than 10,000 followers, for example the news inside a company, leave it out and just deliver. Watch the age of the oldest message in each delivery queue, not its length, since one message may mean one entry or a thousand. And watch the number of lists for each page. If it creeps up, the limit is too low for how people follow today.</p>
<p>The belief to drop is that a star is a problem of speed. You saw that seven times the speed did not repair it. It is a problem of shape: one item with an enormous number of receivers. When you meet such a shape, change who does the work before you buy more workers.</p>
{see('system-design', 'sd-delivery', 'Idempotency, exactly once and the outbox', 'How a post and its announcement are saved together, and why repeated messages do no harm.')}
''', kw=['celebrity', 'hybrid fan-out', 'queue', 'head of line', 'Redis sorted set', 'Twitter', 'LinkedIn', 'FollowFeed', 'limit'])

K.lesson('page', 'From numbers to a page that Ben enjoys', f'''
<h3>The waiter with six plates</h3>
<p>A guest orders the tasting menu. The waiter does not bring the whole kitchen. He collects six small things from six stations, looks whether one of them contains nuts, because this guest must not eat nuts, arranges them so that not all fish stands in one corner, and brings a single plate. What the guest sees was put together in the last ten seconds, from things that were prepared long before.</p>
<p>Opening a feed is this last tour. The prepared things are the delivered feed and the lists of famous authors. Looking for nuts is the check whether Ben may see each post at all. Arranging is the ranking. The plate is the page of twenty. The picture forgets only that our guest will ask for the next plate in eight seconds, and that it must not repeat anything from the first.</p>
<h3>First: the newest from several lists</h3>
<p>We have one stored feed and five lists of stars, each sorted by time. We need the newest from all of them, without loading them completely. The trick is as old as sorting itself. The newest of all must be on top of one of the lists, so we compare only the tops, take the largest, let that list move up by one and compare again. This is a <b>merge</b>. Follow it with three lists and watch how few posts are touched.</p>
{viz('sdiamerge')}
<p>For five posts on the page only 8 of 12 were touched, and with real lists of 800 entries it would still be about 5 plus one for each list. The page ended at post 90, and that is the bookmark. The next request says: older than 90. It does not matter how many new posts arrived on top in the meantime. In practice we do not take the bare time but the post number, which begins with the time and is unique, as we built it in the chapter on ids. Two posts in the same millisecond would otherwise be a place where one gets lost.</p>
<h3>Second: from numbers to posts</h3>
<p>So far we have only numbers. The texts, names, photos and likes are fetched now, for all twenty at once, from a cache in front of the post database. This step is called <b>hydration</b>, because dry numbers are filled with water. It is a good thing that the feed holds only numbers. If Asha corrects a typing error, she changes one post, and it is right in every feed. If we had copied the text into two hundred feeds, the wrong word would live on in some of them.</p>
<p>It is also the right moment to look for nuts. The post was put into the feed an hour ago. Since then Asha may have deleted it, or made her account private, or Ben may have blocked her. So we check while reading, every time. Cleaning up all feeds after a deletion is possible, but it takes time, and a machine may be down at that moment. The check at reading makes the promise, and the cleaning only saves space. You know this pair from the expired texts in the last chapter.</p>
<p>That means that some of the twenty fall out. So we fetch 60 candidates for a page of 20. If too many still fall out, we take another round, and we stop after two rounds and show fewer. A page with 17 posts is no problem. A page that loads for four seconds is.</p>
<h3>Third: the order</h3>
<p>By time alone the feed belongs to those who write the most. So the candidates get a score that estimates how much Ben would like to see each one. In large products a learned model does this, and another team owns it. For the design it is enough to know its place and its shape: candidates go in, a number for each comes out, and there is a time limit. If the model does not answer within 50 ms, we show the order by time. Nobody will write to us about it.</p>
<p>A small formula shows how it works. We take how close Ben is to the author, add a little for likes, and divide by the age, so that old posts sink. Then a second rule looks at the page as a whole: never two posts of the same author in a row.</p>
{run('rank')}
<p>Read the scores first. The three newest posts of Asha win, because Ben is close to her and they are fresh. The star has 9,000 likes, but we counted only the number of digits, so popularity lifts him without crushing the friends. Carl is a close friend, but his post is 20 hours old, so it stands at the very end. Now compare the two last lines. By score alone the page would begin with three times Asha. With the second rule she is followed by the star, then Asha again, then dev, and so on until the list is empty. If you change the closeness of star to 0.9, he takes the first place. Every product argues for months about exactly these numbers, and it is good that they sit in one small function.</p>
<h3>Where the 200 milliseconds go</h3>
{steps('A page of 20, added up', [
    'Read the stored feed and the lists of five stars from memory, all six at the same time: 2 ms.',
    'Merge and remove doubles: under 1 ms.',
    'Fetch 60 posts with their authors from the cache, a few from the database: 15 ms.',
    'Check blocks, privacy and deletions: 5 ms, because the lists of blocked people come from memory.',
    'Score 60 candidates: up to 50 ms, then the order by time is used.',
    'Together about 75 ms on our side. The rest is the way to the phone, and the photos come from a CDN while Ben is reading the first line.'])}
<p>The times are assumptions of our design, and you would measure them in the first week. What matters is the shape. The steps that can run side by side do so, the largest one has a limit, and behind the limit there is a simpler answer. The chapter on resilience calls this a fallback.</p>
<h3>Two different ways to have seen everything</h3>
<p>Ben scrolls down and comes back an hour later. A feed by score has no natural order in time, so a bookmark alone cannot say what he has seen. We keep, for each person, the numbers of the last few thousand posts that were really shown on the screen. A Bloom filter is enough for this. If it is wrong, one post is skipped that Ben had not seen, and he will never know. A page that is sorted by score is also kept for some minutes in memory under its bookmark, so that page 2 fits page 1.</p>
<p>Some systems do all of this at reading time and store no feeds at all.</p>
{story('Twenty leaves and one that puts them together', '10 March 2015, Facebook', '<p>Facebook described Multifeed, the system behind its News Feed. The newest actions of everybody lie in the memory of servers called leaves, and about 20 of them hold one complete copy. When somebody opens the feed, another server, the aggregator, asks all leaves, collects what friends did, ranks it and returns the best. Since leaves need memory and aggregators need processors, the two were moved to different kinds of machines, which cut the total consumption of memory and processors by 40 percent.</p>', 'https://engineering.fb.com/2015/03/10/production-engineering/serving-facebook-multifeed-efficiency-performance-gains-through-redesign/')}
<p>It is easy to think that the ranking is the product and everything before it is plumbing. But a perfect order of the wrong candidates is still wrong, and a post that should have been hidden does more harm than ten good ones can repair. Collect enough, check every time, score with a limit, and only then arrange the plate.</p>
{see('system-design', 'sd-api-design', 'API styles', 'Page numbers against bookmarks, shown on a list that grows while you read it.')}
''', kw=['k-way merge', 'cursor', 'hydration', 'ranking', 'candidates', 'privacy check', 'latency budget', 'Multifeed', 'diversity'])

K.lesson('notify', 'The right to make a sound', f'''
<h3>The secretary at the door</h3>
<p>A doctor has a good secretary. All day people want something from the doctor. The secretary does not let everybody in, and she does not send everybody away. The man who has already asked twice about the same bill is told that it is noted. The seller of pens is refused, because the doctor has said so. Five small questions about the holiday plan are put on one sheet for the evening. And when a mother calls whose child cannot breathe, the secretary opens the door without a word.</p>
<p>A notification service is this secretary for millions of doctors at once. The visitors are events from all parts of the product: a like, a comment, a new follower, a shipped order, an advertisement. The door is the sound of the telephone. The evening sheet is the summary. There is one thing the secretary has and we have not. She sees the doctor&rsquo;s face. We must guess from settings and habits when a person wants to be disturbed.</p>
<h3>Why every team must not ring by itself</h3>
<p>In a young product each feature sends its own messages. The comments team sends one for each comment, the photo team one for each like, the marketing team one on every Tuesday. Each of them behaves reasonably, and Ben gets forty sounds during dinner. Nobody sees the forty, because nobody looks from Ben&rsquo;s side. So we need one place through which everything passes and which knows the person. This is the first design decision, and it is more about teams than about machines: features report <em>what happened</em>, and one service decides <em>whether, when and how</em> to tell.</p>
<p>Watch seven events for Ben. Each has to answer the same questions, and where it stops, it is put away. First by day and then at night.</p>
{viz('sdianotif')}
<p>By day the seven events became three sounds. The second like7 was the same message sent twice, which queues do, as you know. The advertisement met the settings. The like was not loud enough and went into the summary. comment8 would have been welcome, but two sounds in one hour are enough. The order rang without using up the allowance, since it is something that Ben has bought and waits for. At night only the order rings, and four others wait for the morning. Try a limit of 1, or put the order twice into the list, and guess the result before you play it.</p>
<h3>The way of an event</h3>
{cfg('from the event to the phone', """comments --+
likes -----+--> queue, divided by receiver --> deciders --> notice table --> senders --> push services --> phone
orders ----+                                    |   |                           |          (or mail)
                                                v   v                           v
                                          settings  what Ben heard        device tokens
                                          of Ben    in the last hour      of Ben""", None, 'text')}
<p>The queue is divided by the receiver, so all events for Ben go to the same decider, one after the other. That is not a detail. The limit of two sounds and the bundling need to know what else has happened to Ben a moment ago. If ten deciders worked on his events at once, each of them would believe that it is sending the first sound. With this division each keeps the state of its own people in memory and needs no locks. You met the idea as the partition key in the chapter on logs and streams.</p>
{story('One gate for all notifications', '1 March 2018, LinkedIn', '<p>LinkedIn described its Air Traffic Controller, which handles more than a billion requests per day and is the last to decide about notifications. It bundles, drops doubles and things the member has seen already, chooses between push and mail, and waits when it is night for the member. Its input is divided by the member, so that everything for one person reaches the same machine and the state can be kept there. The article reports half as many complaints after its introduction.</p>', 'https://engineering.linkedin.com/blog/2018/03/air-traffic-controller--member-first-notifications-at-linkedin')}
<h3>Bundles, doubles and a dead worker</h3>
<p>Now the part that must be exactly right in the database. Four messages come in, and one of them is a repetition. They should become a single line on the phone. And a worker will die in the worst moment, after it has sent and before it has written this down.</p>
{real('notify', NOTIFY, at(NOTIFY, ('CREATE UNIQUE INDEX', 'For each person and topic there can be only one bundle that is still waiting.'), ('INSERT INTO seen', 'The inbox pattern: an event id can be written down only once.'), ("ON CONFLICT (user_id, topic)", 'If a bundle waits already, make it larger instead of adding a new one.'), ('screen[collapse_id]', 'The phone replaces an older line that has the same collapse id.'), ('FOR UPDATE SKIP LOCKED', 'Several workers can take work without waiting for each other.')),
       needs=('pg',), why='It uses a real unique index and a real transaction to bundle events, and then lets a worker die.')}
<p>Follow the output. The first two likes made the bundle grow to 2. The repeated e2 was recognised and changed nothing, and with dev there were three. Worker 1 sent the line and died. For the database nothing had been sent, so worker 2 took the same notice and sent it again. After that nothing was waiting. The phone made 2 sounds for one bundle, and it shows a single line, because both messages carried the same <b>collapse id</b>, a name under which the phone replaces the older message with the newer one.</p>
<p>Why did we not write down first and send afterwards? Then a death in between would mean that Ben never hears of it. We cannot have both, since the push service and our database are two systems without a common transaction. So we choose the harmless mistake. For a like, one sound too many is acceptable. For a code to log in you would choose the same way, because a code that never comes is worse than one that comes twice.</p>
<h3>What the push services promise</h3>
<p>We cannot reach a phone directly. Apple and Google each run a service that keeps one line open to every phone, and we hand our message to them. What they promise is less than many people think. Apple calls its service best effort. If a phone is off, it stores only one notification for each app, usually the latest. Google&rsquo;s service stores up to 100 messages for a device, and if there are more, it throws all of them away and tells the app to load everything from its server when it comes back. Messages that are not delivered within 28 days are dropped at the latest, and a message to an Apple device can have 4 kilobytes.</p>
<p>From this follows a rule for the design. <b>The push is a doorbell and not the letter.</b> The truth lies in our notice table, and the app loads it when it is opened. Never put something into the push that exists nowhere else. And if the doorbell does not ring, nothing is lost but a sound.</p>
{field('notifications in real life', [
    ['A phone was sold, and its new owner sees messages for Ben', 'Bind the device token to the login. Remove it at logout, and when the push service says that it is no longer valid'],
    ['An event storm: a famous post gets 100,000 likes in an hour', 'Bundle by topic and send at 1, 10, 100 and so on. The bundle in the database needs the same care as any hot row'],
    ['It is evening here and three in the morning there', 'Store the time zone of each person and work out the quiet hours from it'],
    ['A campaign to 100 million people', 'A slow lane of its own, spread over hours, so that orders and login codes never wait behind it'],
    ['People switch everything off', 'This is the number to watch. A sound that annoys is paid for with all future ones']])}
<p>Teams often measure the success of notifications by how many were opened, and conclude that more sending is better. For a week it is even true. The better measure is how many people still allow them after three months. One gate, clear questions, a table with the truth and a doorbell that may fail: this is the whole design.</p>
{see('system-design', 'sd-realtime', 'Realtime', 'Open lines to the app while it is on the screen. The push services take over when it is closed.')}
''', kw=['push notification', 'APNs', 'FCM', 'collapse id', 'digest', 'quiet hours', 'deduplication', 'preferences', 'Air Traffic Controller', 'rate limit'])

K.lesson('defend', 'When it breaks, and what you will be asked', f'''
<h3>The fire drill in the theatre</h3>
<p>A theatre does not wait for a fire to find out whether the doors open. Twice a year somebody rings the bell on a quiet afternoon, and the people walk out while a man with a watch counts. Afterwards they know that the left door sticks. We do the same with our drawing. We go from box to box, take each one away in our mind and ask what Ben notices.</p>
<p>The doors are our boxes, and the man with the watch is the interviewer, who will ask these questions in any case. It is better to ring the bell yourself. The difference to the theatre is a comfort: with us most fires are small, and if the design is good, the audience does not even look up.</p>
<h3>The whole drawing</h3>
{cfg('news feed and notifications', """write:  phone --> app server --> post database + outbox --> queue --+--> delivery workers --> feeds in memory
                                                             |        (authors up to 100,000 followers)
                                                             +--> notification deciders --> phone

read:   phone --> app server --+--> feed of Ben in memory        --+
                               +--> newest posts of 5 stars       --+--> merge, fetch posts, check, score --> 20 posts
                               +--> blocks, privacy, seen posts  --+""", None, 'text')}
<p>Two paths meet only in the feeds in memory. The path of writing can stand still, and reading goes on with feeds that are a little old. The path of reading can be overloaded, and no post is lost. When you can say this sentence about a design, it is usually a good one.</p>
<h3>Taking the boxes away</h3>
{table(['What fails', 'What Ben notices', 'What we have prepared', 'The signal'], [
    ['Delivery workers stand still', 'New posts are missing, old ones are there', 'The queue keeps them, his own posts are added from the post database', 'Age of the oldest delivery'],
    ['A machine with feeds dies', 'Nothing, or one slow page', 'A second copy. Without it the feed is collected once and stored again', 'Share of feeds that had to be rebuilt'],
    ['The scoring model is slow', 'The order looks a little dull', 'After 50 ms the order by time', 'Share of pages without scores'],
    ['The cache of posts is empty', 'Pages are slower', 'Fewer posts on a page, one fetch for each post however many ask', 'Load of the post database'],
    ['The push services do not answer', 'No sounds', 'Try again with pauses, drop what is older than an hour, the list in the app is complete', 'Accepted messages by service']])}
<p>The second row hides the most dangerous hour. If one machine dies, a few hundred thousand feeds are rebuilt, and nobody notices. If all feeds are lost at once, for example through a wrong command, 58,000 people per second ask for a feed that must be collected from 200 authors each. That is 11.6 million looks per second, the number from our estimate that made us choose delivery. So we rebuild with a limit, active people first, and show the others the posts of the stars and a friendly sentence. Say this before you are asked. It shows that you see your own memory as a risk.</p>
<h3>What an interviewer asks next</h3>
{answer('Asha posts and opens her own page at once. Is the post there?', 'Yes, delivery takes only a few milliseconds.', 'Not through delivery, because the queue may be long. When Asha reads, we add her own newest posts from the post database, on the primary copy. So she always sees them, and it costs one cheap look.', 'The weak answer describes a normal day as if it were a promise. The good one knows the difference and gives the promise its own small mechanism. This is the guarantee to read your own writes from the chapter on consistency.')}
{answer('How do you choose the limit for famous authors?', '100,000 is what others use.', 'I calculate it. The workers deliver 300,000 entries per second and I promise 5 seconds, so one post may cost at most 1.5 million, and it must not block others, so I go far below that. Then I look at how many such authors a reader follows. If it is more than about ten, the limit is too low. I would make it a setting and move it in small steps.', 'A borrowed number has no reason. The good answer derives the upper end from the promise and the lower end from the reading side, and it treats the number as something that will be changed.')}
{answer('A user unfollows somebody. What happens to the feed?', 'We delete all posts of that person from the feed.', 'At once we change the follow table, and the check at reading hides posts of people he no longer follows. The entries stay in the stored feed and leave it by themselves as new ones come in.', 'Deleting is not wrong, but it is work that can fail halfway. The check exists anyway, because of blocks and deletions, and it makes the promise at the moment it counts.')}
{answer('Why not use a graph database?', 'Followers are a graph, so a graph database is the right tool.', 'Our two questions go one step: who follows Asha, and whom does Ben follow. A table with two keys answers a single step perfectly. I would think of a graph store if we asked for friends of friends of friends.', 'The weak answer chooses by the shape of the data. The good one chooses by the questions, as we learned in the chapter on data models.')}
<h3>Closing the round</h3>
<p>Now the last four minutes. Posts of ordinary people are delivered into feeds in memory, because reading is 50 times as frequent as writing. Posts of the few very large accounts are collected at reading time. Each page is merged, checked and scored within a limit. Notifications pass one gate that knows the person. The weak points are the loss of all feeds at once and the limit, which must follow the habits of people. We watch the age of the oldest delivery, the time of a page at the 95th percentile and the share of people who allow notifications. For the start we would build the feeds for one country, compare them with the simple question to the database for a sample of people, and switch over when they agree.</p>
<p>This last idea is worth keeping for all your designs. The simple version that we threw away in the first lesson was slow and always right. That makes it the perfect judge for the fast one. The common view is that a first version is waste once the second is there. Keep it, ask it a hundred times per minute, and let it tell you when the clever system has begun to lie.</p>
{ladder(
    '<p>Everybody gets a newspaper of his own. Small news are put into every house, and for the news of very famous people everybody looks at the board in the market place.</p>',
    '<p>Deliver when reading is much more frequent than writing. Store only post numbers in the feed, fetch the posts when reading, and use a bookmark for the next page. Notifications pass one service.</p>',
    '<p>Mix push and pull by a limit derived from the delivery promise. Check privacy at reading. Partition notifications by receiver, bundle with a unique index, and send with a collapse id. Keep the slow and right query as a judge.</p>',
    '<p>Fan-out cost is the product of the event rate and the degree of the author, whose distribution has a heavy tail, so the optimum is a threshold policy per edge or per author. Ranked feeds weaken materialised order and favour late scoring over candidates.</p>')}
{grow('Build the feed with one database question for ten friends, and write down how long it takes.', 'Add delivery into Redis lists, and a test that compares both versions for random people.', 'Find the limit for famous authors for a product that you know. Get the real distribution of followers, and calculate the bill at both ends.')}
{setup('Tools for this chapter', [
    ('Redis and Postgres', '<code>brew install redis postgresql@16</code> on macOS, <code>sudo apt install redis-server postgresql</code> on Debian, Ubuntu and Ubuntu in WSL on Windows.'),
    ('Python packages', '<code>pip install redis "psycopg[binary]"</code> in a virtual environment.'),
    ('Look into a feed', '<code>redis-cli zrevrange push:feed:17 0 19</code> shows the newest twenty entries after fanout.py has run.')])}
{lab('Move the dial', 'Download fanout.py and run it with limits of 5, 10, 20, 50 and 1,000 followers in place of the third way. Write down the writes and the lists for each page. Draw both as curves on paper. Then make reading ten times as frequent by giving each look a price of 1 and each write a price of 1, and find the limit with the smallest sum. Repeat it for a product in which people read rarely. At the end explain to a friend, without any code, why there is no best limit for everybody.')}
''', kw=['failure modes', 'read your own writes', 'rebuild', 'interview questions', 'fallback', 'shadow comparison', 'rollout'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>The task</b>: a page for each person, within 200 ms, with new posts after a few seconds, and never a deleted or blocked one.',
    '<b>The arithmetic</b>: 1,000 million feeds against 20 million posts per day. Collecting would be 50 times the work, so we deliver.',
    '<b>The star</b>: above a limit of followers we do not deliver but collect. One author must not block all others.',
    '<b>The page</b>: merge sorted lists, fetch the posts, check rights at reading, score with a time limit, and give a bookmark.',
    '<b>Notifications</b>: one gate for each person asks for doubles, wishes, sleep and limits. The push is a doorbell, the table holds the truth.',
    '<b>Failures</b>: feeds are only a convenience and can be built again, with a limit on how many at once.'],
    'Next: chat, where the order of messages matters and nothing may be lost.')}
{files('Two tasks: merge sorted lists into a page with a bookmark, and decide which events may make a sound.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does fan-out on write mean?', ['The feed is collected when it is opened', 'A new post is put into the feed of each follower as soon as it is written', 'Posts are written twice for safety', 'The reader writes a comment'], 1, 'The milkman comes before breakfast.', 'The work happens at writing, so reading is one look. Collecting at opening is the opposite way. A second copy for safety is replication and has nothing to do with followers.')
K.quiz('e', 'Why does the stored feed hold only post numbers?', ['Texts cannot be stored in memory', 'A corrected or deleted post is then right in every feed, and the feed stays small', 'Numbers look tidy', 'The phone asks for numbers'], 1, 'One post, one place.', 'With copies of the text in 200 feeds, a correction would have to reach all of them. Memory can hold texts, but we would need a hundred times as much of it.')
K.quiz('e', 'Which statement about push messages is right?', ['They always arrive in order', 'They are a doorbell, and the app must load the truth from our server', 'Every message is stored until the phone is on', 'They can carry a video'], 1, 'Best effort.', 'Apple stores one message for each app while a phone is off, and the order is not promised. At 4 kilobytes a video does not fit. So nothing may exist only inside a push.')
K.quiz('e', 'Why does the answer contain a bookmark and not a page number?', ['Bookmarks are shorter', 'New posts on top would shift the pages, and posts would appear twice', 'Page numbers are slow to print', 'The law demands it'], 1, 'Three new posts arrive while Ben reads.', 'Page 2 is counted from the top, and the top moves. Older than post 90 is a fixed place. Length does not matter here.')
K.quiz('m', 'People open 50 million feeds and write 100 million short notes per day in some product. Which way fits better?', ['Deliver, because feeds are always delivered', 'Collect, because there are more writes than reads', 'Both cost the same', 'Neither works'], 1, 'Divide the reads by the writes.', 'With 0.5 readings for each note, most deliveries would never be looked at. The number of followers appears on both sides and cancels out. Copying the choice of a large company skips this division.')
K.quiz('m', 'A star with 30 million followers posts, and deliveries of all other people arrive late too. Why?', ['The database is locked', 'Their small jobs wait in the same queue behind 30 million entries', 'Their phones are slow', 'They have too few followers'], 1, 'The birthday card at the counter.', 'The queue is worked off in order. A second queue for large authors, or no delivery for them at all, frees the small ones. Nothing is locked, and fewer followers mean less work, not more delay.')
K.quiz('m', 'Ben blocks somebody. Which step makes sure that he sees none of that person’s posts from now on?', ['Cleaning his stored feed in the night', 'The check of each post when the page is built', 'A smaller feed', 'Restarting the cache'], 1, 'Look for nuts at the last moment.', 'Only the check at reading holds at once and always. Cleaning is useful to save room, but until it is done, or if it fails, the posts would be visible.')
K.quiz('m', 'Why are events for notifications divided by the receiver?', ['So that all machines are equally busy', 'So that one worker sees everything that happens to a person and can bundle and limit without locks', 'Because senders are unknown', 'To save memory on the phone'], 1, 'Who counts the two sounds?', 'Limits and bundles need the recent past of one person. If his events are spread over ten workers, each believes it sends the first sound. Equal load is not even guaranteed by this division.')
K.quiz('h', 'A worker sends a push and dies before it marks the notice as sent. What should happen?', ['The notice is lost, so that nobody is disturbed', 'Another worker sends it again with the same collapse id, so the phone shows one line', 'The database asks the phone', 'The user logs in again'], 1, 'Choose the harmless mistake.', 'We cannot know whether it was sent. Sending again risks a second sound. Not sending risks silence, which is worse. The collapse id keeps the screen clean. A phone cannot be asked by the database.')
K.quiz('h', 'A command deletes all stored feeds by mistake. What is the first danger?', ['Posts are lost', 'Everybody’s feed is collected at the same time, 50 times the normal work', 'Followers are lost', 'The ranking model must be trained again'], 1, 'The number that made us choose delivery.', 'Posts and follows are in the database, so nothing is lost for good. But rebuilding for 58,000 people per second means 11.6 million looks per second. Rebuild with a limit, and show something simple in the meantime.')
K.quiz('h', 'An account passes the limit of 100,000 followers today. Which rule keeps the feeds right without moving any data?', ['Deliver its old posts again', 'Merge delivered and collected posts at reading and remove doubles by post number', 'Delete the account from all feeds', 'Wait until midnight'], 1, 'Both sources may hold the same post.', 'Old posts lie in the feeds, new ones are collected, and one or two may be in both. Removing doubles by number makes every mixture correct. Nothing needs to be done again or deleted.')
K.quiz('x', 'The ranking team wants to change the order for everybody twice a week. What does this say about the design?', ['Nothing', 'Store candidates without a final order and score them when the page is built', 'Rebuild all feeds twice a week', 'Go back to the order by time'], 1, 'Read the story of LinkedIn again.', 'If the feed stored a final order, every new model would mean rewriting 100 million feeds. If it stores candidates, only one function changes. That was a main reason for the choice of LinkedIn. Going back to time would give up what the product wants.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '43.2 million posts are written per day. How many is that per second?', '500', 'A day has 86,400 seconds.', ['43,200,000 ÷ 86,400.', 'That is 432,000 ÷ 864.', eq('500 per second')], check=500)
K.calc('e', '300 posts per second are written, and an author has 150 followers on average. How many feed entries are written per second?', '45000', 'Posts × followers.', ['Each post is put into 150 feeds.', '300 × 150.', eq('45,000 per second')], check=45000)
K.calc('m', 'A feed keeps 500 entries of 16 bytes for each of 50 million people. How many gigabytes is that (1 GB = 1,000,000,000 bytes)?', '400', 'First one person.', ['500 × 16 = 8,000 bytes for one person.', '8,000 × 50,000,000 = 400,000,000,000 bytes.', eq('400 GB')], check=400)
K.calc('m', 'Workers write 250,000 entries per second. A post must reach its last follower within 4 seconds, and nothing else waits. What is the largest number of followers that can be delivered?', '1000000', 'Speed × time.', ['In 1 second 250,000.', 'In 4 seconds 4 times as many.', eq('1,000,000 followers')], check=1000000)
K.calc('m', 'A reader follows 300 people, 6 of whom are above the limit. How many lists are looked at for a page in the mixed way?', '7', 'His own feed counts too.', ['The 294 others were delivered into one stored feed: 1 look.', 'Each of the 6 large authors: 6 looks.', eq('1 + 6 = 7')], check=7)
K.calc('h', 'In front of a small post stand 6 million entries. The workers do 400,000 per second, and a quarter of them is then reserved for small authors. How many seconds does the small post wait before the change?', '15', 'Before the change all workers share one queue.', ['Before the change the queue is worked off in order.', '6,000,000 ÷ 400,000.', eq('15 seconds'), 'After the change it waits practically not at all, and the large post needs 6,000,000 ÷ 300,000 = 20 seconds.'], check=15)
K.calc('h', 'People open 900 million feeds per day and write 30 million posts. Everybody follows 200 on average. How many times as much work is collecting compared with delivering?', '30', 'The 200 cancels out.', ['Collecting: 900 million × 200 looks.', 'Delivering: 30 million × 200 writes.', eq('900 ÷ 30 = 30 times')], check=30)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('page', 'm', 'A page out of sorted lists',
         '<p>Write <code>page(lists, size, before)</code>. Each list holds post numbers, the largest first. Return a pair: the <code>size</code> largest different numbers that are smaller than <code>before</code>, in falling order, and the bookmark for the next page. If <code>before</code> is <code>None</code>, begin at the top. The bookmark is the last number of the page, or <code>None</code> if nothing older is left. The same number may be in several lists and counts once.</p>',
         '''
def page(lists, size, before=None):
    # your code here
    return [], None
''', [('page([[98, 91, 80], [95, 90], [99, 70]], 4)', ([99, 98, 95, 91], 91)), ('page([[98, 91, 80], [95, 90], [99, 70]], 4, 91)', ([90, 80, 70], None)), ('page([[5, 4, 3], [5, 4]], 2)', ([5, 4], 4)), ('page([[5, 4], [5, 4]], 2)', ([5, 4], None)), ('page([], 3)', ([], None))],
         '''
import heapq

def page(lists, size, before=None):
    out = []
    for n in heapq.merge(*lists, reverse=True):
        if before is not None and n >= before:
            continue
        if out and n == out[-1]:
            continue
        if len(out) == size:
            return out, out[-1]
        out.append(n)
    return out, None
''', 'heapq.merge gives the numbers of all lists in one order. When do you know that something is left?', '<p>The loop goes one number further than the page, and this is how it learns whether anything older exists. If you return the last number always, the phone asks for one more, empty page. The fourth test checks the double at the very end: the second 4 is not something new, so there is no next page. In a real system you would begin each list at the bookmark instead of skipping, which the sorted set does with one look.</p>')
K.assign('sounds', 'm', 'Which events may ring',
         '<p>Write <code>sounds(events, off, limit)</code>. <code>events</code> is a list of <code>(second, event_id, kind)</code> sorted by time. Ignore an event whose id was seen before and all kinds in the set <code>off</code>. The kind <code>"order"</code> always rings and does not count. Every other event rings if fewer than <code>limit</code> counted sounds happened in the last 3,600 seconds, that is, at a time greater than <code>second - 3600</code>. Return the list of ids that ring.</p>',
         '''
def sounds(events, off, limit):
    # your code here
    return []
''', [('sounds([(0, "a", "comment"), (5, "a", "comment"), (9, "b", "ad")], {"ad"}, 2)', ['a']), ('sounds([(0, "a", "reply"), (10, "b", "reply"), (20, "c", "order"), (30, "d", "reply")], set(), 2)', ['a', 'b', 'c']), ('sounds([(0, "a", "reply"), (3600, "b", "reply")], set(), 1)', ['a', 'b']), ('sounds([(0, "a", "reply"), (3599, "b", "reply"), (3601, "c", "reply")], set(), 1)', ['a', 'c'])],
         '''
def sounds(events, off, limit):
    seen, counted, out = set(), [], []
    for second, event_id, kind in events:
        if event_id in seen or kind in off:
            continue
        seen.add(event_id)
        if kind == "order":
            out.append(event_id)
            continue
        counted = [s for s in counted if s > second - 3600]
        if len(counted) < limit:
            counted.append(second)
            out.append(event_id)
    return out
''', 'Remember the times of the counted sounds and forget the old ones.', '<p>The last test shows the finest point. The event at 3599 did not ring, so it must not be counted, and at 3601 the sound from second 0 is more than an hour old. If you count every event and not every sound, a busy evening keeps the phone silent for ever. The orders are left out of the count, since otherwise two parcels would swallow the reply of a friend.</p>')

K.must('The division', 'Feeds opened ÷ posts written. If it is large, deliver at writing. If it is small, collect at reading.')
K.must('The limit', 'Very large authors are not delivered. Readers collect them, and doubles are removed by post number.')
K.must('Check at reading', 'Deleted, private and blocked posts are filtered when the page is built. Cleaning up only saves room.')
K.must('Own posts at once', 'Add the newest own posts from the post database when a person reads, so that nobody misses what he just wrote.')
K.must('The doorbell', 'A push may be lost, late or doubled. The truth lies in a table, and one gate for each person decides about sounds.')

T = K.topic(
    slug='sd-case-feed', topic='sd-case-feed', step=(1, 'Case studies: products people use', 'sd-i1', 'Eight products designed from the first question to the last failure.', 'Advanced to staff'),
    title='News feed and notifications', short='Feed and notifications', badge='8.2', minutes=125,
    lead='Every person gets a page of his own, many times a day. We calculate whether posts should be delivered or collected, meet an author with 30 million followers, build a page from sorted lists with rights and ranking, and then design the gate that decides which events may make a telephone ring. The programs count the work on a real Redis and a real Postgres.',
    desc='design a news feed, home timeline, fan-out on write, fan-out on read, push vs pull, celebrity problem, hybrid, Redis sorted set, k-way merge, cursor, hydration, ranking, privacy check, notification system, APNs, FCM, collapse id, digest, quiet hours, deduplication, interview',
    summary='A complete design of a news feed and its notifications: push against pull by arithmetic, the celebrity problem, building and ranking a page, and one gate for notifications.',
    keywords=['news feed', 'fan-out', 'celebrity', 'notifications', 'push', 'case study', 'interview'],
    recap='<p>Divide reads by writes, deliver to normal followers, collect from the famous, check rights at reading, and let one gate decide about sounds.</p>',
    added='2026-12-25')
