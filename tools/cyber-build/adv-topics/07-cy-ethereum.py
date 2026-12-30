# Advanced 3.2: Ethereum and smart contract security. Checked against the Ethereum white paper (Buterin, 2013) and
# yellow paper (Wood), the mainnet launch (30 July 2015), EIP-1559 (London upgrade, 5 August 2021), the Solidity
# documentation (checked arithmetic from 0.8.0, December 2020, Panic(0x11), checks effects interactions pattern),
# the SWC registry and the OWASP Smart Contract Top 10, public post mortems of The DAO (17 June 2016, hard fork
# 20 July 2016), the Parity multisig thefts (19 July 2017) and freeze (6 November 2017, 513,774 ether), BeautyChain
# (CVE-2018-10299, April 2018), bZx (February 2020), Harvest Finance (October 2020), Poly Network (August 2021),
# Wormhole (February 2022), Ronin (March 2022, FBI attribution to Lazarus), Nomad (August 2022), Mango Markets
# (October 2022) and Euler Finance (March 2023, funds returned), and Daian et al., "Flash Boys 2.0" (IEEE S&P 2020).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow, show
from cykit import talk, attack, safe

chapter('cy-ethereum')
K = Kit()

K.code('gas_fee', r'''
# Ethereum fees after EIP-1559 (August 2021): gas used times (base fee + tip). The base fee is burned.
GWEI = 1e-9                                   # 1 gwei = one billionth of an ether

def fee(gas_used, base_gwei, tip_gwei, eth_price):
    eth = gas_used * (base_gwei + tip_gwei) * GWEI
    burned = gas_used * base_gwei * GWEI
    return eth, burned, eth * eth_price

for what, gas in [("send ether", 21_000), ("token transfer", 65_000), ("swap on a pool", 150_000)]:
    eth, burned, usd = fee(gas, base_gwei=20, tip_gwei=2, eth_price=3000)
    print(f"{what:15s} {gas:7,d} gas: {eth:.6f} ETH (${usd:6.2f}), burned {burned:.6f}")

# the base fee rises by up to 12.5% after a full block and falls by up to 12.5% after an empty one
base = 20.0
for fullness in (1.0, 1.0, 1.0, 0.5, 0.0):
    base *= 1 + 0.125 * (fullness - 0.5) / 0.5
    print(f"block {fullness:.0%} full -> next base fee {base:.2f} gwei")

# why gas exists: a contract stuck in a loop stops when its gas runs out, and the sender still pays
limit, per_loop = 100_000, 300
print("an endless loop stops after", limit // per_loop, "rounds when 100,000 gas runs out")
''')

K.code('reentrancy_sim', r'''
# Reentrancy in Python: a bank that sends money before updating its ledger
class Bank:
    def __init__(self, safe, locked_style=False):
        self.balance = {}
        self.vault = 0
        self.safe = safe
        self.locked_style = locked_style
        self.lock = False

    def deposit(self, who, amount):
        self.balance[who] = self.balance.get(who, 0) + amount
        self.vault += amount

    def withdraw(self, who):
        if self.locked_style:
            if self.lock:
                raise RuntimeError("reentrant call refused")
            self.lock = True
        try:
            amount = self.balance.get(who, 0)
            if amount <= 0 or self.vault < amount:
                raise RuntimeError("nothing to withdraw")
            if self.safe:
                self.balance[who] = 0            # effect first
            self.vault -= amount
            who.receive(self, amount)             # interaction: control passes to the receiver
            self.balance[who] = 0                 # the buggy bank updates only now
        finally:
            if self.locked_style:
                self.lock = False

class Attacker:
    def __init__(self):
        self.wallet = 0
        self.calls = 0
    def receive(self, bank, amount):
        self.wallet += amount
        self.calls += 1
        try:
            bank.withdraw(self)                   # call straight back in
        except RuntimeError as e:
            if self.calls == 1:
                print("   second call stopped:", e)

for name, bank in [("buggy", Bank(safe=False)), ("checks effects interactions", Bank(safe=True)),
                   ("reentrancy lock", Bank(safe=False, locked_style=True))]:
    for i in range(10):
        bank.deposit(f"customer{i}", 1)
    evil = Attacker()
    bank.deposit(evil, 1)
    print(name)
    bank.withdraw(evil)
    print(f"   attacker put in 1, now holds {evil.wallet}, bank vault left {bank.vault}")
''')

K.code('overflow', r'''
# Fixed width integers: what Solidity before 0.8 did silently, and what 0.8 does now
def unchecked(x, bits=256):
    return x % (2 ** bits)                         # wrap around, no error

def checked(x, bits=256):
    if not 0 <= x < 2 ** bits:
        raise OverflowError("Panic(0x11): arithmetic overflow or underflow")
    return x

print("uint8   0 - 1   unchecked =", unchecked(0 - 1, 8))
print("uint8 250 + 10  unchecked =", unchecked(250 + 10, 8))
try:
    checked(0 - 1, 8)
except OverflowError as e:
    print("uint8   0 - 1   checked   ->", e)

# BeautyChain batchTransfer (April 2018): total = count * value, then check sender balance >= total
count = 2
value = 2 ** 255                                   # chosen by the attacker
total = unchecked(count * value)                   # 2 * 2^255 = 2^256, which wraps to 0
print("\nBeautyChain total to deduct:", total)
print("balance check 'balance >= total' passes with any balance, yet each receiver gets", value)
print("that is about 5.8 x 10^76 tokens created from nothing")
''')

K.code('access_control', r'''
# Missing access control: the Parity multisig mistake in miniature (July 2017)
class Wallet:
    def __init__(self):
        self.owners = set()
        self.funds = 0

    def init_wallet(self, caller, owners):
        # BUG: anyone may call this, at any time, and it replaces the owners
        self.owners = set(owners)

    def init_wallet_fixed(self, caller, owners):
        if self.owners:
            raise PermissionError("already initialised")
        self.owners = set(owners)

    def withdraw(self, caller, amount):
        if caller not in self.owners:
            raise PermissionError(f"{caller} is not an owner")
        self.funds -= amount
        return amount

w = Wallet()
w.init_wallet("deployer", {"alice", "bob"})
w.funds = 1000
w.init_wallet("mallory", {"mallory"})              # the attacker simply re initialises
print("stolen:", w.withdraw("mallory", 1000), " funds left:", w.funds)

v = Wallet()
v.init_wallet_fixed("deployer", {"alice", "bob"})
try:
    v.init_wallet_fixed("mallory", {"mallory"})
except PermissionError as e:
    print("fixed wallet:", e)

# tx.origin is the person who started the transaction, msg.sender is whoever called this contract
def is_owner_bad(tx_origin, msg_sender, owner):
    return tx_origin == owner                       # a malicious contract the owner calls passes this

def is_owner_good(tx_origin, msg_sender, owner):
    return msg_sender == owner

print("tx.origin check fooled by a phishing contract:", is_owner_bad("alice", "evil_contract", "alice"))
print("msg.sender check:", is_owner_good("alice", "evil_contract", "alice"))
''')

