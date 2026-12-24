# Chapter 1.3: set up a computer vision lab. Python with uv or venv, the pip packages, Google Colab with a GPU,
# checking the GPU, Jupyter, the first OpenCV program and its BGR gotcha, and images as NumPy arrays.
# Sources: docs.opencv.org (pip install tutorial, imread, cvtColor, imshow), docs.astral.sh/uv (installation),
# pytorch.org/get-started, docs.ultralytics.com/quickstart. Checked December 2026.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local

K = Kit()

# ---------------------------------------------------------------- programs that run on the page
K.code('envcheck', r'''
# Check your Python and NumPy, then measure how much memory one picture takes
import sys
import platform
import numpy as np

print("Python :", sys.version.split()[0])
print("System :", platform.system())
print("NumPy  :", np.__version__)

h = int(input("Picture height in pixels: "))
w = int(input("Picture width in pixels: "))

img = np.zeros((h, w, 3), dtype=np.uint8)     # a black colour picture
print("shape  :", img.shape)                   # (height, width, channels)
print("dtype  :", img.dtype)                   # one byte per number
print("bytes  :", img.nbytes)

as_float = img.astype(np.float32)              # what a network wants
print("as float32 bytes:", as_float.nbytes, "which is", as_float.nbytes // img.nbytes, "times more")
''', stdin='1080\n1920\n')

K.code('arrays', r'''
# A tiny colour picture as a NumPy array, in OpenCV's B, G, R order
import numpy as np

img = np.zeros((4, 6, 3), dtype=np.uint8)
img[:, :] = (200, 120, 40)          # every pixel: blue 200, green 120, red 40 (a blue sky)
img[2:, :] = (40, 160, 60)          # rows 2 and 3: green grass
img[0, 5] = (60, 220, 255)          # one yellow sun pixel at row 0, column 5

y, x = [int(v) for v in input("Row y and column x to read: ").split()]
print("shape:", img.shape)
print("pixel", (y, x), "as B, G, R:", img[y, x].tolist())

crop = img[1:3, 2:5]                # rows 1 and 2, columns 2, 3 and 4
print("crop shape:", crop.shape)

rgb = img[:, :, ::-1]               # reverse the channel axis: BGR becomes RGB
print("same pixel as R, G, B:", rgb[y, x].tolist())

chw = rgb.transpose(2, 0, 1)        # PyTorch wants channels first
print("PyTorch layout (C, H, W):", chw.shape)
''', stdin='0 5\n')

K.code('overflow', r'''
# uint8 wraps round. Compare three ways to brighten a row of pixels.
import numpy as np

row = np.array([0, 40, 80, 120, 160, 200, 230, 250], dtype=np.uint8)
add = int(input("Brighten by: "))

wrapped = row + np.uint8(add % 256)                      # plain NumPy: keeps (a + b) mod 256
safe = np.clip(row.astype(np.int16) + add, 0, 255).astype(np.uint8)

print("before :", row.tolist())
print("wrapped:", wrapped.tolist())
print("clipped:", safe.tolist())

# grey value of one B, G, R pixel, the way cv2.COLOR_BGR2GRAY weighs it
b, g, r = 30, 120, 230
print("grey   :", round(0.299 * r + 0.587 * g + 0.114 * b))
''', stdin='60\n')

# ---------------------------------------------------------------- lessons
K.lesson('labwhy', 'Your lab: what you install and why', f'''
<p>A cook needs a kitchen before the first recipe. In computer vision your kitchen is a small set of free tools on your own computer, or in a browser notebook that lends you a graphics card. This chapter builds that kitchen, step by step, and then runs your first real program that opens a photo, looks at its numbers and changes them.</p>
<p>Every chapter on this site has small programs that run right on the page. They use plain Python so they work anywhere. But real projects use real libraries, and those you install yourself. Here is the whole kit, and the one job each tool does.</p>
{table(['Tool', 'What it is', 'Its job in vision'], [
    ['Python', 'The programming language', 'Glue that holds every step together'],
    ['NumPy', 'Fast arrays of numbers', 'Holds the picture itself. An image is a NumPy array.'],
    ['OpenCV (<code>opencv-python</code>)', 'A huge library of classic vision functions', 'Read and write images and video, filters, edges, geometry, camera calibration'],
    ['Matplotlib', 'Plotting', 'Show pictures and charts inside a notebook'],
    ['PyTorch and torchvision', 'Deep learning on CPU or GPU', 'Train and run neural networks, ready made models and datasets'],
    ['Ultralytics', 'The YOLO family of detectors', 'Detect, segment and track objects in a few lines'],
    ['Jupyter or Google Colab', 'Notebooks', 'Run code in small cells and see each result at once']])}
<p>You do not need a powerful computer to start. Classic OpenCV work (everything in steps 1 to 3 of this subject) runs fast on any laptop made in the last ten years. Deep learning is where a GPU, a graphics card, helps. A GPU does thousands of small sums at the same time, which is exactly what a neural network needs. If you do not own one, Google Colab lends you one in the browser.</p>
<h3>Two ways to work</h3>
{table(['', 'Your own computer', 'Google Colab'], [
    ['Cost', 'Free software, your own machine', 'Free tier with limits, paid tiers for more'],
    ['GPU', 'Only if your computer has one', 'Choose a GPU runtime from a menu'],
    ['Files', 'Stay on your disk', 'Vanish when the session ends unless you save them to Google Drive'],
    ['Webcam windows', 'cv2.imshow opens a real window', 'No windows. Show pictures with Matplotlib instead.'],
    ['Best for', 'Webcam projects, long term work', 'Training models, trying things quickly']])}
{scene('it works on my laptop, but not on the server', '<p>A common first week story. A student builds a detector on a laptop and it runs perfectly. Then the same code is copied to a cloud server, or into a Docker container, and it crashes on the very first line, <code>import cv2</code>, with an error that mentions <code>libGL</code>. Nothing is wrong with the code. The server has no screen, so it has none of the window drawing libraries that the normal <code>opencv-python</code> package needs. The fix, written in both the OpenCV and the Ultralytics install guides, is to install the headless package, <code>opencv-python-headless</code>, which leaves out the window parts. The lesson is bigger than one error: the same code needs the right environment, so write down what you installed.</p>')}
{note('OpenCV comes as four pip packages: opencv-python, opencv-contrib-python, and the two headless versions of those. The OpenCV docs say to install exactly one of them in an environment. Two at once fight over the same cv2 folder.', 'warn')}
''', kw=['lab', 'setup', 'install', 'Python', 'NumPy', 'OpenCV', 'opencv-python', 'headless', 'Matplotlib', 'PyTorch', 'torchvision', 'Ultralytics', 'Jupyter', 'Colab', 'GPU', 'libGL'])

