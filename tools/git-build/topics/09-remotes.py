# Chapter 4.1: remotes. clone, remote, fetch, pull, push, upstream tracking, ahead and behind, divergent branches,
# force-with-lease and force-if-includes, prune, refspecs, shallow and partial clones, HTTPS and SSH authentication.
# Sources: Pro Git 2.5, 3.5, 10.5, git-clone, git-fetch, git-pull, git-push, git-remote manuals, GitHub docs on
# token authentication. Terminal output was captured from real runs with Git 2.43.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from gitkit import sh, flow, file

K = Kit()

K.lesson('clone', 'Remotes and git clone', f'''
<h3>The recipe folder in two kitchens</h3>
<p>Two sisters run a small catering business from two kitchens, one in Bruges, one in Ghent. Each has a complete folder with all the recipes. In addition there is a third folder in the shared office halfway between them. The one in the office is not better than the others, and nobody cooks from it. It is only the place about which both have agreed: what counts is what lies there. Whoever has improved a recipe takes the new page to the office at some point. Whoever wants to know what is new drives past and has a look.</p>
<p>The folder in the office is a remote. It is another complete copy of the same repository, usually on a server at GitHub or GitLab. Up to now all your commits have been only on your own computer. From now on there is a second place, and with it come three questions that this chapter answers. How does my work get there. How does the work of others get to me. And what happens if both of us have changed something.</p>
{flow(('git clone URL', 'downloads every commit, creates a remote called origin and checks out the default branch'),
      ('git fetch', 'asks origin what is new and downloads it, without touching your files'),
      ('git pull', 'fetch, then merge or rebase the new commits into your branch'),
      ('git push', 'uploads your new commits and moves the branch on the server'))}
<p>These four words are the vocabulary for everything that follows. Notice the difference between the second and the third right away, for it will save you a lot of trouble. <code>fetch</code> drives to the office, copies the new pages and puts them on a separate pile. It changes nothing in your own folder. <code>pull</code> does the same and then immediately sorts the pages into your folder.</p>
{sh('Clone, then look at what you got', """git clone https://github.com/OWNER/calc-app.git
cd calc-app
git remote -v
git branch -a""", """origin  https://github.com/OWNER/calc-app.git (fetch)
origin  https://github.com/OWNER/calc-app.git (push)
* main
  remotes/origin/HEAD -> origin/main
  remotes/origin/main""")}
<p>After cloning you see two lines for <code>origin</code>, one for fetching and one for sending, because the two could in theory be different addresses. <code>origin</code> is simply the name Git gives to the place from which you cloned. The list of branches shows more than you may have expected. There is your own <code>main</code>, and there is <code>remotes/origin/main</code>.</p>
{table(['Name', 'What it is', 'Who moves it'], [
    ['<code>main</code>', 'your local branch', 'you, when you commit, merge or reset'],
    ['<code>origin/main</code>', 'a <b>remote-tracking branch</b>: your last known position of main on origin', 'only git fetch, pull and push'],
    ['<code>origin</code>', 'a short name for the server URL, stored in .git/config', 'git remote add, rename, set-url, remove']])}
<h3>The photo of the notice board</h3>
<p>The second row of this table is the key to the whole chapter, so here it is at leisure. In the entrance hall of a school hangs a notice board. In the morning you take a photo of it with your phone. At noon somebody asks you whether the sports lesson takes place. You look at the photo and say yes. Perhaps that is right. But if a new note was hung up at eleven, your photo knows nothing about it.</p>
<p><code>origin/main</code> is this photo. It lies on your computer and shows where the branch main stood on the server when you last looked. It is not a window through which you see the server. It is renewed only when you fetch, pull or push.</p>
{note('origin/main does not update by itself. It is a snapshot from your last fetch. If git status says "up to date", it means up to date with that snapshot, not with the server right now.', 'warn')}
<p>From this comes the most frequent misunderstanding of beginners. They type <code>git status</code>, read &ldquo;up to date&rdquo; and believe that nobody has done anything new. Git has not asked anyone. It has compared your branch with the photo. If you want to know how it really is, first <code>git fetch</code>, then <code>git status</code>.</p>
{fxs(
    fx('Clone', '<code>git clone &lt;url&gt; [folder]</code>', 'Creates origin, copies all branches as origin/*, checks out the default branch and sets it to track origin.', key=True),
    fx('Manage remotes', '<code>git remote -v</code>, <code>git remote add upstream &lt;url&gt;</code>, <code>git remote set-url origin &lt;url&gt;</code>', 'A repository can have many remotes. upstream is the usual name for the original project when you work on a fork.'),
    fx('Fast clones for CI', '<code>git clone --depth 1</code>, <code>git clone --filter=blob:none</code>', '--depth 1 is a shallow clone with only the newest commit. --filter=blob:none is a partial clone that fetches file contents only when needed.'))}
<p>The third card is about speed. A test machine that only wants to run the newest state once does not need ten years of history. With <code>--depth 1</code> it gets only the last commit. For your own work take a complete clone, since otherwise <code>git log</code> and <code>git blame</code> end after the first page.</p>
{deep('HTTPS or SSH', '<p>Both work. With HTTPS, GitHub stopped accepting account passwords for Git operations on 13 August 2021, so you use a personal access token or a credential manager that signs you in through the browser. With SSH you create a key pair with ssh-keygen -t ed25519, add the public key to your account, and use a URL like git@github.com:OWNER/calc-app.git. GitLab works the same way with personal access tokens or SSH keys.</p>')}
<p>If you are unsure which of the two to take, begin with HTTPS. On Windows and macOS a helper usually comes along with Git or can be added easily. It opens the browser once, you sign in as usual, and after that you are not asked again. SSH is worth it if you work with many repositories or on servers without a browser.</p>
<h3>A second example: the village museum and the borrowed project</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Saskia Verbeek builds the website for a small windmill museum near Zwolle. She does not begin at zero. There is a public project with templates for museums, and she is allowed to use it. But she may not push anything there, for it belongs to others.</p>
<p>On GitHub she presses the button Fork. With that she gets a complete copy of the project under her own name. She clones this copy, and <code>git remote -v</code> shows her own address as <code>origin</code>. For some weeks this is enough. She changes colours, writes texts and pushes everything to origin.</p>
<p>Then the people behind the original repair a fault in the calendar. Saskia would like to have this repair. Her clone knows nothing of the original, because origin points to her own copy. So she adds a second remote: <code>git remote add upstream</code> with the address of the original. The name upstream is only a habit, but everyone understands it.</p>
<p>From now on she has two photos of two notice boards, <code>origin/main</code> and <code>upstream/main</code>. With <code>git fetch upstream</code> she renews the second one, with <code>git log main..upstream/main</code> she sees what is new there, and with a merge she takes it over. After that she pushes to origin. So the repair travels from the original via her laptop into her own copy.</p>
<p>The example shows that a remote is nothing but an address with a name. A repository can have none, one or five of them. Which one is the &ldquo;real&rdquo; one is decided by people.</p>
''', kw=['remote', 'git clone', 'origin', 'remote-tracking branch', 'origin/main', 'git remote', 'upstream', 'shallow clone', 'partial clone', 'ssh key', 'personal access token'])