K.code('amm_oracle', r'''
# A flash loan pumps a constant product pool, and a lending app that trusts the spot price pays for it
def swap(r_in, r_out, amount, fee=0.003):
    amount_after_fee = amount * (1 - fee)
    return r_out - r_in * r_out / (r_in + amount_after_fee)

def attack(loan, oracle):
    usdc, eth = 200_000.0, 100.0                 # pool reserves, price 2,000
    got_eth = swap(usdc, eth, loan)
    usdc, eth = usdc + loan, eth - got_eth
    spot = usdc / eth
    price = spot if oracle == "spot" else 2000 * (1 - 12 / 1800) + spot * 12 / 1800
    borrowed = 0.75 * 10 * price                 # 10 ETH deposited as collateral, 75% loan to value
    usdc_back = swap(eth, usdc, got_eth)
    profit = borrowed + usdc_back - loan * 1.0009 - 10 * 2000
    return spot, price, borrowed, profit

for loan in (100_000, 200_000, 400_000):
    for oracle in ("spot", "twap"):
        spot, price, borrowed, profit = attack(loan, oracle)
        print(f"loan {loan:7,d} oracle {oracle:4s}: pool price {spot:8,.0f}, oracle {price:8,.0f}, "
              f"borrowed {borrowed:9,.0f}, attacker profit {profit:10,.0f}")
''')

K.code('sandwich', r'''
# A sandwich attack and how the victim's slippage limit caps it
def buy(usdc, eth, amount):
    return eth - usdc * eth / (usdc + amount * 0.997)

def sandwich(slippage, victim=20_000, gas=30):
    X, Y = 200_000.0, 100.0
    fair = buy(X, Y, victim)
    min_out = fair * (1 - slippage)
    lo, hi = 0.0, 400_000.0
    for _ in range(60):                             # the biggest front run that still lets the victim trade
        a = (lo + hi) / 2
        e = buy(X, Y, a)
        if buy(X + a, Y - e, victim) >= min_out:
            lo = a
        else:
            hi = a
    a = lo
    e = buy(X, Y, a)
    x1, y1 = X + a, Y - e
    got = buy(x1, y1, victim)
    x2, y2 = x1 + victim, y1 - got
    sold = x2 - x2 * y2 / (y2 + e * 0.997)
    return fair, got, sold - a - gas

for s in (0.005, 0.02, 0.05, 0.10):
    fair, got, profit = sandwich(s)
    verdict = "attack" if profit > 0 else "not worth it"
    print(f"slippage {s:5.1%}: victim gets {got:.3f} of {fair:.3f} ETH, bot profit {profit:9.2f} -> {verdict}")
''', long=True)

K.code('approvals', r'''
# Token approvals: why "unlimited" approvals turn one bad signature into a total loss
MAX = 2 ** 256 - 1

class Token:
    def __init__(self):
        self.balance = {"you": 5000}
        self.allowance = {}

    def approve(self, owner, spender, amount):
        self.allowance[(owner, spender)] = amount

    def transfer_from(self, spender, owner, to, amount):
        if self.allowance.get((owner, spender), 0) < amount:
            raise PermissionError("not approved")
        if self.allowance[(owner, spender)] != MAX:
            self.allowance[(owner, spender)] -= amount
        self.balance[owner] -= amount
        self.balance[to] = self.balance.get(to, 0) + amount

t = Token()
t.approve("you", "dex", MAX)                       # the app asked for unlimited spending
t.transfer_from("dex", "you", "pool", 100)         # your real trade
print("after trade:", t.balance)
# months later the app's contract is hacked, or you signed for a look alike phishing site
t.transfer_from("dex", "you", "attacker", t.balance["you"])
print("after the hack:", t.balance)

t2 = Token()
t2.approve("you", "dex", 100)                      # approve only what this trade needs
t2.transfer_from("dex", "you", "pool", 100)
try:
    t2.transfer_from("dex", "you", "attacker", 4900)
except PermissionError as e:
    print("exact approval:", e, "| your balance stays", t2.balance["you"])
''')

SOL_BAD = '''
// Vulnerable: sends ether before updating the ledger
function withdraw() external {
    uint amount = balances[msg.sender];
    require(amount > 0, "nothing to withdraw");
    (bool ok, ) = msg.sender.call{value: amount}("");
    require(ok, "send failed");
    balances[msg.sender] = 0;
}
'''
SOL_GOOD = '''
// Fixed: checks, then effects, then interactions, plus a lock
function withdraw() external nonReentrant {
    uint amount = balances[msg.sender];          // check
    require(amount > 0, "nothing to withdraw");
    balances[msg.sender] = 0;                    // effect
    (bool ok, ) = msg.sender.call{value: amount}("");   // interaction
    require(ok, "send failed");
}
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('idea', 'Ethereum: a world computer whose programs hold money', f'''
<h3>The jukebox made of glass</h3>
<p>In a café there is a jukebox. You put in a coin, press B7, and it plays. Nobody has to be standing behind it. It does not care who you are, whether you were nice, or whether it is raining. Coin in, song out. Always.</p>
<p>Now imagine that it holds not records but money. Coin in, loan out. Coin in, share out. And imagine that its case is made of glass, so that anybody can look at every cable, for as long as they like. And that it has been welded shut. If a cable is wrong, then it stays wrong. You cannot open it any more, not even if you built it yourself.</p>
<p>That is a smart contract. It is neither smart nor a contract. It is a small program that lives on a blockchain, holds money, and does exactly what it says inside. In 2013 Vitalik Buterin, who was 19 at the time, described a blockchain for programs like these. Ethereum has been running since 30 July 2015. Every node executes every program, and all of them get the same result.</p>
{wwh('A <b>smart contract</b> is a program stored on a blockchain such as Ethereum. Anyone can call it, every node runs it the same way, and it can hold and move cryptocurrency by itself.',
     'It replaces a trusted middleman (a bank, an exchange, an escrow agent) with public code. That removes one kind of trust but adds a new risk: a bug cannot be patched quietly, and stolen money cannot be recalled.',
     'Write small, well tested contracts in Solidity or Vyper, follow known safe patterns, use audited libraries, test with fuzzers and formal tools, get independent audits, and keep emergency controls such as a pause switch behind a time delay.')}
<p>From the point of view of security, there are three things here that do not exist together anywhere else. Everybody can read the program, attackers too, for weeks. Hardly anything can be corrected afterwards. And the prize is right inside.</p>
{table(['Account type', 'Controlled by', 'Has code?', 'Can start a transaction?'], [
    ['Externally owned account (EOA)', 'A private key held by a person', 'No, but since May 2025 it can be linked to one (EIP-7702)', 'Yes'],
    ['Contract account', 'Its own code', 'Yes', 'No, it only reacts when called']])}