K.lesson('install', 'Install Python, a virtual environment and the libraries', f'''
<p>Python projects keep their libraries in a <b>virtual environment</b>, a private folder of packages for one project. Think of it as a separate lunch box for each day. If one project needs an old version of a library and another needs the new one, each box holds its own copy and they never mix. Always make one environment per project.</p>
<p>There are two good ways to make it. The classic way uses <code>venv</code>, which ships with Python. The newer way uses <b>uv</b>, a fast installer from Astral that can also download Python for you. Both end in the same place.</p>
{setup('Python and a project environment with uv (Windows, macOS or Linux)', [
    ('Install uv.', 'On macOS or Linux run <code>curl -LsSf https://astral.sh/uv/install.sh | sh</code>. On Windows, in PowerShell, run <code>powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"</code>. Close and reopen the terminal.'),
    ('Make a project folder.', '<code>mkdir cvlab</code> then <code>cd cvlab</code>.'),
    ('Make the environment.', '<code>uv venv --python 3.12</code>. uv downloads Python 3.12 if you do not have it and makes a folder called <code>.venv</code>.'),
    ('Turn it on.', 'macOS and Linux: <code>source .venv/bin/activate</code>. Windows: <code>.venv\\Scripts\\activate</code>. Your prompt now starts with (cvlab) or (.venv).'),
    ('Install the kit.', '<code>uv pip install numpy opencv-python matplotlib torch torchvision ultralytics jupyterlab</code>. It is a big download, mostly PyTorch.'),
    ('Check it.', 'Run the check script below. Every line should print a version and no error.')])}
{setup('The same with plain venv and pip', [
    ('Install Python.', 'Get Python 3.12 from python.org (on Windows tick Add python.exe to PATH). On macOS you can also use Homebrew, and on Ubuntu <code>sudo apt install python3 python3-venv</code>.'),
    ('Make and turn on the environment.', '<code>python3 -m venv .venv</code> then activate it as above. On Windows the command is <code>py -3.12 -m venv .venv</code>.'),
    ('Install.', '<code>python -m pip install --upgrade pip</code> then <code>pip install numpy opencv-python matplotlib torch torchvision ultralytics jupyterlab</code>.')])}
{local('check_setup.py: is everything installed?', """
import sys
import numpy as np
import cv2
import matplotlib
import torch
import torchvision

print("Python      ", sys.version.split()[0])
print("NumPy       ", np.__version__)
print("OpenCV      ", cv2.__version__)
print("Matplotlib  ", matplotlib.__version__)
print("PyTorch     ", torch.__version__)
print("torchvision ", torchvision.__version__)
print("CUDA GPU    ", torch.cuda.is_available())
if hasattr(torch.backends, "mps"):
    print("Apple GPU   ", torch.backends.mps.is_available())
""", why='Save it in your project folder and run <code>python check_setup.py</code> with the environment turned on.')}
<h3>Notes for each system</h3>
{table(['System', 'What to know'], [
    ['Windows', 'Use PowerShell or Windows Terminal. If activation is blocked, run <code>Set-ExecutionPolicy -Scope CurrentUser RemoteSigned</code> once. For an NVIDIA GPU, pick the CUDA command from the selector on pytorch.org, because the default pip wheel may be CPU only.'],
    ['macOS', 'Apple silicon Macs have no CUDA. PyTorch uses the Apple GPU through a backend called MPS, checked with <code>torch.backends.mps.is_available()</code>. cv2.imshow windows work, but call <code>cv2.waitKey</code> or the window stays blank.'],
    ['Linux', 'Install <code>python3-venv</code> first on Ubuntu or Debian. With an NVIDIA card, <code>nvidia-smi</code> must work before PyTorch can see the GPU. On a server with no screen, use <code>opencv-python-headless</code>.']])}
{note('The OpenCV install guide suggests a mainstream Python version, such as 3.10 to 3.12. PyTorch wheels follow the newest Python a little later. If pip says No matching distribution found, the usual cause is a Python that is too new for a library. Make a fresh environment with Python 3.12. (Checked December 2026.)', 'tip')}
{code('envcheck')}
''', kw=['virtual environment', 'venv', 'uv', 'pip install', 'opencv-python', 'numpy', 'torch', 'torchvision', 'ultralytics', 'jupyterlab', 'activate', 'Windows', 'macOS', 'Linux', 'MPS', 'check script'])