K.lesson('sync', 'fetch, pull and push, ahead and behind', f'''
<h3>Two people correct the same page</h3>
<p>On Monday morning both sisters have the same state. In Bruges Marijke adds a soup. In Ghent Lotte adds a dessert and drives to the office straight away. When Marijke arrives in the afternoon, there is a folder there that contains a page she does not know. If she simply put her own in its place, the dessert would be gone.</p>
<p>The rule in the office is therefore: you may only hand in a folder that contains everything that already lies there. Whoever lacks something first has to take it over.</p>
<p>This is exactly the rule by which a server accepts a push. It checks whether the state it has is contained in yours. If so, it only has to move its sign forward. If not, it refuses.</p>
{viz('remotes')}
<p>The upper row in the animation is the server, the lower one is your clone. With two sliders you choose how many commits you have made and how many a teammate has already pushed. Below that you choose the command.</p>
<p>It begins with two of yours and one of the teammate&rsquo;s, and the command is <code>git push</code>. The answer is red: <code>rejected</code>, with <code>fetch first</code> in brackets. Now go through the list. With <code>git fetch</code> only the sign <code>origin/main</code> moves. Your main stays where it is, and this is why fetching is always harmless. With <code>git pull</code> a merge commit appears that joins both lines. With <code>git pull --rebase</code> your two commits hang behind that of the teammate, in one line. With <code>--ff-only</code> Git refuses, because both sides have something of their own.</p>
<p>At last choose <code>git push --force</code>. The server accepts it, and the commit of the teammate is no longer in main. Look at this picture for a moment. It is the reason for half of all the rules in teams.</p>
{sh('Asha tries to push after Ben', 'git push', """To github.com:OWNER/calc-app.git
 ! [rejected]        main -> main (fetch first)
error: failed to push some refs to 'github.com:OWNER/calc-app.git'
hint: Updates were rejected because the remote contains work that you do not
hint: have locally. This is usually caused by another repository pushing to
hint: the same ref. If you want to integrate the remote changes, use
hint: 'git pull' before pushing again.""", 'Real output (Git 2.43)')}
<p>The message is long, but it says everything. The first line names the server. The second says which branch was refused and why. The three lines with <code>hint</code> explain the cause and name the way out. You do not have to do anything about it except what it says there.</p>
{sh('Fetch, then compare', """git fetch
git status
git branch -vv""", """On branch main
Your branch and 'origin/main' have diverged,
and have 1 and 1 different commits each, respectively.
  (use "git pull" if you want to integrate the remote branch with yours)

* main 0d66c75 [origin/main: ahead 1, behind 1] asha work""")}
<p>Between the refusal and the pull it is worth pausing for a moment. After <code>git fetch</code> you can look at what came, without having decided on anything. <code>have 1 and 1 different commits each</code> says: you have one that the server does not have, and it has one that you do not have. <code>ahead 1, behind 1</code> says the same in short. With <code>git log main..origin/main</code> you see what the others have done. You know the two dots from chapter 1.3.</p>
{sh('git pull with diverged branches and no setting', 'git pull', """hint: You have divergent branches and need to specify how to reconcile them.
hint:   git config pull.rebase false  # merge
hint:   git config pull.rebase true   # rebase
hint:   git config pull.ff only       # fast-forward only
fatal: Need to specify how to reconcile divergent branches.""", 'Real output, shortened')}
<p>Here Git refuses for a different reason. It knows two ways of joining and wants you to decide once which one you prefer. The three lines in the message are the three possible answers.</p>
{table(['Command', 'What happens to your branch', 'Good when'], [
    ['<code>git pull --no-rebase</code>', 'fetch, then a merge commit joins the two lines', 'you want history to show exactly what happened'],
    ['<code>git pull --rebase</code>', 'fetch, then your local commits are replayed on top of origin/main', 'you want a straight line and your commits are not pushed yet'],
    ['<code>git pull --ff-only</code>', 'fetch, then move only if no one diverged, otherwise stop', 'a branch you never commit to directly, such as main on a deploy server']])}
<p>There is no wrong choice here, only different preferences. If you like to have a straight line, choose rebase. Your commits have not been pushed at this moment, so the golden rule is not violated. If you want to see exactly who worked in parallel and when, choose the merge. What matters is that you choose consciously and do not type the first line of the message because it stands at the top.</p>
{note('Pick one default once: git config --global pull.rebase true is a popular choice for feature work. Then git pull followed by git push is the everyday rhythm.', 'tip')}
<h3>A second example: the empty push</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Zoltán works on the website of a wine cooperative near Eger. On Thursday evening he makes five commits and closes the laptop. On Friday his colleague Réka asks where the new prices are. &ldquo;I committed them yesterday&rdquo;, he says. She looks at the server and sees nothing.</p>
<p>Zoltán has not done anything wrong, he has only skipped a step in his head. A commit goes into the folder in his own kitchen. It is safe there, it has a date and a message, but nobody else can see it. Only <code>git push</code> takes it to the office.</p>
<p><code>git status</code> had even told him. It said: &ldquo;Your branch is ahead of &rsquo;origin/main&rsquo; by 5 commits.&rdquo; This sentence is easy to skip because it sounds like praise. What it means is: here lie five commits that nobody but you has. If your laptop does not start tomorrow, they are gone. Since then Zoltán pushes before he goes home, even when the work is not finished yet. For that he uses his own branch, where unfinished things disturb nobody.</p>
''', kw=['git fetch', 'git pull', 'git push', 'fast forward', 'rejected', 'fetch first', 'diverged', 'ahead', 'behind', 'branch -vv', 'pull.rebase', 'ff-only'])