<p>There are two kinds of accounts. One belongs to people and is opened with a key. The other belongs to a program. A program never does anything by itself. Somebody has to put in the first coin.</p>
<h3>The shower at the campsite</h3>
<p>At a campsite the shower takes coins. Fifty cents, four minutes. If you forget to turn it off, it turns itself off at some point, possibly while you still have shampoo in your hair. That is annoying for you, but the water of the campsite is safe.</p>
<p>This is exactly why every step of a program costs something here. The unit is called gas. If a program gets stuck in an endless loop, the gas runs out, it stops, and everything is as it was before. Only the coin is gone.</p>
{run('gas_fee')}
<p>Simply sending costs 21,000 gas. At the prices in the example that is 1.39 dollars. A swap on an exchange costs seven times as much, because more is calculated. Look at the word &ldquo;burned&rdquo;: most of the fee goes to nobody. It is destroyed.</p>
<p>In the middle you see how the price breathes. After every full block it rises by an eighth, from 20 to 22.50 to 25.31. If the block is half full, it stays. If it is empty, it falls. And right at the bottom is the shower: 100,000 gas are enough for 333 rounds, and then it is over.</p>
{fxs(fx('Transaction fee after EIP-1559', 'fee = gas used &times; (base fee + priority tip)', '21,000 gas at 20 + 2 gwei: 462,000 gwei = 0.000462 ETH.', key=True),
     fx('Base fee update', 'base<sub>next</sub> = base &times; (1 + &frac18; &times; (used &minus; target) / target)', 'A full block (twice the target) raises it by 12.5%.', key=True),
     fx('Units', '1 ether = 10<sup>9</sup> gwei = 10<sup>18</sup> wei', 'Fees are quoted in gwei.'))}
{scene('Around you', '<p>A metro token gate is a simple smart machine: insert a valid token and the gate opens, with nobody checking. If its software had a bug that opened the gate for a bent coin, everyone would soon know. A smart contract is like that gate, except it guards money and the whole world can study its wiring.</p>')}
{src('Buterin (2013), Wood (yellow paper), EIP-1559, Solidity documentation, SWC registry, OWASP Smart Contract Top 10, Daian et al. (2020), public post mortems of The DAO, Parity, BeautyChain, bZx, Harvest, Poly Network, Wormhole, Ronin, Nomad, Mango Markets and Euler.')}
''', kw=['Ethereum', 'Vitalik Buterin', 'white paper', 'smart contract', 'EVM', 'externally owned account', 'contract account', 'gas', 'gwei', 'EIP-1559', 'base fee', 'priority fee', 'immutability', 'code is law', 'Solidity'])

K.lesson('reentrancy', 'Reentrancy: The DAO and calling back in', f'''
<h3>Grandpa and the pencil</h3>
<p>Grandpa has a tin of sweets and a notebook. Each grandchild has one sweet per day. When Mia comes, he looks into the notebook. &ldquo;You have not had one yet.&rdquo; He gives her a sweet, and then he looks for the pencil to write it down.</p>
<p>He takes a while over the pencil.</p>
<p>&ldquo;Grandpa, may I have a sweet?&rdquo; says Mia. Grandpa looks into the notebook. There is nothing there. &ldquo;You have not had one yet,&rdquo; he says, gives her one, and goes on looking for the pencil. Mia notices something.</p>
<p>This is called reentrancy, coming in again while the first visit is not over yet. Nobody broke anything open. Every single check was correct. Only the notebook was out of date.</p>
{viz('cyreentry')}
<p>There are 10 ether in the bank which belong to others. The attacker pays in 1. Then comes the special thing about Ethereum: if a contract is sent money, then a piece of its own program runs at once, in the middle of the sender&rsquo;s process. And this piece says: &ldquo;Please pay me out.&rdquo; In step 5 the ledger still says 1. In step 7 as well. It goes on like this eleven times, until step 25, when there is nothing left. Only then does grandpa find his pencil and enter &ldquo;0&rdquo; eleven times.</p>
<p>Then choose the second way of building it. Now it is written down first, and the sweet is given out afterwards. The second question finds a zero in the notebook. The third way is a chain on the door: while somebody is inside, nobody else gets in, not even the same person.</p>
{run('reentrancy_sim')}
<p>Three banks, three endings. With the buggy one the attacker has 11 and the vault 0. With the other two he has exactly the 1 which he paid in himself.</p>
{show('The bug in Solidity', SOL_BAD, {5: 'Sending ether hands control to the receiver, whose code can call withdraw again.', 7: 'The balance is cleared only after the send, too late.'}, lang='solidity')}
<p>In the real program it is the order of two lines. In line 5 the money goes out. In line 7 the ledger is set to zero. Between them lies one opportunity.</p>
{show('The fix', SOL_GOOD, {2: 'nonReentrant sets a lock for the whole call.', 5: 'The ledger is cleared before any outside call.'}, lang='solidity')}
<p>And here is the repaired version. The rule has a name that you can say to yourself: checks, effects, interactions. First check. Then change your own notes. And only at the very end speak to others.</p>
{fxs(fx('What the attacker takes from a buggy bank', 'taken = min(vault, deposit &times; number of re entries)', 'Deposit 1 into a vault of 11: 11 re entries take everything.', key=True),
     fx('The DAO in numbers', 'about 3.6 million of about 12.7 million ether raised', 'Roughly 28% of the fund.'))}
<p>On 17 June 2016 this happened for real. A huge fund called The DAO had collected about 150 million dollars. Somebody asked for his sweet again and again, and took 3.6 million ether with him. After weeks of argument the majority decided to turn the clock back. A minority said: &ldquo;It has been written down, so it counts.&rdquo; They kept on using the old chain, and it still exists today, under the name Ethereum Classic. A missing pencil has split a world in two.</p>
<p>And it is not over. Today it is usually more hidden. Mia does not ask grandpa again but quickly runs over to grandma, who looks into the same notebook.</p>
''', kw=['reentrancy', 'The DAO', 'hard fork', 'Ethereum Classic', 'checks effects interactions', 'nonReentrant', 'reentrancy guard', 'fallback', 'receive function', 'cross function reentrancy', 'read only reentrancy', 'OpenZeppelin'])

K.lesson('overflow', 'Integer overflow and the danger of silent maths', f'''
<h3>The scoreboard in the gym</h3>
<p>In the gym there is an old scoreboard with two digits. In a very long game the home team scores its hundredth point. The board shows 00. The caretaker shrugs. It cannot do more than 99.</p>
<p>And before the next game, somebody presses &ldquo;minus one&rdquo; by mistake at 00. The board shows 99. The home team is leading by 99 points before anybody has arrived.</p>
<p>Computers count with boards like these. The smallest here is called uint8 and goes up to 255. The usual one on Ethereum has 256 binary digits and reaches up to a number with 78 digits. You would think that is enough.</p>
{viz('cyoverflow')}
<p>The ring shows all 256 values of the small board. You have 0 and take 1 away. The pointer goes one step back and lands on 255. No error, no warning. Somebody who had nothing suddenly has the most that is possible. Then choose version 0.8. Now the program stops and says that this does not work. And try 250 plus 10: 4 comes out.</p>
{run('overflow')}
<p>The first three lines are the board. The last ones are a real theft. In April 2018 there was a coin called BeautyChain with a function for sending to several people at once. It calculated: number of recipients times amount, and checked whether you had that much. Somebody entered two recipients and as the amount half of the biggest possible number. Two times half is exactly one too many. The board jumped to 0.</p>
<p>&ldquo;Do you have at least 0?&rdquo; asked the program. Of course. And each recipient got a number with 77 digits.</p>
{fxs(fx('Range of an n bit unsigned integer', '0 to 2<sup>n</sup> &minus; 1', 'uint8: 0 to 255. uint256: 0 to about 1.158 &times; 10<sup>77</sup>.', key=True),
     fx('Wrap around (unchecked)', 'result = (a op b) mod 2<sup>n</sup>', 'uint8 0 &minus; 1 = &minus;1 mod 256 = 255.', key=True),
     fx('The BeautyChain total', '2 &times; 2<sup>255</sup> = 2<sup>256</sup> &equiv; 0 (mod 2<sup>256</sup>)', 'A balance check against 0 always passes.'))}