K.lesson('colab', 'Google Colab, Jupyter and checking the GPU', f'''
<p>A <b>notebook</b> is a page of small code cells. You run one cell, see its output right below it, then run the next. It is the normal way to explore pictures, because you can look at each step. There are two places to run one: Jupyter on your own computer, or Google Colab in the browser.</p>
{setup('Jupyter on your own computer', [
    ('Install it.', 'It is in the kit above (<code>jupyterlab</code>). Otherwise run <code>uv pip install jupyterlab</code>.'),
    ('Start it.', 'With the environment turned on, run <code>jupyter lab</code>. A browser tab opens.'),
    ('Make a notebook.', 'Click Python 3 under Notebook. Type <code>import cv2</code> in a cell and press Shift and Enter together.')])}
{setup('Google Colab with a GPU', [
    ('Open Colab.', 'Go to colab.research.google.com and sign in with a Google account. Click New notebook.'),
    ('Ask for a GPU.', 'Menu Runtime, then Change runtime type, then pick a GPU under Hardware accelerator, then Save. Which GPU you get on the free tier is not promised and can change.'),
    ('Check the GPU.', 'Run <code>!nvidia-smi</code> in a cell. The ! sends the line to the shell. It prints the card name, its memory and what is using it.'),
    ('Most libraries are already there.', 'NumPy, OpenCV, Matplotlib and PyTorch come preinstalled. Add the rest with <code>!pip install ultralytics</code>.'),
    ('Keep your files.', 'Everything is wiped when the session ends. Save to Google Drive with <code>from google.colab import drive</code> then <code>drive.mount("/content/drive")</code>.')])}
{local('gpu_check.py: can PyTorch see a GPU?', """
import torch

if torch.cuda.is_available():
    device = "cuda"
    print("GPU:", torch.cuda.get_device_name(0))
    free, total = torch.cuda.mem_get_info()
    print("memory free / total (GB):", round(free / 1e9, 1), "/", round(total / 1e9, 1))
elif torch.backends.mps.is_available():
    device = "mps"                      # Apple silicon
else:
    device = "cpu"
print("using", device)

x = torch.rand(3, 640, 640, device=device)   # one fake colour image, channels first
print(x.shape, x.device)
""", why='The same three way choice (cuda, mps or cpu) appears at the top of most training scripts.')}
{local('first_yolo.py: your first detector, in Colab or at home', """
from ultralytics import YOLO

model = YOLO("yolo26n.pt")                  # small model, downloaded the first time
results = model("https://ultralytics.com/images/bus.jpg")
for box in results[0].boxes:
    name = model.names[int(box.cls)]
    print(name, round(float(box.conf), 2), box.xyxy.tolist())
""", why='The model name is the one the Ultralytics quickstart uses in December 2026. Newer names come out often, so check docs.ultralytics.com.')}
<h3>What the GPU memory number means for you</h3>
<p>A network does not look at one picture at a time. It looks at a <b>batch</b>, a pile of pictures processed together. Each picture becomes float32 numbers, 4 bytes each, so a batch of 16 colour pictures at 640 × 640 takes 16 × 3 × 640 × 640 × 4 bytes, about 79 MB, before the network even starts. The layers inside need many times more. When a GPU runs out of memory, the first fix is a smaller batch.</p>
{fx('Memory of a batch', 'bytes = <i>B</i> × <i>C</i> × <i>H</i> × <i>W</i> × bytes per number', '<i>B</i> pictures, <i>C</i> channels, height <i>H</i>, width <i>W</i>. uint8 is 1 byte, float16 is 2, float32 is 4.', key=True)}
''', kw=['Colab', 'Google Colab', 'GPU runtime', 'nvidia-smi', 'torch.cuda.is_available', 'cuda', 'mps', 'Jupyter', 'notebook', 'Google Drive', 'batch', 'GPU memory', 'YOLO', 'ultralytics'])