K.lesson('tracking', 'Upstream branches, force pushes and pruning', f'''
<h3>The standing order</h3>
<p>If you send your aunt twenty euros every month, you do not fill in the form anew each time. You set up a standing order once, and from then on the bank knows from where to where.</p>
<p>A branch can have such an order. It is called upstream and says to which branch on the server your local one belongs. After that <code>git push</code> and <code>git pull</code> without any addition are enough. And <code>git status</code> can tell you by how many commits you are ahead or behind, since it now knows with what it should compare.</p>
{sh('Publish a new branch', """git switch -c feature/login
git commit -am "Add login form"
git push -u origin feature/login""", """branch 'feature/login' set up to track 'origin/feature/login'.""", 'The last line of the output')}
<p>For main this order exists from the beginning, because the clone sets it up. For a branch you create yourself it does not exist yet. The <code>-u</code> in the third line sets it up with the first push. If you forget it, Git refuses and prints the complete command that you can copy.</p>
{fxs(
    fx('Set upstream', '<code>git push -u origin &lt;branch&gt;</code>', 'After this, plain git push and git pull know where to go. -u is short for --set-upstream.', key=True),
    fx('Safer force push', '<code>git push --force-with-lease</code>', 'Overwrites the server branch only if it still points where your origin/branch says. Otherwise it is rejected with stale info.', key=True),
    fx('Delete a remote branch', '<code>git push origin --delete feature/login</code>', 'Removes the branch on the server, for example after the pull request merged.'),
    fx('Clean up old remote-tracking branches', '<code>git fetch --prune</code>', 'Removes origin/* names whose branch was deleted on the server. git config --global fetch.prune true does it on every fetch.'))}
<p>The last card is about old photos. If a branch is deleted on the server, for example after the merge, your <code>origin/feature/login</code> stays. After a few months such a list has fifty entries that no longer exist anywhere. <code>git fetch --prune</code> compares the list with the server and removes what is gone. Your own branches are not touched by it.</p>
<h3>When you have to force it</h3>
<p>In chapter 2.3 you learned that a rebase makes new commits. So if you tidy up a branch that already lies on the server, the state there is no longer contained in yours. A normal push is refused, and rightly so, since the server cannot know that this was intended.</p>
<p>Now there are two ways of forcing it. <code>--force</code> says: whatever lies there, replace it with mine. <code>--force-with-lease</code> says: replace it with mine, if what lies there is what I last saw. It is the difference between someone who empties a shelf without looking and someone who first checks whether anybody has put something new on it.</p>
{sh('Ben pushed while Asha was rebasing', 'git push --force-with-lease', """To github.com:OWNER/calc-app.git
 ! [rejected]        main -> main (stale info)
error: failed to push some refs to 'github.com:OWNER/calc-app.git'""", 'Real output: the lease protected Ben\'s commit')}
<p>Here somebody had put something on it. <code>stale info</code> means that the photo is out of date. Ben had pushed a commit in the meantime, and Asha did not know about it. With <code>--force</code> this commit would now have vanished without a message to anyone. With the lease she fetches it first, takes it over and tries again.</p>
{note('The lease compares with origin/branch. If an editor or a script runs git fetch in the background, origin/branch is already updated and the lease passes without you ever seeing Ben\'s work. Git 2.30 added --force-if-includes, used together with --force-with-lease, to also check that you had integrated what you fetched.', 'warn')}
{scene('one force push, many repositories', '<p>In November 2013 a contributor to the Jenkins project ran git push --force while push.default was set to matching, so Git force pushed every local branch, many of them weeks old, to more than a hundred of the project\'s GitHub repositories at once. Git 2.0 later changed the default of push.default to simple, which pushes only the current branch. The project recovered the lost commits from the reflogs of developers who had fresh clones and from GitHub support. This is why most teams now forbid force pushes to main with branch protection, and allow them only on personal feature branches with --force-with-lease.</p>')}
<p>What is comforting about this story is its end. The commits were found again, because many people had complete copies. In a system with a single central copy they would have been lost. The same property that made the accident possible, that everyone has everything, also made the rescue possible.</p>
{deep('Refspecs: the rule behind fetch and push', '<p>.git/config holds the line <code>fetch = +refs/heads/*:refs/remotes/origin/*</code>. Read it as source:destination. Every branch on the server (refs/heads/anything) is copied to refs/remotes/origin/anything on your side. The leading + allows the copy to move even when it is not a fast forward. git push origin feature/login is short for the refspec refs/heads/feature/login:refs/heads/feature/login. You can push one branch to another name, as in git push origin HEAD:refs/heads/test-run, which CI scripts sometimes use.</p>')}
<h3>Three refusals and what they mean</h3>
<p>A push can be refused for different reasons, and the word in brackets tells you which. It is worth telling them apart, because the right answer is a different one each time.</p>
<ul><li>fetch first means that something lies on the server that your clone has not even heard of. Fetch it, look at it, join it, push again.</li><li>non-fast-forward means almost the same, only that your clone already knows the new commits because you have fetched them. You have not joined them yet. After a rebase of your own published branch you see this too, and then it is correct to push with the lease.</li><li>protected branch means that nothing is wrong with your commits. The team has decided that nobody pushes to this branch directly. Create a branch of your own, push that and open a pull request. Chapter 4.2 shows how this is set up.</li></ul>
<p>In none of the three cases is <code>--force</code> the first answer. If you ever catch yourself typing it because a message will not go away, stop and read the word in brackets. The refusal is not an obstacle between you and the server. It is the moment at which the server protects somebody else&rsquo;s afternoon.</p>
''', kw=['upstream', 'set-upstream', 'push -u', 'force-with-lease', 'force-if-includes', 'stale info', 'push --delete', 'fetch --prune', 'fetch.prune', 'refspec', 'refs/remotes'])