<p>Since December 2020 the usual programming language, Solidity, checks this by itself. But there are still old programs running from before that. And in new ones this check is sometimes switched off to save gas, with the word <code>unchecked</code>. If you see this word, then stop and calculate whether it is really impossible to reach the edge.</p>
{note('Checked maths stops wrap arounds, but it cannot stop logic mistakes such as rounding in the wrong direction. Rounding errors in share calculations caused large losses in 2023, so always round in favour of the contract.', 'warn')}
<p>The note is about a quieter relative. If somebody asks for 10 divided by 3, you have to round. If you round in favour of the customer, he gives you a present of a third of a cent, and a machine can fetch this a million times. So always round in favour of the till.</p>
''', kw=['integer overflow', 'underflow', 'uint256', 'uint8', 'wrap around', 'BeautyChain', 'batchTransfer', 'CVE-2018-10299', 'SafeMath', 'Solidity 0.8', 'checked arithmetic', 'Panic 0x11', 'unchecked block', 'rounding'])

K.lesson('access', 'Access control: who is allowed to call this function', f'''
<h3>The suitcase lock</h3>
<p>New suitcases have a lock with three little wheels. In the shop it is set to 000. To choose your own number, you press a small button with a pen, turn, and let go. After that only your number works.</p>
<p>With some of them, the button still works while the suitcase is closed. Then the best number is of no use. Anybody with a pen can set their own.</p>
<p>In July 2017 this was the most popular wallet for groups on Ethereum. It was called Parity, and several owners had to sign together. It had a function that was called once at the beginning and set who the owners were. Nobody had written in that it could be called only once. On 19 July somebody pressed the button with a pen on three wallets, and was the only owner. 153,000 ether, around 30 million dollars.</p>
{run('access_control')}
<p>In the first line of the output that is exactly what happened: stolen 1,000, 0 left. In the second the button works only once, &ldquo;already initialised&rdquo;.</p>
<h3>The man who only wanted to have a look</h3>
<p>The story goes on. Parity repaired it, and put the shared parts into a kind of library that all the wallets used. On 6 November 2017 a user called devops199 was looking around in it. The library itself had never been set up. So he set it up and became its owner. Then he tried out the function &ldquo;delete&rdquo;. He wrote that it had been an accident.</p>
<p>513,774 ether had been lying in wallets that relied on this library. They are still there. You can see them. Nobody will ever get at them again.</p>
{table(['Access mistake', 'Real example', 'Fix'], [
    ['Initialiser that anyone can call again', 'Parity multisig, July 2017, about 153,000 ether stolen', 'An initializer modifier that runs only once, set during deployment'],
    ['Uninitialised library with a self destruct', 'Parity library, November 2017, about 513,774 ether frozen', 'Initialise and lock library contracts, avoid self destruct'],
    ['Checking tx.origin for ownership', 'Phishing contracts that ride on the owner’s call', 'Check msg.sender'],
    ['Missing onlyOwner on an admin function', 'Many token contracts that let anyone mint', 'Role based access control, tests for every privileged function'],
    ['Unsafe delegatecall to user supplied code', 'Code runs with the caller’s storage and funds', 'Only delegatecall to fixed, trusted implementations']])}
<p>All the rows have one thing in common: they are not difficult. Nobody needed to calculate anything. A question had been forgotten: who may call this?</p>
<p>The third row needs a word of explanation. In Ethereum there are two answers to &ldquo;who is asking?&rdquo;. <code>msg.sender</code> is the one who is standing in front of you. <code>tx.origin</code> is the one who originally set the whole thing in motion. If a stranger comes with a note, saying that your boss sent him, then <code>tx.origin</code> believes that it is the boss. That is why the last two lines of the output say <code>True</code> and <code>False</code>. Always ask the one who is standing in front of you.</p>
<p>And in the last row: some programs simply delegate a task to another program that is allowed to work with their money meanwhile. You give this to somebody whom you have known for years, or to nobody.</p>
''', kw=['access control', 'Parity multisig', 'initWallet', 'devops199', 'self destruct', 'frozen funds', 'tx.origin', 'msg.sender', 'onlyOwner', 'Ownable', 'AccessControl', 'delegatecall', 'initializer'])

K.lesson('oracle', 'Oracles and flash loans: bending prices for one transaction', f'''
<h3>The pawnbroker and the teapots</h3>
<p>At the flea market there is a pawnbroker, Mr. Osei. If you bring him something, he lends you three quarters of its value. He does not know much about teapots. So he looks across at the stall opposite and reads the price tag there.</p>
<p>At the stall opposite the rule is: the fewer teapots left, the more expensive the next one. On this morning they cost 20.</p>
<p>A woman comes, buys up almost all the teapots, and the price tag for the few remaining ones now says 80. Then she takes her own old teapot out of her bag. Mr. Osei looks across. &ldquo;80. So I can give you 60.&rdquo; She takes the 60, goes back, and sells the whole lot of teapots back to the stall. The price tag says 20 again. She never collects her teapot from Mr. Osei. For 60 she would have to be stupid.</p>
<p>A program on the blockchain cannot look out of the window. If it wants to know what something costs, it has to ask somebody. This somebody is called an oracle. And if the oracle is a single price tag that anybody can turn, then you are Mr. Osei.</p>
<h3>And where does she get the money from?</h3>
<p>You would need a lot of it to buy up all the teapots. This is where something comes in that exists only here. A flash loan lends you any amount, millions, without security, on one condition: it has to be back before the same transaction is over. If not, then nothing happened. The whole thing is undone, as if it had never been.</p>
<p>For the lender that is perfectly safe. For everybody else it means that anybody can be a millionaire for one moment.</p>
{viz('cyflash')}
<p>200,000 borrowed. Almost 50 of the 100 ether bought. The price climbs from 2,000 to 7,988. For 10 ether of her own, which are really worth 20,000, she gets 59,910. Everything else goes back. 39,129 are left over, in a single transaction. Go through the steps one by one and look for the point at which somebody did something forbidden. There is none. Every program did what it says inside.</p>
<p>Then set the source of the price to the 30 minute average. Mr. Osei no longer looks at the price tag, he asks what it had been over the last half hour. The 12 seconds hardly count.</p>
{run('amm_oracle')}
<p>Compare the lines in pairs. With the price tag a profit of 39,129. With the average the price is 2,040, and the attacker loses 5,481. And even with twice as much money she loses. The attack is no longer worth it, and that is the best thing that you can achieve.</p>
{fxs(fx('Constant product pool', 'x &times; y = k, price = x / y', '200,000 USDC and 100 ETH: price 2,000, k = 20,000,000.', key=True),
     fx('Output of a swap (0.3% fee)', '&Delta;y = y &minus; x y / (x + 0.997 &Delta;x)', 'Buying with 200,000 USDC: 100 &minus; 20,000,000 / 399,400 &asymp; 49.92 ETH.', key=True),
     fx('Time weighted average price', 'TWAP = &Sigma; price<sub>t</sub> &times; &Delta;t / &Sigma; &Delta;t', 'A 12 second pump in a 30 minute window has weight 12 / 1800 &asymp; 0.0067.', key=True),
     fx('Flash loan fee', 'repay = loan &times; (1 + fee)', 'Aave version 2 charged 0.09%: 200,000 &times; 1.0009 = 200,180.'))}