K.lesson('firstcv', 'Your first OpenCV program and the BGR gotcha', f'''
<p>Time to open a real photo. Put any JPEG next to your script and call it <code>photo.jpg</code>. The program below reads it, prints its size, turns it grey, and shows it. Read the comments line by line. Every line here is one you will type a thousand times.</p>
{local('first_cv.py: read, inspect, convert and show a photo', """
import cv2
import matplotlib.pyplot as plt

img = cv2.imread("photo.jpg")            # a NumPy array in B, G, R order
if img is None:                          # imread does not raise an error
    raise SystemExit("could not read photo.jpg, check the path")

print(img.shape, img.dtype)              # for example (1080, 1920, 3) uint8
print("top left pixel B, G, R:", img[0, 0])

grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
cv2.imwrite("photo_grey.jpg", grey)

# Option 1: a real window (your own computer only)
cv2.imshow("photo", img)                 # imshow expects BGR, so colours look right
cv2.waitKey(0)                           # wait for a key, or the window never draws
cv2.destroyAllWindows()

# Option 2: inside a notebook or Colab
rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
plt.imshow(rgb)
plt.axis("off")
plt.show()
""", why='In Colab, delete option 1. cv2.imshow cannot open a window there. Colab offers <code>from google.colab.patches import cv2_imshow</code> as a stand in.')}
<h3>Gotcha 1: imread fails silently</h3>
<p>If the file name is wrong, <code>cv2.imread</code> does not stop with an error. It quietly returns <code>None</code>, and your program crashes a few lines later with a confusing message about NoneType. Always check for None straight after reading, as the program does.</p>
<h3>Gotcha 2: blue, green, red</h3>
<p>OpenCV was born when many cameras and Windows bitmaps stored pixels as blue, green, red. It kept that order. So <code>img[0, 0]</code> gives three numbers in the order B, G, R. Matplotlib, PIL and every PyTorch model expect R, G, B. Show an OpenCV image with Matplotlib without converting and an orange turns blue and faces look like aliens. Step through the animation to watch one pixel make the trip.</p>
{viz('geo-bgr')}
{steps('Why a face looks blue', [
    'A skin pixel in the file is R 220, G 170, B 140.',
    'cv2.imread stores it as [140, 170, 220], blue first.',
    'plt.imshow reads index 0 as red. So it shows R 140, G 170, B 220.',
    'Blue is now the largest number, so the skin looks blue grey. One call to cv2.cvtColor(img, cv2.COLOR_BGR2RGB) fixes it.'])}
{note('Grey conversion also depends on the order. COLOR_BGR2GRAY weighs the numbers as 0.114 B + 0.587 G + 0.299 R. Use COLOR_RGB2GRAY on a BGR array and red and blue get the weights of each other, so the grey picture comes out a little wrong without any warning.', 'warn')}
{table(['Function', 'What it does', 'Watch out'], [
    ['<code>cv2.imread(path)</code>', 'Reads a file into a uint8 array', 'Returns None on a bad path. Colour comes as BGR.'],
    ['<code>cv2.imread(path, cv2.IMREAD_GRAYSCALE)</code>', 'Reads straight into one channel', 'Shape is (H, W), no third axis'],
    ['<code>cv2.cvtColor(img, code)</code>', 'Converts colour spaces', 'Name the real source order, for example COLOR_BGR2RGB'],
    ['<code>cv2.imwrite(path, img)</code>', 'Saves an image, format from the file ending', 'Expects BGR, like everything in OpenCV'],
    ['<code>cv2.imshow(name, img)</code> and <code>cv2.waitKey(ms)</code>', 'Show a window', 'No windows in Colab or on a server'],
    ['<code>cv2.VideoCapture(0)</code>', 'Opens the first webcam', 'Call cap.read() in a loop and cap.release() at the end']])}
''', kw=['imread', 'imwrite', 'imshow', 'waitKey', 'cvtColor', 'COLOR_BGR2RGB', 'COLOR_BGR2GRAY', 'BGR', 'RGB', 'None', 'matplotlib', 'plt.imshow', 'cv2_imshow', 'VideoCapture', 'webcam'])

K.lesson('arrays', 'Images are NumPy arrays: shape, indexing and slicing', f'''
<p>When OpenCV reads a photo, you do not get a special picture object. You get a plain NumPy array, a grid of numbers. That is wonderful news, because everything you learn about NumPy works on images straight away.</p>
{fxs(
    fx('Shape of a colour image', 'img.shape = (<i>H</i>, <i>W</i>, 3)', 'Height (rows) first, then width (columns), then 3 channels. A 1920 × 1080 photo has shape (1080, 1920, 3).', key=True),
    fx('Reading one pixel', 'img[<i>y</i>, <i>x</i>] = [B, G, R]', 'Row <i>y</i> counts down from the top, column <i>x</i> counts right from the left. y comes first.', key=True),
    fx('Number of values', '<i>N</i> = <i>H</i> × <i>W</i> × <i>C</i>', 'With uint8 every value is one byte, so a Full HD photo is 1080 × 1920 × 3 = 6,220,800 bytes in memory.'))}
{viz('geo-array')}
<p>People who know school graphs expect (x, y), with x first. Images break that habit, because arrays are stored row by row. So a crop of the box with left edge 100, top edge 50, width 200 and height 80 is <code>img[50:130, 100:300]</code>. The rows (y) come first. Mixing these up is the most common bug in beginner code, and it does not crash. You just get the wrong piece of the picture.</p>
<h3>Slices are windows, not copies</h3>
<p>A slice such as <code>crop = img[50:130, 100:300]</code> does not copy any pixels. It is a <b>view</b>, a window into the same memory. Paint the crop black and the original photo gets a black box too. When you want a separate copy, write <code>img[50:130, 100:300].copy()</code>.</p>
<h3>From OpenCV to PyTorch</h3>
<p>OpenCV keeps the channel last, (H, W, C), called HWC. PyTorch models want the channel first and a batch axis in front, (B, C, H, W), and floats between 0 and 1 instead of whole numbers from 0 to 255. Four small moves get you there, and the program below shows each one.</p>
{steps('From cv2.imread to a PyTorch batch', [
    'Start: <code>img</code> of shape (480, 640, 3), uint8, BGR.',
    'Colour order: <code>rgb = img[:, :, ::-1]</code> (or cv2.cvtColor). Shape is unchanged.',
    'Channels first: <code>chw = rgb.transpose(2, 0, 1)</code> gives (3, 480, 640).',
    'Scale: divide by 255 to get floats in 0 to 1. A pixel value of 128 becomes about 0.502.',
    'Batch: <code>torch.from_numpy(chw.copy()).unsqueeze(0)</code> gives (1, 3, 480, 640). The copy is needed because the reversed view has negative strides, which PyTorch refuses.'])}
{code('arrays')}
{deep('strides: how a view knows where pixels are', '<p>A NumPy array is one long strip of bytes plus a little table called strides. For a (480, 640, 3) uint8 image the strides are (1920, 3, 1): moving one row down jumps 640 × 3 = 1,920 bytes, one column jumps 3 bytes, one channel jumps 1 byte. A slice only changes the start point and the table, which is why it costs nothing. <code>img[:, :, ::-1]</code> sets the channel stride to −1. transpose just reorders the table. This is also why some functions ask for a contiguous array: call <code>np.ascontiguousarray</code> to lay the bytes out in order again.</p>')}
''', kw=['NumPy array', 'shape', 'height', 'width', 'channels', 'indexing', 'img[y, x]', 'slicing', 'crop', 'view', 'copy', 'HWC', 'CHW', 'transpose', 'torch.from_numpy', 'strides', 'contiguous'])