K.lesson('teamday', 'A day with a remote, step by step', f'''
<h3>A day from beginning to end</h3>
<p>So far you have seen the commands one by one. In real life they form a rhythm that repeats itself every day. Here it is in one piece.</p>
{steps('Asha and Ben share calc-app', [
    'Morning: <code>git switch main</code> then <code>git pull</code>. Asha starts from the newest main.',
    '<code>git switch -c feature/percent</code>, edit, <code>git commit -am "Add percent()"</code>.',
    '<code>git push -u origin feature/percent</code>. The branch now exists on the server, and CI starts testing it.',
    'She opens a pull request. Ben reviews it and asks for a change. She commits again and runs plain <code>git push</code>.',
    'Meanwhile main moved. She runs <code>git fetch</code> then <code>git rebase origin/main</code>, fixes one conflict, and pushes with <code>git push --force-with-lease</code>.',
    'The pull request is merged on the server. She runs <code>git switch main</code>, <code>git pull</code>, <code>git branch -d feature/percent</code> and <code>git fetch --prune</code>.'])}
<p>Let us go through it once more with the reasons. In the morning she gets the newest state, because it is easier to begin at the front than to catch up later. She creates a branch, so that main stays clean whatever happens. She pushes early, long before she is finished. Thus the work lies safe on the server, and the automatic tests report problems on the same day.</p>
<p>The request to look at it goes to Ben. His wish for a change is met by another commit and a normal push, without any force, because he has already read the first one and now only has to look at the difference. Before the end she takes over what has happened on main. Only here does she need the forced push, and only on her own branch. When everything is merged, she tidies up, on the server and on her own computer.</p>
<p>If you do this for two weeks, you will no longer think about it. And whoever does not think about it has their head free for the actual work.</p>
{ladder(
    '<p>The remote is the shared copy. fetch looks, pull brings the changes in, push sends yours out. The server only accepts a push that does not throw away anyone\'s commits.</p>',
    '<p>origin/main is a remote-tracking ref updated only by network commands. Ahead and behind are counts of commits reachable from one tip and not the other. pull is fetch plus merge or rebase, chosen by pull.rebase or pull.ff.</p>',
    '<p>The fetch protocol negotiates which objects each side already has and sends one packfile with the rest. Refspecs map server refs to local refs. --force-with-lease is a compare and swap on the remote ref, the same idea used in lock free programming.</p>',
    '<p>Large monorepos use partial clone (--filter=blob:none), sparse checkout and protocol version 2, which lets the client ask only for the refs it needs. Git 3.0 plans to make SHA-256 and reftable defaults, which affects how servers and clients interoperate.</p>')}
<p>The third box contains a word that is worth a translation. A packfile is a parcel. When you fetch, the two sides first tell each other what they already have. Then the server puts only the missing things into a single parcel. This is why a fetch after one day takes a second, even if the project is huge.</p>
<h3>A wrong belief: the server is the real repository</h3>
<p>It feels that way, because everyone looks at it. But the server has nothing that your clone does not have as well, if you fetched recently. It is the meeting place, and it became the meeting place only through an agreement. If GitHub is not reachable for an hour, you can go on working, commit, create branches and read the history. You could even add the computer of a colleague as a second remote and exchange commits with them directly.</p>
<p>In practice nobody does this for long, because a fixed meeting place is convenient. But it is good to know that the breakdown of a server interrupts the exchange and not the work.</p>
<h3>What you should take with you</h3>
<ul><li>A remote is another complete copy, and <code>origin</code> is the name of the one from which you cloned.</li><li><code>origin/main</code> is a photo from the last fetch and not a view of the server.</li><li><code>git fetch</code> changes nothing in your work. <code>git pull</code> fetches and joins.</li><li>A push is accepted only if nothing gets lost by it.</li><li>If force is needed, then with <code>--force-with-lease</code> and only on your own branch.</li></ul>
<p>Something for today: clone the same repository twice into two folders and play two people. Commit something different in each, push from the first and then from the second. Read the refusal to the end. Then join the two once with a merge, and the next time with a rebase, and compare the drawing of <code>git log --graph</code>. For the server a folder on your own disk is enough, which you create with <code>git init --bare</code>.</p>
''', kw=['daily workflow', 'pull request', 'rebase origin/main', 'branch -d', 'protocol v2', 'packfile'])