<p>The first card is the stall. Two heaps whose product stays the same. If one gets smaller, the other has to get bigger. The third card gives the average: 12 seconds out of 1,800 have a weight of less than 1 percent.</p>
<p>In February 2020 this happened to a service called bZx, and in October 2020 Harvest Finance lost about 34 million dollars. In October 2022 it hit Mango Markets, around 110 million. There somebody had even turned up the price of the platform&rsquo;s own coin. So take several sources. Take averages. And above all never accept something as a deposit that is only traded at one small stall.</p>
''', kw=['oracle', 'price oracle', 'automated market maker', 'AMM', 'constant product', 'x y = k', 'flash loan', 'price manipulation', 'bZx', 'Harvest Finance', 'Mango Markets', 'TWAP', 'time weighted average price', 'Chainlink'])

K.lesson('mev', 'Front running, sandwiches and MEV: the public waiting room', f'''
<h3>The note on the bakery door</h3>
<p>In a village the baker has a rule: whoever wants something writes it on a note and sticks it on the door. When he opens, he works through the notes. But not in the order in which they were stuck there. Whoever has added a tip gets served first.</p>
<p>You stick up a note: &ldquo;All the rye rolls you can give me for 20 euros.&rdquo; A boy is leaning against the lamp post and reads. He sticks up his own note with a bigger tip: &ldquo;20 rye rolls.&rdquo; The baker opens. The boy gets his. Now there are only a few left, and they are dearer. You get fewer than you had thought. Then the boy sells his back, at the new price.</p>
<p>You were in the middle, the boy was the bread. That is why it is called a sandwich. And the door with the notes really exists. It is called the mempool, the public waiting room in which every transaction hangs before it gets into a block.</p>
{viz('cysandwich')}
<p>Priya wants to buy for 20,000. That would give her 9.066 ether. She has set that she accepts up to 5 percent less. The bot works out exactly how far it can go, and buys for 5,451 before her. Priya gets 8.613. That is precisely her limit, not a crumb more. The bot sells and has earned 1,026.</p>
<p>Then lower the limit. At 0.5 percent the bot still earns 76, that is less than a tenth. At 0.1 percent it is no longer worth its fees, and it leaves her in peace.</p>
{run('sandwich')}
<p>So this limit, called slippage, is not just some setting. It is the amount that you put on the table with a note saying &ldquo;whoever wants it may take it&rdquo;. If you set it to 10 percent because it is always so annoying when the purchase is cancelled, then somebody takes 2,071.</p>
{fxs(fx('Victim’s minimum output', 'min out = fair output &times; (1 &minus; slippage)', 'Fair 9.066 ETH with 5%: at least about 8.613 ETH.', key=True),
     fx('Bot profit', 'profit = sell proceeds &minus; front run cost &minus; gas', 'If this is not positive, the bot does not attack.', key=True),
     fx('Commit and reveal', 'commit c = H(choice &#8214; random salt), reveal later', 'Nobody can read the choice from the hash in time to copy it.'))}
<p>Whoever sets the order earns money with it. This is called MEV, the value that can be squeezed out of the order. Philip Daian and his colleagues described it in 2020, and since then hundreds of millions have been earned with it.</p>
<p>What helps besides a tight limit? Do not stick the note on the door but push it under the door at the back. For this there are private routes that lead straight to those who build the blocks, and many wallets offer them. Or the trick of the third card: first you stick up a sealed envelope, and only when everybody has stuck theirs up are they opened.</p>
''', kw=['mempool', 'front running', 'back running', 'sandwich attack', 'MEV', 'maximal extractable value', 'Flash Boys 2.0', 'slippage', 'private transaction', 'commit reveal', 'block builder', 'priority tip'])

K.lesson('bridges', 'Bridges, signatures and approvals: the biggest thefts', f'''
<h3>Two banks of a river</h3>
<p>There are two villages on a river, and each has its own money. If you want to pay on the other side, you give your coins to the ferry house on this side. They are locked in there, and on the other side you get tokens that count just as much. If you bring the tokens back, you get your coins.</p>
<p>So in the ferry house there are the coins of all the people who are on the other side at the moment. It is the fullest house in the whole valley. And there is one question on which everything depends: who decides whether somebody has really handed something in on the other side?</p>
<p>This is called a bridge between two blockchains, and the biggest thefts happened on these.</p>
{table(['Incident', 'Year', 'Amount (approx.)', 'Root cause'], [
    ['Poly Network', '2021', '611 million dollars, later returned', 'A cross chain message could change who the keepers were'],
    ['Wormhole', '2022', '326 million dollars', 'Signature verification could be bypassed'],
    ['Ronin', '2022', '625 million dollars', '5 of 9 validator keys stolen, social engineering'],
    ['Nomad', '2022', '190 million dollars', 'An upgrade made unproven messages valid, copied by hundreds'],
    ['Euler Finance', '2023', '197 million dollars, later returned', 'A donation function skipped a health check']])}
<p>With Ronin nine people had the right to vote, and five were enough. That sounds like a lot. But several of these keys were kept in the same place. One of the employees received a wonderful job offer in March 2022, with interviews and a contract as a file. There was no job. 625 million dollars were gone, and it was noticed only six days later, when a customer could not collect his money.</p>
<p>With Nomad it was a mistake in a new version: an empty message was considered to be proven. One person noticed it. Then hundreds of others simply copied what he had done and put in their own address. It was like a village in which somebody calls out that the ferry house is open.</p>
{attack([
    ('Steal a threshold of bridge validator keys', 'Many independent validators in different organisations, hardware keys, a higher threshold, withdrawal limits and delays'),
    ('Replay a valid signature on another chain or a second time', 'Include the chain id and a nonce in every signed message (EIP-712)'),
    ('Phishing site asks for an unlimited token approval', 'Approve exact amounts, read what the wallet shows, revoke old approvals'),
    ('Malicious upgrade of a proxy contract', 'Upgrades behind a multisig and a timelock, so users can see and react')])}
<h3>The milkman and the purse</h3>
<p>The second part of this lesson is smaller and more likely to affect you. The milkman comes every morning. You do not want to be woken up. So you put your purse in front of the door with a note: &ldquo;Take what you need.&rdquo; He takes 1.20. For years.</p>
<p>Then somebody steals his coat, puts it on and goes from door to door.</p>
<p>In order that an app can use your coins, you give it a permission, an approval. For convenience many ask for &ldquo;unlimited&rdquo;.</p>
{run('approvals')}
<p>You traded 100. 4,900 are left. Months later the app is hacked, and the 4,900 are gone, although you did nothing on that day. Your permission from back then was still in front of the door. Below that the same story with a note saying &ldquo;100&rdquo;: &ldquo;not approved&rdquo;, everything stays there.</p>
<p>There are pages on which you can see and withdraw all your old permissions. Most people are surprised at how many purses they have standing outside. And since May 2025 a normal account can also be linked to a program, with a single signature. That is practical, and it is the biggest purse of all. So read what your wallet shows you before you sign it.</p>
''', kw=['bridge', 'cross chain', 'Ronin', 'Axie Infinity', 'Lazarus', 'Wormhole', 'Nomad', 'Poly Network', 'Euler Finance', 'signature replay', 'EIP-712', 'chain id', 'token approval', 'unlimited approval', 'revoke', 'proxy upgrade', 'timelock'])

K.lesson('audit', 'Building contracts safely: patterns, tools and audits', f'''
<h3>The stonemason</h3>
<p>A stonemason is carving an inscription. After that it stays there for two hundred years. He cannot rub anything out. So before the first blow he has the text read by somebody. The widow finds that the middle name is missing. The son finds that the year is wrong. The priest finds a mistake in the Latin. And the apprentice, who reads backwards letter by letter, finds that there are two e&rsquo;s in a row.</p>
<p>Four readers, four different mistakes. None would have found them all.</p>
{versus('Ways to find contract bugs', ['', 'Unit tests', 'Static analysis', 'Fuzzing', 'Formal verification', 'Audit'], [
    ['Finds', 'Bugs you thought of', 'Known patterns', 'Surprising sequences of calls', 'Every violation of a stated rule', 'Design and logic flaws'],
    ['Misses', 'What you did not imagine', 'New kinds of bugs', 'Rare deep paths', 'Rules nobody wrote down', 'Anything outside the scope and time'],
    ['Example tools', 'Foundry, Hardhat', 'Slither', 'Echidna, Foundry', 'Certora, SMTChecker', 'Independent firms, contests']],
    'No single method is enough. The large losses usually came from issues that one method could have caught and nobody ran.')}
<p>Read the row &ldquo;Misses&rdquo;. It is more important than &ldquo;Finds&rdquo;. Unit tests are the son: he checks what he knows. Static analysis is the priest with his list of typical mistakes. Fuzzing is a child that presses all the buttons in any order, ten million times, while you watch whether something happens that must never happen. What must never happen has a name, an invariant. &ldquo;The sum of all balances is exactly what is in the vault.&rdquo; Formal verification proves that a rule can never be broken. But if nobody wrote down the rule about the middle name, then it proves, without any gap, a wrong inscription.</p>
{steps('A secure release process for a smart contract', ['Write a short specification and the invariants that must always hold.',
       'Build on audited libraries and the checks effects interactions pattern.',
       'Unit test every function, including every way it should fail.',
       'Run a static analyser (Slither) and a fuzzer with invariants (Echidna or Foundry).',
       'Formally verify the most valuable rules.',
       'Get at least one independent audit and fix every finding.',
       'Launch with deposit caps, a pause switch, a timelock on upgrades and a bug bounty.',
       'Monitor transactions live and keep an incident plan ready.'])}
