"""Real screenshots of the Apache JMeter 5.6.3 GUI for the Setup chapters, taken under Xvfb.

    Xvfb :99 -screen 0 1366x800x24 &
    /tmp/claude-0/jmenv/bin/python tools/jmeter-build/screens/gui.py

It writes a small test plan, opens it in the JMeter GUI on display :99 (needs python-xlib and ImageMagick's import),
clicks through the tree with the X test extension like a person would, and saves cropped PNG files to
content/jmeter/img/. The Brainy Shop practice server is started so the run screenshots show real results.
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from Xlib import X, XK, display  # noqa: E402
from Xlib.ext import xtest  # noqa: E402

import jmx  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(ROOT, 'content', 'jmeter', 'img')
JM = os.environ.get('JMETER_HOME', '/tmp/claude-0/jm/apache-jmeter-5.6.3')
os.environ['DISPLAY'] = ':99'
D = display.Display(':99')


def move(x, y):
    xtest.fake_input(D, X.MotionNotify, x=x, y=y)
    D.sync()
    time.sleep(0.25)


def click(x, y, button=1, wait=0.8):
    move(x, y)
    xtest.fake_input(D, X.ButtonPress, button)
    xtest.fake_input(D, X.ButtonRelease, button)
    D.sync()
    time.sleep(wait)


def key(name, wait=0.4, ctrl=False):
    code = D.keysym_to_keycode(XK.string_to_keysym(name))
    cc = D.keysym_to_keycode(XK.string_to_keysym('Control_L'))
    if ctrl:
        xtest.fake_input(D, X.KeyPress, cc)
    xtest.fake_input(D, X.KeyPress, code)
    xtest.fake_input(D, X.KeyRelease, code)
    if ctrl:
        xtest.fake_input(D, X.KeyRelease, cc)
    D.sync()
    time.sleep(wait)


def shot(name, box=(138, 81, 1092, 640)):
    os.makedirs(OUT, exist_ok=True)
    x, y, w, h = box
    p = os.path.join(OUT, name)
    subprocess.run(['import', '-window', 'root', '-crop', f'{w}x{h}+{x}+{y}', '+repage', p], check=True)
    subprocess.run(['convert', p, '-strip', '-define', 'png:compression-level=9', p], check=True)
    print('wrote', p)


def row(i):
    """the y of tree row i (0 is the Test Plan)"""
    return 146 + 20 * i


def main():
    plan = jmx.plan('Brainy Shop first test', [
        jmx.defaults('localhost', 8080),
        jmx.group('Shoppers', users=5, ramp=5, loops=2, kids=[
            jmx.http('Home page', '/', kids=[jmx.assert_text('Brainy Shop')]),
            jmx.http('Product list', '/api/products'),
            jmx.timer(1000)]),
        jmx.view_tree(), jmx.summary_file('')])
    path = '/tmp/claude-0/t/first.jmx'
    os.makedirs('/tmp/claude-0/t', exist_ok=True)
    open(path, 'w').write(jmx.render(plan))
    shop = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(HERE), 'app', 'shop.py')], stdout=subprocess.DEVNULL)
    gui = subprocess.Popen([os.path.join(JM, 'bin', 'jmeter'), '-t', path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(22)
        click(230, row(0))
        shot('gui-testplan.png')
        click(165, row(2))            # expand Shoppers
        click(185, row(3))            # expand Home page
        click(228, row(2))
        shot('gui-threadgroup.png')
        click(260, row(3))
        shot('gui-http.png')
        click(280, row(4))
        shot('gui-assertion.png')
        click(228, row(2), button=3, wait=1.2)   # right click Shoppers: the Add menu
        move(270, row(2) + 12)
        time.sleep(1.0)
        move(560, row(2) + 12)                   # Sampler in the Add submenu
        time.sleep(1.2)
        shot('gui-addmenu.png')
        key('Escape')
        key('Escape')
        key('Escape')
        click(260, row(7))            # View Results Tree
        key('r', ctrl=True, wait=1)   # Run, Start
        time.sleep(16)
        shot('gui-run-tree.png')
        click(528, 375)               # first result in the tree
        time.sleep(1)
        shot('gui-run-sample.png')
        click(260, row(8))            # Summary Report
        time.sleep(1)
        shot('gui-run-summary.png')
    finally:
        gui.terminate()
        shop.terminate()


if __name__ == '__main__':
    main()