K.quiz('e', 'What name does git clone give the server it cloned from?', ['main', 'origin', 'upstream', 'remote'], 1, 'Default name.', 'You can rename it, but origin is the default.')
K.quiz('e', 'Which command downloads new commits but never changes your working files?', ['git pull', 'git fetch', 'git merge', 'git checkout'], 1, 'Look, do not touch.', 'fetch only updates remote-tracking branches such as origin/main.')
K.quiz('e', 'git pull is', ['git push in reverse', 'git fetch followed by a merge or rebase', 'git clone again', 'git reset'], 1, 'Two steps.', 'pull = fetch + integrate.')
K.quiz('m', 'git push says "rejected (fetch first)". What does it mean?', ['Your password is wrong', 'The server has commits you do not have, so your push is not a fast forward', 'The branch is protected', 'The network failed'], 1, 'Someone was faster.', 'Fetch, integrate, then push again.')
K.quiz('m', 'What does git push -u origin feature/x add compared with a plain push?', ['It uploads tags', 'It sets origin/feature/x as the upstream of your branch', 'It forces the push', 'It deletes the remote branch'], 1, 'u for upstream.', 'Later git push and git pull need no arguments.')
K.quiz('m', 'git branch -vv shows [origin/main: ahead 2, behind 3]. What is true?', ['You have 2 commits the server lacks and the server has 3 you lack', 'You are 2 commits behind', 'You must clone again', 'Nothing to do'], 0, 'Read it literally.', 'The branches have diverged.')
K.quiz('m', 'Which pull mode refuses to create a merge commit and stops if branches diverged?', ['--rebase', '--no-rebase', '--ff-only', '--squash'], 2, 'Fast forward or nothing.', 'Good for branches you never commit to directly.')
K.quiz('h', 'Why is --force-with-lease safer than --force?', ['It is faster', 'It only overwrites the server branch if it still points where your origin/branch says', 'It makes a backup', 'It asks the team'], 1, 'Compare first.', 'Otherwise it is rejected with stale info.')
K.quiz('h', 'A teammate deleted feature/old on the server, but you still see origin/feature/old. Fix?', ['git branch -D origin/feature/old', 'git fetch --prune', 'git pull --rebase', 'git push --delete'], 1, 'Prune.', 'fetch --prune removes stale remote-tracking branches.')
K.quiz('x', 'In fetch = +refs/heads/*:refs/remotes/origin/*, what does the leading + allow?', ['Pushing tags', 'Updating the destination even when it is not a fast forward', 'Fetching only new branches', 'Using SSH'], 1, 'Plus means force.', 'Needed because branches on the server can be rewritten.')