<p>The order is not chance. The first step is one in which nothing is programmed: write down in words what must always be true. Most teams would like to skip it. The seventh is for the case that everybody was wrong all the same. You start with little money in it. There is an emergency stop. Changes have to hang on the notice board for a few days, so that those who do not like them can leave.</p>
<p>There are lists of known mistakes. The Smart Contract Top 10 of OWASP is being kept up to date. The older SWC list explains the basics well, but it has not been maintained for years.</p>
<p>If this appeals to you: this work exists as a profession, and some projects have paid millions for a single reported hole.</p>
{safe('Practise on deliberately vulnerable training games such as Ethernaut or Damn Vulnerable DeFi, on a local test chain or a public test network with free test ether. Never test an attack on a contract that holds real people’s money. Report real bugs through the project’s bug bounty.')}
''', kw=['smart contract audit', 'OpenZeppelin', 'Slither', 'Echidna', 'Foundry', 'fuzzing', 'invariant', 'formal verification', 'bug bounty', 'pause switch', 'timelock', 'SWC registry', 'OWASP Smart Contract Top 10', 'Ethernaut'])

K.lesson('levels', 'From beginner to expert', f'''
<p>Children understand the jukebox at once. And they usually ask by themselves: &ldquo;And if it is broken?&rdquo; Then you say: it is welded shut. This is the point at which most adults go quiet as well.</p>
{ladder(
    '<p>A smart contract is a vending machine for money that lives on the blockchain. Everyone can read its code, and if it has a bug, the money can be taken and nobody can give it back.</p>',
    '<p>Gas and EIP-1559 fees, checks effects interactions, uint wrap (a op b) mod 2<sup>n</sup>, x y = k pools and TWAP, slippage limits and sandwiches, the main incidents.</p>',
    '<p>Write Solidity with OpenZeppelin, test with Foundry, fuzz invariants, run Slither, review against the SWC registry, design oracles, timelocks and pause switches, respond to live incidents.</p>',
    '<p>Research formal verification of DeFi protocols, MEV and fair ordering, cross chain bridge security, and new compiler and EVM level bugs.</p>')}
{grow('Explain how smart contracts can lose money.',
      'Find the classic bugs in small contracts and explain the fixes.',
      'Build and review contracts with professional tools and processes.')}