K.lesson('uint8', 'Data types and the overflow gotcha', f'''
<p>Each number in a photo is a <b>uint8</b>: an unsigned whole number stored in 8 bits, so it can only be 0 to 255. That is enough shades for the eye and saves memory. But it hides a trap that every beginner falls into once.</p>
<p>Try to brighten a photo with <code>img + 60</code>. A pixel of 230 should become 290, but 290 does not fit in 8 bits. NumPy keeps only the remainder after dividing by 256, so it stores 290 − 256 = 34. The brightest parts of your photo, the sky and the white shirts, suddenly turn nearly black. It is exactly like a car odometer that rolls from 99999 back to 00000.</p>
{fxs(
    fx('NumPy uint8 arithmetic (wraps)', '<i>c</i> = (<i>a</i> + <i>b</i>) mod 256', '230 + 60 = 290 is stored as 34. 40 − 100 = −60 is stored as 196.', key=True),
    fx('OpenCV arithmetic (saturates)', '<i>c</i> = min(255, max(0, <i>a</i> + <i>b</i>))', 'cv2.add and cv2.subtract stop at the ends of the range. 230 + 60 gives 255.', key=True),
    fx('Scale to 0 to 1', '<i>x</i> = <i>v</i> ÷ 255', 'Networks want float32 values. 128 becomes about 0.502.'))}
{viz('geo-uint8')}
<h3>Three safe ways to do maths on pixels</h3>
{table(['Way', 'Code', 'When'], [
    ['OpenCV saturating maths', '<code>cv2.add(img, np.full_like(img, 60))</code>', 'Quick brightness changes and blending (cv2.addWeighted)'],
    ['Widen, clip, narrow', '<code>np.clip(img.astype(np.int16) + 60, 0, 255).astype(np.uint8)</code>', 'Any NumPy formula you write yourself'],
    ['Work in floats', '<code>f = img.astype(np.float32) / 255</code>, later <code>(f * 255).round().astype(np.uint8)</code>', 'Filters, gamma, anything going into a network']])}
{code('overflow')}
{note('Averages overflow too. (a + b) / 2 on two uint8 arrays adds first, and the sum can wrap before the division happens. Convert to a wider type before adding, or use cv2.addWeighted(a, 0.5, b, 0.5, 0).', 'warn')}
{table(['dtype', 'Range', 'Bytes', 'Where you meet it'], [
    ['uint8', '0 to 255', '1', 'Photos from imread, video frames'],
    ['uint16', '0 to 65,535', '2', 'Depth cameras, medical and raw sensor images'],
    ['float32', 'About ±3.4 × 10<sup>38</sup>', '4', 'Network inputs after scaling, most maths'],
    ['float16', 'About ±65,504', '2', 'Fast GPU inference and training']])}
{ladder(
    '<p>A photo is a big table of numbers. Each number is a shade from 0 (black) to 255 (white), and colour photos have three numbers per dot. OpenCV gives the three as blue, green, red, so you swap them before showing the photo elsewhere. Adding too much makes a number roll over like an odometer, so use the safe add.</p>',
    '<p>An image is a NumPy array of shape (H, W, 3) and dtype uint8, indexed img[y, x]. Slices are views. Convert BGR to RGB with cv2.cvtColor before Matplotlib or a model. uint8 maths wraps modulo 256, cv2.add saturates. Networks want float32 in (B, C, H, W), scaled by 1 ÷ 255 and often normalised by the ImageNet mean and standard deviation.</p>',
    '<p>Views share memory through strides, so in place edits leak into the original and negative strides block torch.from_numpy. A virtual environment pins the versions of NumPy, OpenCV and PyTorch, and pip wheels must match the Python version and, for PyTorch, the CUDA version. GPU memory is the limit on batch size, and float16 halves the cost of activations.</p>',
    '<p>Real pipelines push decoding and colour conversion onto the GPU (for example NVIDIA DALI or torchvision.io decoders) because CPU JPEG decoding becomes the bottleneck at hundreds of images per second. Reproducible research pins exact package versions in a lock file (uv lock), records the CUDA and driver versions, and fixes random seeds, since the same code can give different numbers on different GPUs.</p>')}
''', kw=['uint8', 'overflow', 'wrap around', 'modulo 256', 'saturate', 'cv2.add', 'np.clip', 'astype', 'float32', 'float16', 'uint16', 'normalise', 'addWeighted', 'dtype'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'cv2.imread("photo.jpg") returns the pixels in which channel order?', ['R, G, B', 'B, G, R', 'G, R, B', 'Grey only'], 1,
       'OpenCV kept an old convention.', 'OpenCV stores colour as blue, green, red. Convert with cv2.cvtColor(img, cv2.COLOR_BGR2RGB) before Matplotlib or a PyTorch model.')
K.quiz('e', 'A colour photo read by OpenCV has shape (720, 1280, 3). How wide is it?', ['720 pixels', '1280 pixels', '3 pixels', '2160 pixels'], 1,
       'Height comes first.', 'The shape is (height, width, channels), so the width is 1280 and the height is 720.')
K.quiz('e', 'What does cv2.imread return when the file name is wrong?', ['An error message', 'None', 'A black image', 'An empty list'], 1,
       'It fails quietly.', 'imread returns None and raises nothing, so always check the result before using it.')
K.quiz('e', 'Why make a virtual environment for each project?', ['It makes Python faster', 'Each project keeps its own library versions, so projects cannot break each other', 'It is needed for the GPU', 'It saves disk space'], 1,
       'Think of one lunch box per day.', 'An environment is a private folder of packages. Versions in one project never clash with another.')
K.quiz('m', 'In NumPy, a uint8 pixel of 250 plus a uint8 of 10 gives', ['260', '255', '4', 'An error'], 2,
       'uint8 keeps the remainder after dividing by 256.', '250 + 10 = 260 and 260 − 256 = 4. cv2.add would give 255.')
K.quiz('m', 'Which line crops a box whose top left corner is x = 100, y = 50, width 200 and height 80?', ['img[100:300, 50:130]', 'img[50:130, 100:300]', 'img[50:80, 100:200]', 'img[100:200, 50:80]'], 1,
       'Rows (y) first, and the end is start plus size.', 'Rows 50 to 130 and columns 100 to 300. Swapping them gives a wrong crop without any error.')
K.quiz('m', 'You run cv2.imshow in Google Colab. What happens?', ['A window opens', 'It cannot open a window there, so you use Matplotlib or cv2_imshow', 'It saves a file', 'It shows the picture in grey'], 1,
       'Colab runs on a server with no screen.', 'Server side code has no desktop to draw windows on. Show images with Matplotlib after BGR to RGB conversion.')
K.quiz('m', 'You paint a crop made with crop = img[0:50, 0:50] black. What happens to img?', ['Nothing', 'Its top left corner turns black too, because the slice is a view of the same memory', 'It is deleted', 'It turns grey'], 1,
       'Slices do not copy.', 'Basic slicing returns a view. Use .copy() when you want an independent crop.')
K.quiz('h', 'A server crashes on import cv2 with an error about libGL. The best fix is', ['Reinstall Python', 'Install opencv-python-headless instead of opencv-python', 'Buy a GPU', 'Use float32'], 1,
       'The server has no screen.', 'The headless package leaves out the window libraries. Install only one OpenCV package per environment.')
K.quiz('h', 'An OpenCV image of shape (480, 640, 3) must go into a PyTorch model. Which shape does the model expect?', ['(480, 640, 3)', '(1, 3, 480, 640)', '(3, 640, 480)', '(640, 480, 3, 1)'], 1,
       'Batch first, then channels.', 'PyTorch uses (B, C, H, W). transpose(2, 0, 1) moves the channels first and unsqueeze(0) adds the batch axis.')
K.quiz('x', 'Why does torch.from_numpy(img[:, :, ::-1]) fail while torch.from_numpy(img[:, :, ::-1].copy()) works?', ['The reversed view has a negative stride, which PyTorch tensors do not support', 'PyTorch cannot read uint8', 'The copy changes the colours', 'from_numpy needs float32'], 0,
       'What does ::-1 do to the strides?', 'Reversing an axis sets its stride to a negative number. .copy() lays the bytes out in normal order again.')
K.quiz('x', 'You average two uint8 photos with (a + b) / 2 and see dark speckles in bright areas. Why?', ['JPEG noise', 'a + b wrapped round modulo 256 before the division', 'Division by 2 is not allowed', 'The photos have different shapes'], 1,
       'Which operation happens first?', 'Two bright values such as 200 + 180 = 380 wrap to 124 before halving. Convert to a wider type first or use cv2.addWeighted.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'How many bytes does a 1920 × 1080 colour photo take in memory as uint8?', '6220800', 'H × W × 3 values, 1 byte each.',
       ['Shape is (1080, 1920, 3).', '1080 × 1920 = 2,073,600 pixels.', eq('2,073,600 × 3 = 6,220,800 bytes'), 'About 6.2 MB, even if the JPEG file on disk is only a few hundred KB.'], check=1080 * 1920 * 3)
K.calc('e', 'The same photo is converted to float32. How many bytes now?', '24883200', 'float32 uses 4 bytes per value.',
       ['Values: 6,220,800.', 'Bytes per value: 4.', eq('6,220,800 × 4 = 24,883,200 bytes'), 'Four times more. This is why pipelines convert to float as late as possible.'], check=1080 * 1920 * 3 * 4)
K.calc('e', 'In NumPy uint8, what is 200 + 100?', '44', 'Keep the remainder after dividing by 256.',
       ['True sum: 300.', '300 is more than 255, so subtract 256.', eq('300 − 256 = 44')], check=(200 + 100) % 256)
K.calc('e', 'With cv2.add, what is 200 + 100 for uint8 pixels?', '255', 'cv2.add saturates.',
       ['True sum: 300.', 'The largest uint8 value is 255.', eq('min(255, 300) = 255'), 'Bright pixels stay white instead of turning dark.'], check=255)
K.calc('m', 'In NumPy uint8, what is 50 − 100?', '206', 'A negative result wraps round by adding 256.',
       ['True result: −50.', 'Wrap: add 256.', eq('−50 + 256 = 206'), 'A dark pixel becomes bright. cv2.subtract would give 0.'], check=(50 - 100) % 256)
K.calc('m', 'A pixel read by OpenCV is [30, 120, 230]. What is its grey value with COLOR_BGR2GRAY (0.299 R + 0.587 G + 0.114 B)? Round to the nearest whole number.', '143', 'The array is B, G, R, so R = 230.',
       ['B = 30, G = 120, R = 230.', '0.299 × 230 + 0.587 × 120 + 0.114 × 30 = 68.77 + 70.44 + 3.42.', eq('= 142.63, which rounds to 143'), 'With the order mixed up (R read as 30) you would get 0.299 × 30 + 0.587 × 120 + 0.114 × 230 ≈ 105, a very different grey.'], check=round(0.299 * 230 + 0.587 * 120 + 0.114 * 30))
K.calc('m', 'How many pixels are in the crop img[100:300, 50:250]?', '40000', 'Rows 100 to 300 and columns 50 to 250.',
       ['Rows: 300 − 100 = 200.', 'Columns: 250 − 50 = 200.', eq('200 × 200 = 40,000 pixels')], check=40000)
K.calc('m', 'A batch of 16 colour images at 640 × 640 is stored as float32. How many megabytes is that (1 MB = 10<sup>6</sup> bytes)? Give one decimal.', '78.6', 'B × C × H × W × 4.',
       ['Values: 16 × 3 × 640 × 640 = 19,660,800.', 'Bytes: × 4 = 78,643,200.', eq('78,643,200 ÷ 10<sup>6</sup> ≈ 78.6 MB'), 'That is only the input. The activations inside the network take far more.'], check=78.6, tol=0.06)
K.calc('m', 'A pixel value of 128 is scaled by 1 ÷ 255. What float do you get? Give three decimals.', '0.502', 'Divide by 255.',
       ['x = 128 ÷ 255.', eq('x ≈ 0.50196'), 'Rounded: 0.502.'], check=0.502, tol=0.0006)
K.calc('h', 'After scaling, a red value is 0.502. torchvision models normalise red with mean 0.485 and standard deviation 0.229. What is the normalised value? Give three decimals.', '0.074', '(x − mean) ÷ std.',
       ['x − mean = 0.502 − 0.485 = 0.017.', 'Divide by 0.229.', eq('0.017 ÷ 0.229 ≈ 0.074'), 'Values near the dataset average end up near 0, which helps training.'], check=0.017 / 0.229, tol=0.0006)
K.calc('h', 'What are the strides in bytes of a contiguous uint8 image of shape (480, 640, 3)? Give the row stride.', '1920', 'One row holds 640 pixels of 3 bytes.',
       ['Channel stride: 1 byte.', 'Column stride: 3 bytes.', eq('Row stride: 640 × 3 = 1,920 bytes'), 'NumPy reports the strides as (1920, 3, 1).'], check=1920)
K.calc('x', 'A webcam gives 30 frames a second at 1280 × 720 in colour. How many megabytes of uint8 pixels per second must your loop handle (1 MB = 10<sup>6</sup> bytes)? Give one decimal.', '82.9', 'Frame bytes times frames per second.',
       ['Frame: 720 × 1280 × 3 = 2,764,800 bytes.', 'Per second: × 30 = 82,944,000 bytes.', eq('≈ 82.9 MB per second'), 'Any step slower than 33 milliseconds per frame makes the video lag, which is why heavy models need a GPU.'], check=82.9, tol=0.06)

# ---------------------------------------------------------------- assignments
K.assign('bgr2rgb', 'e', 'Swap BGR to RGB and make it grey',
         '<p>A picture is a list of rows, and each pixel is a list <code>[b, g, r]</code> as OpenCV gives it. Write <code>to_rgb(img)</code> that returns the same picture with every pixel as <code>[r, g, b]</code>, and <code>to_grey(img)</code> that returns rows of grey values round(0.299 r + 0.587 g + 0.114 b).</p>',
         '''
def to_rgb(img):
    # your code here
    pass


def to_grey(img):
    # your code here
    pass
''', [('to_rgb([[[1, 2, 3], [4, 5, 6]]])', [[[3, 2, 1], [6, 5, 4]]]),
      ('to_grey([[[0, 0, 255], [255, 0, 0]]])', [[76, 29]]),
      ('to_grey([[[30, 120, 230]]])', [[143]]),
      ('to_rgb([])', [])],
         '''
def to_rgb(img):
    return [[[p[2], p[1], p[0]] for p in row] for row in img]


def to_grey(img):
    return [[round(0.299 * p[2] + 0.587 * p[1] + 0.114 * p[0]) for p in row] for row in img]
''', 'Index 0 is blue and index 2 is red. Reverse each pixel.',
         '<p>The second test shows the gotcha in numbers: pure red [0, 0, 255] gives 76 and pure blue gives 29. Use the wrong order and those two swap without any warning.</p>')
K.assign('safeadd', 'e', 'Wrap or saturate',
         '<p>Write <code>add_wrap(a, b)</code> that adds two uint8 values the way NumPy does, and <code>add_sat(a, b)</code> that adds them the way cv2.add does. <code>b</code> may be negative.</p>',
         '''
def add_wrap(a, b):
    # your code here
    pass


def add_sat(a, b):
    # your code here
    pass
''', [('add_wrap(250, 10)', 4), ('add_wrap(40, -100)', 196), ('add_sat(250, 10)', 255), ('add_sat(40, -100)', 0), ('add_sat(100, 50)', 150)],
         '''
def add_wrap(a, b):
    return (a + b) % 256


def add_sat(a, b):
    return min(255, max(0, a + b))
''', 'The modulo operator % handles negative numbers the right way in Python.',
         '<p>Python\'s % always returns a value from 0 to 255 here, even for −60, which matches how a uint8 wraps.</p>')
K.assign('cropbox', 'm', 'Crop with x, y, width and height',
         '<p>Detectors give boxes as (x, y, w, h). Write <code>crop(img, x, y, w, h)</code> for a picture stored as a list of rows. Return the rows y to y + h and the columns x to x + w, the same as <code>img[y:y + h, x:x + w]</code>. Also write <code>shape(img)</code> that returns (height, width).</p>',
         '''
def crop(img, x, y, w, h):
    # your code here
    pass


def shape(img):
    # your code here
    pass
''', [('crop([[1, 2, 3], [4, 5, 6], [7, 8, 9]], 1, 0, 2, 2)', [[2, 3], [5, 6]]),
      ('shape(crop([[0] * 10 for _ in range(6)], 2, 1, 5, 3))', (3, 5)),
      ('shape([[0, 0, 0, 0]])', (1, 4))],
         '''
def crop(img, x, y, w, h):
    return [row[x:x + w] for row in img[y:y + h]]


def shape(img):
    return (len(img), len(img[0]) if img else 0)
''', 'Slice the rows with y first, then slice each row with x.',
         '<p>The order trap again: the box is written x first, but the array is cut y first. Getting this right once in a helper saves many silent bugs.</p>')
K.assign('tochw', 'h', 'From HWC to CHW',
         '<p>Write <code>hwc_to_chw(img)</code>. The input is a list of H rows, each of W pixels, each pixel a list of C numbers. Return a list of C planes, each a list of H rows of W numbers, so that <code>out[c][y][x] == img[y][x][c]</code>.</p>',
         '''
def hwc_to_chw(img):
    # your code here
    pass
''', [('hwc_to_chw([[[1, 2], [3, 4]]])', [[[1, 3]], [[2, 4]]]),
      ('hwc_to_chw([[[1, 2, 3]], [[4, 5, 6]]])', [[[1], [4]], [[2], [5]], [[3], [6]]]),
      ('len(hwc_to_chw([[[0, 0, 0]] * 4] * 2))', 3)],
         '''
def hwc_to_chw(img):
    C = len(img[0][0])
    return [[[px[c] for px in row] for row in img] for c in range(C)]
''', 'Loop over channels on the outside, then rows, then pixels.',
         '<p>This is what <code>transpose(2, 0, 1)</code> does in NumPy and <code>permute(2, 0, 1)</code> in PyTorch, without moving any bytes until you ask for a contiguous copy.</p>')

# ---------------------------------------------------------------- summary
K.must('The kit', 'Python, NumPy, OpenCV (one package only, headless on servers), Matplotlib, PyTorch and torchvision, Ultralytics, Jupyter or Colab. One virtual environment per project, made with uv or venv.')
K.must('GPU check', 'nvidia-smi shows the card. torch.cuda.is_available() for NVIDIA, torch.backends.mps.is_available() on Apple silicon. In Colab pick a GPU under Runtime, Change runtime type.')
K.must('First program', 'cv2.imread returns None on a bad path, gives uint8 BGR. cvtColor(img, COLOR_BGR2RGB) before Matplotlib. imshow needs waitKey and does not work in Colab.')
K.must('Arrays', 'shape (H, W, 3), index img[y, x], crop img[y:y + h, x:x + w]. Slices are views, use .copy(). PyTorch wants (B, C, H, W) float32.')
K.must('Overflow', 'NumPy uint8 wraps modulo 256 (250 + 10 = 4). cv2.add saturates (255). Widen with astype(np.int16) or float32, clip, then convert back.')
K.must('Memory', 'bytes = B × C × H × W × bytes per value. A Full HD uint8 photo is 6,220,800 bytes, four times that as float32.')

T = K.topic(
    slug='computer-vision-lab', topic='cv-lab', step=(1, 'Seeing like a machine', 'cv-foundations', 'What vision is, why it is hard for machines, and the first hand made features.', 'Start here'),
    title='Set up your computer vision lab', short='Your vision lab', badge='1.3', minutes=45, added='2026-12-24',
    lead='Install Python, NumPy, OpenCV, PyTorch and Ultralytics in a clean environment, borrow a free GPU in Google Colab, run your first OpenCV program, and learn the three traps every beginner meets: BGR colour order, row first indexing and uint8 overflow.',
    desc='Virtual environments with uv or venv, pip packages, Windows, macOS and Linux notes, Jupyter and Google Colab with a GPU runtime, nvidia-smi and torch.cuda.is_available, imread and cvtColor, BGR versus RGB, images as NumPy arrays, views and copies, HWC and CHW, uint8 overflow and safe arithmetic.',
    summary='Install the vision kit, check the GPU, read and show a photo with OpenCV, index NumPy images and avoid BGR and overflow bugs.',
    keywords=['setup', 'install', 'uv', 'venv', 'pip', 'OpenCV', 'NumPy', 'PyTorch', 'Ultralytics', 'Colab', 'GPU', 'nvidia-smi', 'imread', 'BGR', 'uint8', 'overflow'],
    recap='<p>A working lab is one environment per project with NumPy, OpenCV, Matplotlib, PyTorch and Ultralytics, plus Colab when you need a GPU. Images arrive as uint8 NumPy arrays of shape (H, W, 3) in BGR order. Index rows first, convert to RGB before other libraries, and widen the type before doing maths so values do not wrap round.</p>')