K.calc('e', 'Your branch has commits D and E that origin/main lacks. origin/main has F that you lack. How many commits ahead are you?', '2', 'Count your side only.',
       ['Commits reachable from main and not from origin/main: D, E.', 'Commits reachable from origin/main and not from main: F.', eq('ahead = 2, behind = 1')], check=2)
K.calc('e', 'You are ahead 0, behind 4. You run git pull --ff-only. How many commits move into your branch?', '4', 'No divergence.',
       ['Ahead 0 means you have nothing the server lacks.', 'So a fast forward is possible.', eq('main moves forward by 4 commits')], check=4)
K.calc('m', 'Ahead 3, behind 2. You run git pull --rebase. How many of your commits are replayed with new ids?', '3', 'Only your commits move.',
       ['The 2 server commits come in unchanged.', 'Your 3 local commits are copied on top of them.', eq('3 new commit ids')], check=3)
K.calc('m', 'Ahead 3, behind 2. You run git pull --no-rebase. How many commits does main gain, including the merge commit?', '3', 'Server commits plus one.',
       ['The 2 server commits become part of your history.', 'A merge commit joins the two lines.', eq('2 + 1 = 3 new commits on main')], check=3)
K.calc('h', 'A shallow clone with --depth 1 of a repository with 5000 commits. How many commits does git log show?', '1', 'Only the tip.',
       ['--depth 1 fetches only the newest commit of each fetched branch.', 'Its parents are recorded as missing (grafted).', eq('git log shows 1 commit')], check=1)