''', kw=['beginner', 'expert', 'Solidity developer', 'smart contract auditor', 'MEV research'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the savings club of Mindelo</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Mindelo, on the island of São Vicente in Cape Verde, twelve friends have a savings club. Each puts in 5,000 escudos every month, and each month a different one receives the whole 60,000. A roof, a boat engine, a wedding. Dona Zulmira has been keeping the notebook for nineteen years, and nothing has ever been missing.</p>
<p>But three have moved, to Rotterdam, to Boston, to Luxembourg, and sending the money is expensive. Zulmira&rsquo;s grandson Nuno has learned to write smart contracts. In a weekend he builds the club. Everybody pays in from their phone, and on the first of the month whoever&rsquo;s turn it is presses &ldquo;collect&rdquo;.</p>
<p>He puts it on a test network, on which the money is worth nothing, and invites everybody to try and trick it. For a round of grilled fish, paid by him.</p>
<p>Ivone, who has a stall at the fish market, finds something after ten minutes. She presses &ldquo;collect&rdquo; twice very quickly. Nothing. Then she has her niece write her a little program which, on receiving the money, immediately presses again. 120,000. &ldquo;It paid out first and then turned over the page,&rdquo; says Zulmira when Nuno shows her the place. &ldquo;I always turn the page first. Otherwise you get confused when somebody talks to you.&rdquo;</p>
<p>Toy, a retired ship&rsquo;s engineer, does not touch the button at all. He reads. &ldquo;Here it says that you can add members. Who can?&rdquo; Nuno looks. Anybody. He had wanted to do that later.</p>
<p>The last one is Zulmira herself. She has a question, not a trick. &ldquo;Three years ago Beto&rsquo;s wife was ill. It was not his turn. We talked, and he got it that month. How does it do that?&rdquo; Nuno opens his mouth and closes it again.</p>
<p>They sit there for a long time that evening. In the end the program does very little. It collects, it counts, and it shows everybody what has been paid in. It has a limit, never more than one round. It pays out when it is somebody&rsquo;s turn, and turns the page first. And if seven of the twelve sign, the order changes. For Beto.</p>
<p>&ldquo;Then what is my notebook for?&rdquo; asks Zulmira. &ldquo;For the names of the children,&rdquo; says Nuno. It turns out that she had been noting them down there for nineteen years too.</p>
<p>Ivone gets her fish. She brought it herself, it is the best at the market.</p>
<h3>A wrong belief: &ldquo;Code is law&rdquo;</h3>
<p>This sentence means: whatever the program does is right, by definition. It is attractive because it sounds so clear. No judges, no arguments.</p>
<p>But a program does what is written there, not what was meant. The DAO did not contain a single line that was broken. It contained two in the wrong order. And when 3.6 million ether were gone, even most of those who loved the sentence decided that it did not count this time.</p>
<p>So somebody has to think beforehand about what happens if it goes wrong. Who may stop it, who may change it, and who watches those people. That is not a weakness of the design. It belongs to the design.</p>
<h3>What you should take with you</h3>
<ul><li>The case is made of glass and welded shut. Test before, not after.</li><li>First write it down, then hand it out.</li><li>Every board has an edge. Ask what happens there.</li><li>With every function ask: who may call this?</li><li>Never believe a single price tag.</li><li>Everybody reads your note on the door. Set a tight limit.</li><li>The biggest vault is on the bridge. Several keys help only if they are kept in several places.</li><li>Look at which purses you have left outside the door.</li></ul>
<p>Something for today: take any rule of a game or of your household and try to follow it so literally that something stupid comes out. &ldquo;Everybody may have one dessert.&rdquo; How big is one. If you find something, then you have done your first audit.</p>
{recap([
    '<b>Ethereum</b>: public programs (smart contracts) on the EVM, EOAs and contract accounts, gas, fee = gas &times; (base + tip). Code is public and hard to change.',
    '<b>Reentrancy</b>: sending ether hands over control. The DAO (June 2016, about 3.6 million ether, Ethereum Classic split). Fix: checks effects interactions plus nonReentrant.',
    '<b>Overflow</b>: (a op b) mod 2<sup>n</sup> before Solidity 0.8. BeautyChain 2018. Now checked by default (Panic 0x11), beware unchecked blocks and casts.',
    '<b>Access control</b>: Parity July 2017 (initWallet, about 153,000 ether stolen) and November 2017 (library killed, about 513,774 ether frozen). Use msg.sender, not tx.origin.',
    '<b>Oracles and flash loans</b>: x y = k pools are easy to move. bZx, Harvest, Mango. Use TWAP and independent feeds.',
    '<b>MEV</b>: public mempool, sandwich attacks, slippage limits, private routes, commit and reveal.',
    '<b>Bridges and approvals</b>: Ronin, Wormhole, Nomad. Signatures need chain id and nonce, approve exact amounts.',
    '<b>Process</b>: audited libraries, tests, Slither, fuzzing invariants, formal verification, audits, bug bounties, timelocks.'],
    'Advanced 4.1: social engineering and phishing, because many of the thefts in this chapter began with a person being tricked.')}
{files('Three tasks: a safe withdraw, a checked add for uint8, and a constant product swap.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a smart contract?', ['A paper contract signed online', 'A program stored on a blockchain that anyone can call and that can move money by itself', 'An insurance policy', 'A private database'], 1, 'A vending machine for money.', 'It runs the same way on every node.')
K.quiz('e', 'Why is a bug in a deployed smart contract so serious?', ['Contracts are slow', 'The code is public and usually cannot be changed, and lost funds cannot be recalled', 'Gas is expensive', 'It is not serious'], 1, 'Public and permanent.', 'Attackers can study it, and there is no bank to reverse payments.')
K.quiz('e', 'What does gas do on Ethereum?', ['Makes blocks bigger', 'Charges for every step of computation, which stops endless loops', 'Encrypts transactions', 'Picks miners'], 1, 'A meter.', 'A loop stops when its gas runs out.')
K.quiz('e', 'A website you found in an advert asks you to approve unlimited spending of your tokens. What is safest?', ['Approve unlimited, it saves fees', 'Approve only the amount you need, or leave the site', 'Share your seed phrase instead', 'Approve twice'], 1, 'Approvals are permissions.', 'An unlimited approval lets the spender take everything later.')
K.quiz('m', 'What made The DAO attack possible?', ['A weak password', 'The contract sent ether before updating the balance, so the attacker could re enter', 'A 51% attack', 'Integer overflow'], 1, 'Order of operations.', 'This is reentrancy.')
K.quiz('m', 'In Solidity 0.7, a uint8 holding 0 has 1 subtracted. The result is', ['&minus;1', '0', '255', 'An error'], 2, 'Wrap around.', '&minus;1 mod 256 = 255.')
K.quiz('m', 'Why is checking tx.origin for ownership dangerous?', ['It is slow', 'A malicious contract called by the owner passes the check', 'It costs more gas', 'It is not available'], 1, 'Who started versus who called.', 'Use msg.sender, the direct caller.')
K.quiz('m', 'What must happen to a flash loan?', ['Repaid within a year', 'Repaid in the same transaction, or everything is undone', 'Repaid by the lender', 'Nothing'], 1, 'Atomic.', 'That is why it needs no deposit.')
K.quiz('m', 'What protects a lending app from one block price pumps?', ['A bigger pool only', 'A time weighted average price and independent price feeds', 'Higher gas', 'A longer password'], 1, 'Averages.', 'A 12 second pump barely moves a 30 minute average.')
K.quiz('h', 'In a sandwich attack, what limits how much the bot can take?', ['The gas limit', 'The victim’s slippage limit', 'The block size', 'The bot’s balance only'], 1, 'Minimum output.', 'The bot can only push the price until the victim’s trade would fail.')
K.quiz('h', 'Why did the Parity library freeze of November 2017 lock funds forever?', ['The keys were lost', 'The shared library contract was killed, so wallets depending on it could no longer run', 'A 51% attack', 'A court order'], 1, 'Self destruct.', 'About 513,774 ether stayed in wallets that can no longer execute.')
K.quiz('h', 'How did attackers take about 625 million dollars from the Ronin bridge?', ['Breaking SHA-256', 'Gaining control of 5 of the 9 validator keys', 'A sandwich attack', 'Integer overflow'], 1, 'Threshold signatures.', 'Social engineering helped them reach the threshold.')
K.quiz('h', 'Which signed message field stops a signature being replayed on another chain?', ['The gas price', 'The chain id', 'The block number', 'The token name'], 1, 'EIP-712 domain.', 'A nonce stops replay on the same chain.')
K.quiz('x', 'In the style of a UC Berkeley DeFi course question: a pool holds 200,000 USDC and 100 ETH with no fee. How much ETH does 200,000 USDC buy?', ['100', '50', '66.7', '25'], 1, 'x y = k.', '100 &minus; 20,000,000 / 400,000 = 50.')
K.quiz('x', 'In the style of an IIT Madras blockchain exam: which property must hold after any sequence of calls to a token contract?', ['Gas is constant', 'The sum of all balances equals the total supply', 'Every balance is equal', 'The owner holds half'], 1, 'An invariant.', 'Fuzzers and formal tools check rules like this.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A transfer uses 21,000 gas at a base fee of 20 gwei and a tip of 2 gwei. Fee in gwei?', '462000', 'gas &times; (base + tip).', ['20 + 2 = 22 gwei.', '21,000 &times; 22.', eq('462,000 gwei')], check=21000 * 22)
K.calc('e', 'That fee in ether? (1 ether = 10<sup>9</sup> gwei)', '0.000462', 'Divide by 10<sup>9</sup>.', ['462,000 / 1,000,000,000.', 'Move the decimal 9 places.', eq('0.000462 ETH')], check=462000 / 1e9)
K.calc('e', 'uint8 250 + 10 without checks. Result?', '4', '(a + b) mod 256.', ['260.', '260 &minus; 256.', eq('4')], check=(250 + 10) % 256)
K.calc('m', 'Largest value of a uint16?', '65535', '2<sup>16</sup> &minus; 1.', ['2<sup>16</sup> = 65,536.', 'Minus 1.', eq('65,535')], check=2 ** 16 - 1)
K.calc('m', 'A full block (twice the target). Base fee 20 gwei. Next base fee?', '22.5', '+12.5%.', ['20 &times; 0.125 = 2.5.', '20 + 2.5.', eq('22.5 gwei')], check=20 * 1.125)
K.calc('m', 'Pool 200,000 USDC and 100 ETH, no fee. ETH bought with 200,000 USDC?', '50', 'y &minus; k / (x + &Delta;x).', ['k = 20,000,000.', '20,000,000 / 400,000 = 50.', eq('100 &minus; 50 = 50 ETH')], check=100 - 200000 * 100 / 400000)
K.calc('m', 'After that trade the pool holds 400,000 USDC and 50 ETH. New price?', '8000', 'x / y.', ['400,000 / 50.', 'Price was 2,000.', eq('8,000 USDC per ETH')], check=400000 / 50)
K.calc('h', 'A lending app lends 75% of collateral value. 10 ETH valued at the pumped price of 8,000. Loan?', '60000', '0.75 &times; 10 &times; price.', ['Collateral 80,000.', 'Times 0.75.', eq('60,000 USDC')], check=0.75 * 10 * 8000)
K.calc('h', 'A 30 minute TWAP. Price 2,000 for 1,788 s and 8,000 for 12 s. TWAP?', '2040', 'Time weighted mean.', ['2,000 &times; 1,788 = 3,576,000.', '8,000 &times; 12 = 96,000. Sum 3,672,000.', eq('3,672,000 / 1,800 = 2,040')], check=(2000 * 1788 + 8000 * 12) / 1800)
K.calc('h', 'A flash loan of 200,000 with a 0.09% fee. Amount to repay?', '200180', 'loan &times; 1.0009.', ['0.09% of 200,000 = 180.', 'Add it.', eq('200,180')], check=round(200000 * 1.0009))
K.calc('h', 'Fair output 9.066 ETH and a 5% slippage limit. Minimum accepted? Round to 3 decimals.', '8.613', 'fair &times; 0.95.', ['9.066 &times; 0.95.', 'Round.', eq('&asymp; 8.613 ETH')], check=round(9.066 * 0.95, 3))
K.calc('x', 'BeautyChain: 2 receivers, value 2<sup>255</sup>, total computed mod 2<sup>256</sup>. Total?', '0', '2 &times; 2<sup>255</sup>.', ['= 2<sup>256</sup>.', '2<sup>256</sup> mod 2<sup>256</sup>.', eq('0')], check=(2 * 2 ** 255) % 2 ** 256)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('safe_withdraw', 'e', 'A withdraw that cannot be re entered',
         '<p>Complete <code>withdraw(self, who)</code> in the class. It must follow checks, effects, interactions: raise <code>ValueError</code> if the balance is 0, set the balance to 0 <b>before</b> calling <code>who.receive(self, amount)</code>, and reduce <code>vault</code>. The test attacker calls withdraw again from receive and should get nothing extra.</p>',
         '''