K.calc('h', 'origin/main is at 7c1. Your lease expects 7c1. The server is at 9ab because Ben pushed. Is the push accepted? Answer 1 for yes, 0 for no.', '0', 'Compare and swap.',
       ['--force-with-lease compares the server value with the expected value.', '9ab is not 7c1.', eq('rejected (stale info), answer 0')], check=0)

K.must('Remote basics', 'clone creates origin and origin/* remote-tracking branches. origin/main is your last known copy of the server branch, updated only by fetch, pull and push.')
K.must('Fetch, pull, push', 'fetch downloads and changes nothing else. pull = fetch + merge or rebase (pull.rebase, --ff-only). push is accepted only as a fast forward.')
K.must('Ahead and behind', 'ahead = commits only you have, behind = commits only the server has. Both above 0 means diverged.')
K.must('Upstream', 'git push -u origin <branch> sets tracking. git branch -vv shows it with ahead and behind counts.')
K.must('Force safely', 'Never force push shared branches. On your own branch use --force-with-lease (and --force-if-includes). fetch --prune removes stale origin/* names.')

T = K.topic(
    slug='remotes', topic='remotes', step=(4, 'Remotes and teamwork', 'git-team', 'Share work through GitHub and GitLab: clone, fetch, pull and push, pick a branching workflow, review through pull requests, and use the power tools teams rely on.', 'Intermediate'),
    title='Remotes: clone, fetch, pull and push', short='Remotes', badge='4.1', minutes=50, added='2026-11-02',
    lead='Share commits with a team: what origin and origin/main really are, why a push gets rejected, how to pull without surprises and how to force push without destroying a teammate\'s work.',
    desc='git clone, origin, remote-tracking branches, git remote, fetch versus pull, push and fast forwards, ahead and behind, divergent branches, pull.rebase and --ff-only, upstream tracking with push -u, force-with-lease and force-if-includes, prune, refspecs, shallow and partial clones, HTTPS tokens and SSH keys.',
    summary='Remotes and origin/main, fetch, pull and push, ahead and behind, upstreams, safe force pushes, prune and refspecs.',
    keywords=['git clone', 'origin', 'git fetch', 'git pull', 'git push', 'ahead behind', 'force-with-lease', 'refspec'],
    recap='<p>origin/main is your last known copy of the server. fetch looks, pull integrates, push sends a fast forward, and --force-with-lease is the only force push for shared work.</p>')