class Bank:
    def __init__(self):
        self.balance = {}
        self.vault = 0

    def deposit(self, who, amount):
        self.balance[who] = self.balance.get(who, 0) + amount
        self.vault += amount

    def withdraw(self, who):
        # your code here
        pass

class Evil:
    def __init__(self):
        self.got = 0
    def receive(self, bank, amount):
        self.got += amount
        try:
            bank.withdraw(self)
        except ValueError:
            pass

def run_attack():
    b = Bank()
    b.deposit("honest", 10)
    e = Evil()
    b.deposit(e, 1)
    b.withdraw(e)
    return e.got, b.vault
''', [('run_attack()', (1, 10))],
         '''
class Bank:
    def __init__(self):
        self.balance = {}
        self.vault = 0

    def deposit(self, who, amount):
        self.balance[who] = self.balance.get(who, 0) + amount
        self.vault += amount

    def withdraw(self, who):
        amount = self.balance.get(who, 0)
        if amount <= 0:
            raise ValueError("nothing to withdraw")
        self.balance[who] = 0
        self.vault -= amount
        who.receive(self, amount)

class Evil:
    def __init__(self):
        self.got = 0
    def receive(self, bank, amount):
        self.got += amount
        try:
            bank.withdraw(self)
        except ValueError:
            pass

def run_attack():
    b = Bank()
    b.deposit("honest", 10)
    e = Evil()
    b.deposit(e, 1)
    b.withdraw(e)
    return e.got, b.vault
''', 'Read the amount, check it, set the balance to 0, reduce the vault, and only then call receive.', '<p>Moving one line, the balance update, above the outside call is the whole fix. That is why auditors read the order of every function that sends value.</p>')
K.assign('checked_add', 'm', 'Checked and unchecked uint8 maths',
         '<p>Write <code>add_u8(a, b, checked)</code>. With <code>checked=False</code> return the sum wrapped into 0 to 255. With <code>checked=True</code> raise <code>OverflowError</code> if the true sum is outside 0 to 255, otherwise return it. b may be negative.</p>',
         '''
def add_u8(a, b, checked):
    # your code here
    pass
''', [('add_u8(250, 10, False)', 4), ('add_u8(0, -1, False)', 255), ('add_u8(7, -3, True)', 4), ('add_u8(200, 55, True)', 255)],
         '''
def add_u8(a, b, checked):
    s = a + b
    if checked:
        if s < 0 or s > 255:
            raise OverflowError("Panic(0x11)")
        return s
    return s % 256
''', 'Compute the true sum first. Python’s % already gives 255 for -1 % 256.', '<p>This is exactly the change Solidity 0.8 made: the same sum, plus one range check that turns a silent wrap into a cancelled transaction.</p>')
K.assign('cp_swap', 'h', 'A constant product swap',
         '<p>Write <code>swap_out(x, y, dx, fee)</code> for a pool with reserves x (token in) and y (token out). Apply the fee to the input, then return the output y &minus; x y / (x + dx (1 &minus; fee)) rounded to 4 decimals.</p>',
         '''
def swap_out(x, y, dx, fee):
    # your code here
    pass
''', [('swap_out(200000, 100, 200000, 0)', 50.0), ('swap_out(200000, 100, 20000, 0)', 9.0909), ('swap_out(100, 100, 100, 0)', 50.0), ('swap_out(200000, 100, 200000, 0.003)', 49.9249)],
         '''
def swap_out(x, y, dx, fee):
    dx_after = dx * (1 - fee)
    k = x * y
    return round(y - k / (x + dx_after), 4)
''', 'k = x * y stays fixed. The new y is k divided by the new x.', '<p>Notice how the output shrinks as the trade grows: half the pool’s USDC buys only half its ETH, at an average price of 4,000. That steep curve is what flash loan attackers and sandwich bots exploit.</p>')

K.must('Smart contracts', 'Public programs on the EVM that hold money. EOAs (keys) and contract accounts (code). Gas meters computation. EIP-1559: fee = gas &times; (base + tip), base burned, &plusmn;12.5% per block.')
K.must('Reentrancy', 'Sending value hands over control. The DAO, 17 June 2016, about 3.6 million ether, hard fork 20 July 2016, Ethereum Classic. Fix: checks, effects, interactions plus nonReentrant.')
K.must('Integer overflow', '(a op b) mod 2<sup>n</sup>. BeautyChain batchTransfer 2018 (2 &times; 2<sup>255</sup> = 0). Solidity 0.8 checked maths (December 2020), Panic 0x11. Watch unchecked blocks, casts, rounding.')
K.must('Access control', 'Parity July 2017 (open initWallet, about 153,000 ether) and November 2017 (library killed, 513,774 ether frozen). msg.sender not tx.origin. Ownable, AccessControl, initializer.')
K.must('Oracles and flash loans', 'x y = k, price x/y, output y &minus; k/(x + 0.997&Delta;x). Flash loans repaid in one transaction. bZx 2020, Harvest 2020, Mango 2022. TWAP and independent feeds.')
K.must('MEV', 'Public mempool, ordering by tip, sandwich attacks, slippage limits, private routes, commit and reveal. Daian et al. 2020.')
K.must('Bridges and process', 'Ronin (625 million, 5 of 9 keys), Wormhole, Nomad, Poly Network. Chain id and nonce in signatures, exact approvals. Audited libraries, tests, Slither, fuzzing invariants, formal verification, audits, bounties, timelocks.')

T = K.topic(
    slug='cy-ethereum', topic='cy-ethereum', step=(3, 'Blockchain and emerging systems', 'cy-a3', 'How blockchains, cryptocurrencies and smart contracts are secured, and how they are attacked.', 'Advanced'),
    title='Ethereum and smart contract security: reentrancy, overflow, oracles and MEV', short='Smart contract security', badge='3.2', minutes=90,
    lead='How programs that hold money on a blockchain get robbed and how to stop it: gas and fees, reentrancy and The DAO, integer overflow, access control and the Parity wallets, flash loans and price oracles, front running and sandwich attacks, bridge thefts and approvals, and a safe release process.',
    desc='Ethereum, smart contract, EVM, Solidity, gas, EIP-1559, reentrancy, The DAO, Ethereum Classic, checks effects interactions, nonReentrant, integer overflow, BeautyChain, SafeMath, Solidity 0.8, access control, Parity multisig, tx.origin, delegatecall, oracle, automated market maker, constant product, flash loan, price manipulation, TWAP, Chainlink, MEV, front running, sandwich attack, slippage, commit reveal, bridge, Ronin, Wormhole, Nomad, token approval, signature replay, audit, Slither, Echidna, Foundry, formal verification, bug bounty',
    summary='Smart contracts and gas, reentrancy and The DAO, integer overflow, access control and Parity, flash loans and oracles, MEV and sandwiches, bridges and approvals, and secure contract development.',
    keywords=['smart contract', 'Ethereum', 'reentrancy', 'The DAO', 'integer overflow', 'access control', 'flash loan', 'oracle', 'MEV', 'sandwich attack'],
    recap='<p>Update state before calling out, let the compiler check your maths, lock every privileged function, never trust a price one trade can move, and assume everyone can see your transaction before it lands.</p>',
    added='2026-11-22')
