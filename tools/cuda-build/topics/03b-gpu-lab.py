# Chapter 2.1: Set up your GPU lab. Added in the December 2026 gap round, because no chapter showed a learner how to
# get a GPU, install the tools or read what they print. Facts checked on 24 December 2026 against:
#   CUDA Toolkit release notes (13.4 Update 2 page, driver table and minor version compatibility: 13.x needs driver
#   580 or newer, 12.x needs 525 or newer), CUDA 13.0 release notes (offline compilation for Maxwell, Pascal and Volta
#   removed, Windows display driver no longer bundled), NVIDIA blog "CUDA Toolkit 12.8 delivers NVIDIA Blackwell
#   support", CUDA GPUs compute capability list (T4 7.5, A100 8.0, H100 9.0, B200 10.0, RTX 5090 12.0),
#   CUDA on WSL user guide, NVIDIA Container Toolkit install guide, developer.nvidia.com/ERR_NVGPUCTRPERM,
#   Numba 0.64 docs (built-in CUDA target deprecated, pip install numba-cuda) and the numba-cuda install page.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local
from cudakit import cu, sh, nb, flow

K = Kit()

QUERY = r'''
#include <cstdio>
#include <cuda_runtime.h>

// A small deviceQuery: print what the runtime knows about every GPU it can see
int main() {
    int count = 0;
    cudaError_t e = cudaGetDeviceCount(&count);
    if (e != cudaSuccess) {
        printf("No usable GPU: %s\n", cudaGetErrorString(e));
        return 1;
    }
    int drv = 0, rt = 0;
    cudaDriverGetVersion(&drv);
    cudaRuntimeGetVersion(&rt);
    printf("Driver supports CUDA %d.%d, program built with runtime %d.%d\n",
           drv / 1000, (drv % 1000) / 10, rt / 1000, (rt % 1000) / 10);
    for (int d = 0; d < count; ++d) {
        cudaDeviceProp p;
        cudaGetDeviceProperties(&p, d);
        printf("GPU %d: %s\n", d, p.name);
        printf("  compute capability %d.%d  (compile with -arch=sm_%d%d)\n", p.major, p.minor, p.major, p.minor);
        printf("  SMs %d, warp size %d, max threads per block %d\n", p.multiProcessorCount, p.warpSize, p.maxThreadsPerBlock);
        printf("  global memory %.1f GiB, L2 %d KiB, shared per block %zu KiB\n",
               p.totalGlobalMem / 1073741824.0, p.l2CacheSize / 1024, p.sharedMemPerBlock / 1024);
    }
    return 0;
}
'''

HELLO = r'''
#include <cstdio>

__global__ void hello() {
    printf("block %d thread %d says hi\n", blockIdx.x, threadIdx.x);
}

int main() {
    hello<<<2, 4>>>();
    cudaError_t e = cudaDeviceSynchronize();
    printf("status: %s\n", cudaGetErrorString(e));
    return 0;
}
'''

K.code('compat', r'''
# Will this toolkit run on my driver? The rule from NVIDIA's release notes (checked December 2026):
# minor version compatibility lets any 13.x toolkit run on driver 580 or newer, and any 12.x toolkit on 525 or newer.
# (Some features of a newer minor release can still need the newer driver of that release.)
MIN = {12: 525, 13: 580}
driver = float(input("Driver version from nvidia-smi (for example 550.54) ") or 550.54)
toolkit = input("Toolkit version you want (for example 13.0) ") or "13.0"
major = int(toolkit.split(".")[0])
need = MIN.get(major)
print("driver", driver, "toolkit", toolkit)
if need is None:
    print("this page only knows the 12.x and 13.x rules")
elif driver >= need:
    print("OK: a", major, "x toolkit needs driver", need, "or newer")
else:
    print("TOO OLD: a", major, "x toolkit needs driver", need, "or newer, so update the driver first")
''', stdin='550.54\n13.0\n')

K.code('arch', r'''
# Which -arch flag do I pass to nvcc, and which toolkits can still build for this GPU?
# Compute capabilities from NVIDIA's CUDA GPUs page. CUDA 13.0 removed offline compilation for
# Maxwell (5.x), Pascal (6.x) and Volta (7.0), so those GPUs need a 12.x toolkit.
GPUS = {"T4": 7.5, "V100": 7.0, "A100": 8.0, "RTX 3090": 8.6, "RTX 4090": 8.9, "L4": 8.9,
        "H100": 9.0, "B200": 10.0, "RTX 5090": 12.0}
name = input("GPU name ") or "T4"
cc = GPUS.get(name)
if cc is None:
    print("not in this small table, run deviceQuery to read it")
else:
    flag = "sm_" + str(cc).replace(".", "")
    print(name, "has compute capability", cc, "so use -arch=" + flag)
    if cc < 7.5:
        print("CUDA 13 cannot build for it, install a CUDA 12.x toolkit")
    else:
        print("both CUDA 12.x and 13.x can build for it")
''', stdin='T4\n')

K.code('fit', r'''
# Will my arrays fit in the GPU memory? A Colab T4 has 16 GB on the box, about 15 GiB usable.
n = int(input("Elements per array ") or 200_000_000)
arrays = int(input("How many float32 arrays ") or 3)
gpu_gib = float(input("GPU memory in GiB ") or 15.0)
need = n * 4 * arrays / 2**30
print(f"need {need:.2f} GiB of {gpu_gib} GiB")
print("fits" if need < 0.9 * gpu_gib else "too big: process it in chunks or use a bigger GPU")
''', stdin='200000000\n3\n15\n')

K.lesson('ways', 'Three ways to get a GPU, and one way without', f'''
<h3>Learning to weave without a loom of your own</h3>
<p>Somebody wants to learn how to weave. A large loom costs as much as a used car and needs a room of its own. Nobody buys one on the first day. In the community centre there is one on which you may sit for three hours on Wednesdays, free of charge. At home you can begin with a frame made of cardboard and a bit of wool. On it you learn over and under, it is slow, and the pattern is right all the same. Whoever stays with it buys a small one second-hand after a year. And if one day a carpet of four metres is to be made, you rent a workshop for a week.</p>
<p>With graphics cards you have precisely these four possibilities, and most people who are good at it today began in the community centre or with cardboard.</p>
{table(['Where', 'What you need', 'Cost', 'Good for'], [
    ['Google Colab', 'a Google account and a browser', 'free tier, with limits on hours', 'every chapter of this course, a T4 GPU'],
    ['Your own PC', 'an NVIDIA graphics card, Linux, Windows or WSL2', 'the card you already own', 'long runs, profilers, games and study'],
    ['A cloud machine', 'an account with a cloud provider', 'paid by the hour', 'big GPUs such as A100, H100 or B200'],
    ['No GPU at all', 'Python, or a browser', 'free', 'learning the ideas, reading PTX']])}
<p>The first row is enough for the entire course. Google Colab lends you a T4, a proper card from a data centre, in the browser, without your having to install anything. The last row isn&rsquo;t an emergency solution either. You can learn nearly all the ideas without a card, and in the last lesson but one of this chapter it is shown how.</p>
{flow(('GPU', 'the hardware, with a compute capability such as 7.5'), ('Driver', 'nvidia-smi shows its version'), ('Toolkit', 'nvcc --version shows it'), ('Your program', 'built for the right sm_XY'))}
<p>These four boxes are the whole chapter in one line. The card is the loom. The driver is the program through which your computer talks to the card. Without it the loom is standing in the room and nobody has the key. The toolkit is the tool with which your text becomes a program for the card. In it are the translator, called <code>nvcc</code>, a few libraries and measuring instruments. And at the end there is your program. If something doesn&rsquo;t work, it is nearly always at one of the three arrows.</p>
{scene('a learner\'s first evening', '<p>Priya has a laptop with no NVIDIA card and an exam in a month. She opens Colab, switches the runtime to a T4 GPU, types <code>!nvidia-smi</code>, and sees a real data centre GPU listed under her name in less than a minute. That evening she compiles her first kernel without installing anything. Later she adds a cheap second hand card to her desktop to run the profiler for longer. Most people learn CUDA this way: borrow first, buy later.</p>')}
<h3>What happens to your text</h3>
{viz('buildpath')}
<p>You write a file with the ending <code>.cu</code>. In it there are two sorts of text in a jumble, one part for the CPU and one for the card. <code>nvcc</code> separates them. The part for the CPU is translated as usual. The part for the card goes through two stages. First it becomes PTX, a sort of general instruction that doesn&rsquo;t yet belong to any particular card. Then this becomes SASS, the real machine language of one family of cards.</p>
<p>It is like a sewing pattern. PTX is the pattern in all sizes. SASS is the cut-out cloth in size 40. Whoever has size 40 can start sewing at once. Whoever has a different one needs the pattern, and cuts it out themselves.</p>
<p>So choose in the animation which of the two you put in the parcel. With SASS for the T4 it runs straight away on the T4. If you put in only SASS for the H100 and try to run it on a T4, you will see the message that every beginner meets some time: &ldquo;no kernel image is available&rdquo;. There is cloth in the parcel, but in the wrong size, and no pattern. If the pattern is in it as well, the driver cuts it to size on the first start. That takes a moment, and after that it is there.</p>
''', kw=['Colab', 'driver', 'toolkit', 'nvcc', 'PTX', 'SASS', 'compute capability'])

K.lesson('colab', 'Google Colab with a T4, step by step', f'''
<h3>The workbench in the community centre</h3>
<p>In the community workshop there is a workbench that you can use. The tools are lying on it, you sit down and begin. In the evening everything is cleared away. Whoever has left a half-finished stool on it won&rsquo;t find it again the next morning. Everybody knows that, and everybody takes their stool home. Well, everybody from the second time on.</p>
<p>Colab is this workbench. You open a page in the browser, choose a graphics card and can calculate. After some hours, or if you do nothing for a while, it is taken away from you and cleared up. How long you may use it changes from time to time. For the exercises in this course it has always been enough.</p>
{setup('a GPU notebook in Colab', [
    ('Open', 'colab.research.google.com and sign in. Choose New notebook.'),
    ('Runtime', 'Runtime menu, Change runtime type, Hardware accelerator: T4 GPU, Save.'),
    ('Check', 'In a code cell type <code>!nvidia-smi</code> and press Shift and Enter. You should see Tesla T4.'),
    ('Compiler', 'Type <code>!nvcc --version</code>. Colab images ship with a CUDA toolkit, and the last line names its release.'),
    ('Write', 'Start a cell with <code>%%writefile hello.cu</code> and paste a CUDA program under it. Running the cell saves the file.'),
    ('Build and run', '<code>!nvcc -arch=sm_75 hello.cu -o hello</code> then <code>!./hello</code>.'),
    ('Python', 'For the Python notebooks of this course, <code>!pip install numba-cuda</code> once per session if the import fails.')])}
<p>Go through these seven steps today and not next week. In ten minutes you will have the first program on a real card, and everything that follows will be easier, because you can try it out.</p>
<p>The most important step is the third. <code>!nvidia-smi</code> asks the card whether it is there. If a table with &ldquo;Tesla T4&rdquo; appears, everything is all right. If it says that the command wasn&rsquo;t found, you have forgotten step two and are working on a computer without a card.</p>
{sh('In a Colab cell (the ! sends the line to the shell)', """!nvidia-smi
!nvcc --version
!nvcc -arch=sm_75 hello.cu -o hello
!./hello""", out="""block 0 thread 0 says hi
block 0 thread 1 says hi
block 0 thread 2 says hi
block 0 thread 3 says hi
block 1 thread 0 says hi
block 1 thread 1 says hi
block 1 thread 2 says hi
block 1 thread 3 says hi
status: no error""", cap='What ./hello prints (block order can change from run to run)')}
<p>The exclamation mark at the beginning means: this line isn&rsquo;t Python, please pass it on to the system. In the output eight lines say hi. Look at the order. Here block 0 comes before block 1. With you it may be the other way round, and the next time different again. Nobody has arranged who comes first. You will get to know the reason in chapter 2.3, but keep it in the back of your mind now: with a graphics card, order is never a gift. If you need it, you have to ask for it.</p>
{cu('hello.cu', HELLO, {3: '__global__ marks a kernel: it runs on the GPU and is called from the CPU.', 4: 'printf works inside kernels. The text is sent back when the GPU finishes.', 8: '2 blocks of 4 threads: 8 lines of output.', 9: 'The launch returns at once. The sync waits for the GPU and returns the first error.'})}
<p>This is the program. Read the notes next to it. <code>__global__</code> in front of a function says that it is to run on the card and is called from the CPU. Such a function is called a kernel. The three angle brackets in the call are the order: 2 blocks with 4 workers each, so 8 in all, and that is why there are 8 lines. After the call the CPU doesn&rsquo;t wait but goes on at once. Only the last line waits until the card has finished, and asks at the same time whether there was an error.</p>
<h3>The small word that decides everything</h3>
<p><code>-arch=sm_75</code> is the size of the cloth. 7.5 is the T4. If you leave it out, <code>nvcc</code> takes a size of its own choice, and with a new version that can be one that is too large for the T4. Then you get &ldquo;no kernel image is available for execution on the device&rdquo;, and you will look for the mistake in your program although it is in the order. So always write it. On your own computer you can write <code>-arch=native</code>, and then it measures for itself.</p>
{viz('smiread')}
<p>In the animation of this lesson you see the table of <code>nvidia-smi</code> field by field. Change a few of the numbers. In the next lesson we will read it together.</p>
{note('Colab disks are wiped when the session ends. Save .cu files to Google Drive (Files panel, Mount Drive) or download them before you leave.', 'warn')}
''', kw=['Colab', 'T4', 'runtime type', 'nvidia-smi', '%%writefile', '!nvcc', 'sm_75', 'no kernel image'])

K.lesson('smi', 'Reading nvidia-smi and nvcc --version', f'''
<h3>The interpreter with the old dictionary</h3>
<p>You receive a letter in a foreign language and have an interpreter who reads it to you. His dictionary is from the year 2020. If the letter was written in 2018, everything is fine, since old words are in every new dictionary. If it was written in 2026 with words that didn&rsquo;t exist in 2020, he shakes his head and gives you the letter back.</p>
<p>The driver is the interpreter. The toolkit is the person who writes the letter. The rule is: the interpreter must not be older than the letter. Most of the trouble in installing comes from this, and with two commands you can see it in ten seconds.</p>
{sh('Two commands to read first', """nvidia-smi
nvcc --version""", out="""+-----------------------------------------------------------------------------+
| NVIDIA-SMI 550.54.15    Driver Version: 550.54.15    CUDA Version: 12.4     |
|-------------------------------+----------------------+----------------------+
| GPU  Name        Persistence-M| Bus-Id        Disp.A | Volatile Uncorr. ECC |
| Fan  Temp  Perf  Pwr:Usage/Cap|         Memory-Usage | GPU-Util  Compute M. |
|   0  Tesla T4            Off  | 00000000:00:04.0 Off |                    0 |
| N/A   44C    P8     9W /  70W |      0MiB / 15360MiB |      0%      Default |
+-------------------------------+----------------------+----------------------+
nvcc: NVIDIA (R) Cuda compiler driver
Cuda compilation tools, release 12.4, V12.4.131""", cap='An example. Your versions and numbers will differ')}
<p>In the first line of the table there are two numbers. The driver has version 550.54, and next to it it says &ldquo;CUDA Version: 12.4&rdquo;. Nearly everybody reads this wrongly the first time and thinks that CUDA 12.4 is installed. No. It is the newest dictionary that this interpreter has. What is really installed, that is to say who writes the letters, is told to you by <code>nvcc --version</code> further down.</p>
{table(['Field', 'What it tells you'], [
    ['Driver Version', 'the NVIDIA driver installed on the machine'],
    ['CUDA Version (top right of nvidia-smi)', 'the newest CUDA this driver can run. It is not the toolkit you installed'],
    ['release in nvcc --version', 'the toolkit that compiles your code. It must be at most what the driver supports, or covered by minor version compatibility'],
    ['Memory-Usage', 'memory in use and total. A T4 shows about 15 GiB usable'],
    ['GPU-Util', 'how busy the GPU was in the last sample. 0 percent while your program runs means it is waiting on the CPU or on copies'],
    ['Perf (P0 to P12)', 'power state. P0 is full speed, P8 is idle'],
    ['Pwr: Usage / Cap', 'watts now and the limit. A T4 is a 70 W card']])}
<p>Learn to read three of these fields at a glance. &ldquo;Memory-Usage&rdquo; tells you whether your arrays are lying on the card, and whether perhaps a forgotten program from this morning is still sitting on it. &ldquo;GPU-Util&rdquo; is how busy it was. If it says 0 percent there while your program is running, the pupils are sitting in the hall and nobody is bringing any letters. And &ldquo;Perf&rdquo; tells you how awake it is. P8 means that it is dozing. Your first measurement after a break is therefore always too slow, because it has to wake up first.</p>
{steps('Is my setup consistent? A worked reading', [
    'nvidia-smi says Driver 550.54.15 and CUDA Version 12.4.',
    'nvcc --version says release 12.4. The toolkit is not newer than what the driver supports, so it works.',
    'If nvcc said release 13.0, the driver 550 is below 580, the minimum for any 13.x toolkit. Programs would fail with a driver too old error.',
    eq('Fix: update the driver, or install a 12.x toolkit')])}
{code('compat')}
<p>The program does the same check for your two numbers. The limits in it come from NVIDIA&rsquo;s release notes: for every version 12 a driver from 525 on is enough, for every version 13 one from 580 on. With driver 550 and toolkit 13.0 it says &ldquo;too old&rdquo;. Then there are two ways out, a newer interpreter or an older letter writer. The first is usually the better one. On a computer that doesn&rsquo;t belong to you, it is the second.</p>
{note('nvidia-smi -l 1 refreshes every second. Run it in a second terminal while your program runs to see memory and use climb.', 'tip')}
''', kw=['nvidia-smi', 'nvcc --version', 'driver version', 'CUDA Version', 'GPU-Util', 'P-state'])

K.lesson('local', 'Install CUDA on your own computer', f'''
<h3>First the floor, then the cupboard</h3>
<p>If you furnish an empty room, there is an order. First the floor, then the skirting board, then the cupboard. You can put the cupboard in first, of course. Then you will carry it out again.</p>
<p>When you install CUDA on a computer of your own, the order is: first the driver, then the toolkit, then a small test. Not all at once and not the other way round. After every step you check whether it is firm before you put the next on top.</p>
{viz('drvcheck')}
<p>Before you download anything, ask this animation. Put in your driver, the toolkit that you want and your card. It makes three checks one after another and says at which one it fails. Try the old GTX 1080 with CUDA 13. The driver is new enough, and still it doesn&rsquo;t work, since CUDA 13 no longer writes for such old cards. It isn&rsquo;t the interpreter this time. The person who writes the letters no longer speaks the dialect.</p>
<p>At the time of writing there were two families side by side. In December 2026 the newest version was 13.4, and 12.9 was the last of the older ones. The newer one builds for everything from the T4 onwards. Those who have an older card, a GTX 1080 or a V100 for instance, take a 12 and lose nothing for this course.</p>
{table(['Toolkit family', 'Minimum driver (minor version compatibility)', 'Oldest GPU it builds for'], [
    ['CUDA 12.x', '525 or newer', 'Maxwell (compute capability 5.0)'],
    ['CUDA 13.x', '580 or newer', 'Turing (compute capability 7.5)']])}
<p>Now follow the instructions for your system. You need only one of the three boxes.</p>
{setup('Linux (Ubuntu)', [
    ('Driver', 'Install the NVIDIA driver from your distribution (Ubuntu: Software and Updates, Additional Drivers) or from nvidia.com. Reboot, then run <code>nvidia-smi</code>.'),
    ('Toolkit', 'Go to developer.nvidia.com/cuda-downloads, pick Linux, your distribution and "deb (network)". Run the commands it shows. Install the <code>cuda-toolkit</code> package so the driver you already chose is not replaced.'),
    ('PATH', 'Add <code>export PATH=/usr/local/cuda/bin:$PATH</code> to <code>~/.bashrc</code>, open a new terminal, run <code>nvcc --version</code>.'),
    ('Test', 'Build the small deviceQuery below, or clone github.com/NVIDIA/cuda-samples and build its deviceQuery.')])}
{setup('Windows 10 or 11 with WSL2 (Linux inside Windows)', [
    ('Windows driver', 'Install the normal NVIDIA Windows driver. It also serves WSL2. NVIDIA says: do not install any Linux display driver inside WSL.'),
    ('WSL', 'In PowerShell: <code>wsl --install</code>, then open Ubuntu.'),
    ('Toolkit', 'On the downloads page pick Linux, x86_64, WSL-Ubuntu. Install only the <code>cuda-toolkit-X-Y</code> package. The <code>cuda</code> and <code>cuda-drivers</code> packages try to install a Linux driver and break WSL.'),
    ('Test', '<code>nvidia-smi</code> and <code>nvcc --version</code> inside Ubuntu.')])}
<p>With Windows and WSL2 there is a trap that costs people entire evenings. WSL is a Linux inside Windows. It looks like a computer of its own, and so you want to give it a driver of its own. Don&rsquo;t do that. The driver of Windows serves both. If you install a second one inside, the two get in each other&rsquo;s way, and nothing works any more. So install only the package with &ldquo;toolkit&rdquo; in its name there.</p>
{setup('Windows, native', [
    ('Compiler', 'Install Visual Studio (the free Community edition) with "Desktop development with C++". nvcc uses its C++ compiler for host code.'),
    ('Driver', 'Install the NVIDIA driver. Since CUDA 13.0 the toolkit installer no longer bundles the Windows display driver.'),
    ('Toolkit', 'Run the Windows installer from developer.nvidia.com/cuda-downloads.'),
    ('Test', 'Open "x64 Native Tools Command Prompt", run <code>nvcc --version</code> and build deviceQuery.')])}
<h3>The first test</h3>
{cu('device_query.cu', QUERY, {7: 'Returns an error if there is no driver or no GPU. Check it before anything else.', 13: 'Both versions are coded as 1000 × major + 10 × minor, so 12040 means 12.4.', 19: 'cudaDeviceProp has dozens of fields. These are the ones this course uses most.', 21: 'major and minor are the compute capability. They give the sm_XY you pass to nvcc.'},
    out="""Driver supports CUDA 12.4, program built with runtime 12.4
GPU 0: Tesla T4
  compute capability 7.5  (compile with -arch=sm_75)
  SMs 40, warp size 32, max threads per block 1024
  global memory 14.6 GiB, L2 4096 KiB, shared per block 48 KiB""")}
<p>This little program asks the card who it is. Build it, start it and compare with the output below it. Two lines are important. The first contains the two numbers from the last lesson, once for the interpreter and once for the letter writer. The third gives the compute capability, here 7.5. This is the number from which the size of the cloth is made: take away the dot, put <code>sm_</code> in front, and you have what belongs after <code>-arch=</code>.</p>
<p>Get used to asking for the result with every call to CUDA, as line 7 does. A graphics card doesn&rsquo;t complain by itself. If something goes wrong and nobody asks, your program calculates calmly on with numbers that nobody has ever written.</p>
{code('arch')}
<p>The last program in this lesson is a crib. Type in the name of your card, and it says which <code>-arch</code> belongs to it and which of the two toolkit families can still build for it.</p>
''', kw=['install', 'Linux', 'WSL2', 'Windows', 'Visual Studio', 'deviceQuery', 'CUDA 12', 'CUDA 13', 'driver 580'])

K.lesson('tools', 'Profilers, containers and the permission error', f'''
<h3>The sealed meter cupboard</h3>
<p>In the hallway of a block of flats there is a cupboard with the electricity meters. You would like to know why your bill is so high and want to look at the meter while the washing machine is running. The cupboard is sealed. Only the caretaker is allowed in. That isn&rsquo;t meant unkindly. Behind it are also the meters of all the other people, and from those you could see who is at home.</p>
<p>With graphics cards you will meet this cupboard sooner or later. In the toolkit there are two measuring instruments. <code>nsys</code> draws a timeline of everything that happens: when it was copied, when a kernel was running, when nobody was doing anything. <code>ncu</code> looks at one single kernel through a magnifying glass. How to read what they show is the subject of chapter 11.1. Here it is only a matter of getting them to run.</p>
{sh('Profile on the GPU machine, read the report anywhere', """nsys profile -o timeline ./vadd
ncu --set full -o kernel ./vadd
# copy timeline.nsys-rep and kernel.ncu-rep to your laptop and open them in the Nsight GUIs""")}
<p>You measure on the computer that has the card, and you can look at the result on any other. So the machine with the card may be in the cloud and the picture on your laptop.</p>
{sh('Allow every user to read GPU counters (Ubuntu, from NVIDIA\'s ERR_NVGPUCTRPERM page)', """echo 'options nvidia NVreg_RestrictProfilingToAdminUsers=0' | sudo tee /etc/modprobe.d/nvidia-profiling.conf
sudo update-initramfs -u -k all
sudo reboot
# after the reboot this should show RmProfilingAdminOnly: 0
grep RmProfilingAdminOnly /proc/driver/nvidia/params""")}
<p>And here is the seal. On many Linux machines <code>ncu</code> stops with the message <code>ERR_NVGPUCTRPERM</code>. The last four letters stand for &ldquo;permission&rdquo;. The meters inside the card are open only to administrators, because in principle you could use them to spy on what others are calculating on the same card. If the computer is your own, you break the seal with these three lines and a restart. If it isn&rsquo;t, ask the person who looks after it, or use <code>nsys</code>, which doesn&rsquo;t need those meters. On Windows there is a switch for it in the NVIDIA App under Advanced, Developer.</p>
<h3>The packed lunch for a whole project</h3>
<p>One project needs CUDA 12, the next needs CUDA 13. If you install both on the same computer, you will mix them up at some point. For that there are containers. A container is a box in which everything is packed that a program needs: toolkit, libraries, the right versions. You put it down on any computer and it runs. Only one thing can&rsquo;t be packed, and that is the driver. It belongs to the computer in which the card is.</p>
{sh('Docker with the NVIDIA Container Toolkit (Ubuntu)', """sudo apt-get install -y nvidia-container-toolkit
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
sudo docker run --rm --runtime=nvidia --gpus all ubuntu nvidia-smi""", out='The same nvidia-smi table as on the host: the container sees the GPU.')}
<p>If the last line shows the familiar table with your card, the box has found the card. From then on every project can have its own.</p>
{deep('which image', '<p>NVIDIA publishes <code>nvidia/cuda</code> images in three flavours: base (runtime only), runtime (plus libraries) and devel (plus nvcc and headers). Build in a devel image and ship in a runtime image to keep it small. Pick the tag that matches your toolkit and operating system from the image page.</p>')}
''', kw=['Nsight Systems', 'Nsight Compute', 'nsys', 'ncu', 'ERR_NVGPUCTRPERM', 'NVreg_RestrictProfilingToAdminUsers', 'Docker', 'NVIDIA Container Toolkit'])

K.lesson('nogpu', 'Learning with no GPU, and renting a big one', f'''
<h3>Rowing in the living room</h3>
<p>In winter, when the lake is frozen, rowers train on a machine in the living room. There is no water, no wind, nobody gets wet. You can&rsquo;t win a race on it. But the movement is the same, and in spring your hands know what they have to do.</p>
<p>Much of this course can be learned in the living room. Three things help with that.</p>
<p>The first is a simulator. In Python there is an addition called Numba with which you can write kernels. If you set an environment variable before you start, it pretends that there is a card, and lets one worker after another run on the CPU. It is slow. But numbering, shared memory, waiting for one another and printing behave as they do on a real card.</p>
{local('Run a CUDA kernel on the CPU with the Numba simulator', """import os
os.environ["NUMBA_ENABLE_CUDASIM"] = "1"   # must be set before importing numba
from numba import cuda
import numpy as np

@cuda.jit
def add(a, b, c):
    i = cuda.grid(1)
    if i < c.size:
        c[i] = a[i] + b[i]

a = np.arange(8, dtype=np.float32)
b = 2 * a
c = np.zeros_like(a)
add[2, 4](a, b, c)          # 2 blocks of 4 threads, simulated
print(c)                    # [ 0.  3.  6.  9. 12. 15. 18. 21.]""", 'python', 'pip install numba-cuda numpy first. Remove the environment line on a real GPU and the same code runs there.')}
<p>Important here is the order in the first lines. The variable has to be set before <code>numba</code> is loaded. If you write it afterwards, Numba has already looked for a card, hasn&rsquo;t found one and is offended. One more word about the names: the part that used to be inside Numba has moved out into a package of its own, <code>numba-cuda</code>. You install that one, and in your program it still says <code>from numba import cuda</code>.</p>
<p>The second is a page on the internet, Compiler Explorer, at godbolt.org. You paste a kernel in on the left, choose a version of <code>nvcc</code>, and on the right you see the PTX, line by line in matching colours. You can&rsquo;t start anything there. But if you want to know what a certain word in your program really changes, this is the quickest way to an answer.</p>
<p>The third is renting, and you know the bill from chapter 1.4. The best arrangement is: think at home, try it out in Colab, and rent the large card only for the hour in which it has to be measured.</p>
{code('fit')}
<p>Before you start something on a card, work out whether it fits on it. The memory of a card can&rsquo;t be enlarged, and if it is full, it is full. The program multiplies the number of elements by four bytes and by the number of arrays. Three arrays with two hundred million each make 2.24 of 15 gigabytes. That fits. In the last line it calculates with nine tenths, since something is always taken up already.</p>
{steps('A no GPU study plan for one week', [
    'Read a chapter here and step through its animations.',
    'Write the kernel in Python with Numba and run it with NUMBA_ENABLE_CUDASIM=1 to check the indices.',
    'Paste the CUDA C version into Compiler Explorer to see that it compiles and to read the PTX.',
    'Once a week open Colab with a T4 and time the real thing.'])}
{nb('01-first-kernel.ipynb', 'Notebook: your first kernel in Colab', 'Checks the GPU, installs numba-cuda if needed, and runs vector add on the GPU or the simulator.')}
''', kw=['NUMBA_ENABLE_CUDASIM', 'simulator', 'numba-cuda', 'Compiler Explorer', 'godbolt', 'PTX', 'cloud GPU'])

K.lesson('levels', 'From intuition to research', f'''
<h3>What you have set up</h3>
{ladder(
    '<p>A GPU needs a driver to talk to the computer and a compiler to turn your code into its language. Colab lends you one for free, and a simulator lets you practise with none.</p>',
    '<p>Driver at least 525 for CUDA 12.x and 580 for 13.x. nvidia-smi shows the driver and the newest CUDA it can run, nvcc --version shows the toolkit. Build with -arch=sm_XY for your GPU (sm_75 on a T4).</p>',
    '<p>Fat binaries: <code>-gencode arch=compute_75,code=sm_75</code> plus <code>code=compute_90</code> packs SASS for the T4 and PTX that newer GPUs can compile on first run. Containers pin a toolkit per project, and the driver on the host stays the only shared piece.</p>',
    '<p>On clusters a module system (<code>module load cuda/12.9</code>) picks a toolkit, and jobs request GPUs through Slurm. Reproducible results also pin the driver, the library versions and the GPU clocks, because profiler numbers move with each.</p>')}
<h3>A second example: the rain in Ushuaia</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Lautaro lives in Ushuaia, at the very southern end of Argentina, and has been writing down the weather for twenty years. He would like to know whether the rain has changed, and for that he wants to compare his notes with large maps of the air pressure. His niece Abril studies in Córdoba. &ldquo;You need a graphics card for that,&rdquo; she says on the telephone. He has one. It is in the old computer of his son, who used to play games with it, a GTX 1080.</p>
<p>He looks up on the internet how it is done, downloads the newest version, CUDA 13, installs it all afternoon and in the evening types in his first program. The message is long. He understands that a card isn&rsquo;t supported. The card is broken, he writes to Abril.</p>
<p>She asks for two pictures, one of <code>nvidia-smi</code> and one of <code>nvcc --version</code>. On the first there is the driver, 582. New enough. The card is there, 38 degrees, not broken at all. On the second it says 13.0. &ldquo;It isn&rsquo;t the card,&rdquo; she writes, &ldquo;it&rsquo;s the person writing the letters. He no longer knows your dialect. Take 12.9.&rdquo;</p>
<p>The next evening it works. Eight lines say hi, and he sends her a picture of it. With the maps it gets difficult. There is a message that there isn&rsquo;t enough memory. She has him calculate: how many points, how many years, times four. It comes to 21 gigabytes, and the card has 8. He could buy a larger one. She suggests that he takes one year after another and keeps only the results. That takes ten minutes longer, and he has the kettle on anyway.</p>
<p>In August she comes to visit. He shows her the curve. The rain hasn&rsquo;t become more, but it comes on fewer days. She is more interested in something else. On the wall next to the computer hangs a sheet in his handwriting: &ldquo;1. Is the card there? 2. Who is the interpreter? 3. Who writes the letters? 4. Which size?&rdquo; She takes a photo of it. In the autumn it hangs in the computer room at the university in Córdoba, and nobody knows who Lautaro is.</p>
<h3>A wrong belief: I can&rsquo;t learn CUDA until I have bought a card</h3>
<p>This sentence has kept more people away from the subject than any difficulty in it. For the first three months, a borrowed card in the browser is better than one of your own, because everything on it has already been set up. And the difficult part, thinking in thousands of workers, doesn&rsquo;t happen on the card at all. It happens on a sheet of paper. If you have worked with it for a while and are annoyed about the time limit, that is the right moment to buy one.</p>
<h3>What you should take with you</h3>
<p>There are three things between you and the first kernel: the card, the driver as interpreter, and the toolkit as letter writer. The interpreter must not be older than the letter, and the letter writer has to know your card&rsquo;s dialect. <code>nvidia-smi</code> shows the one, <code>nvcc --version</code> the other. Always say which size you want, for the T4 that is <code>-arch=sm_75</code>. Ask for the error with every call. And whoever has no card begins in the community centre or with cardboard.</p>
<p>Something for today: open Colab, choose the T4 and type in <code>!nvidia-smi</code>. Take a picture of the table and write next to each field what it means, without looking it up. Then let the program with the eight greetings run three times and look at whether the order stays the same.</p>
''', kw=['ladder', 'fat binary', '-gencode', 'containers', 'Slurm'])

K.quiz('e', 'Which command shows the driver version and the GPU name?', ['nvcc --version', 'nvidia-smi', 'gcc --version', 'pip list'], 1, 'The system management tool.', 'nvidia-smi.')
K.quiz('e', 'In Colab, where do you choose a GPU?', ['File, Settings', 'Runtime, Change runtime type', 'Tools, GPU', 'It is always on'], 1, 'The runtime decides the machine.', 'Runtime, Change runtime type, T4 GPU.')
K.quiz('e', 'Which -arch flag matches a Colab T4?', ['sm_70', 'sm_75', 'sm_80', 'sm_90'], 1, 'Compute capability 7.5.', 'sm_75.')
K.quiz('e', 'What does %%writefile hello.cu do in a notebook cell?', ['Compiles the file', 'Saves the rest of the cell as hello.cu', 'Runs the file', 'Deletes the file'], 1, 'A cell magic.', 'It writes the cell text to a file.')
K.quiz('m', 'The CUDA Version at the top right of nvidia-smi is', ['The installed toolkit', 'The newest CUDA the driver can run', 'The GPU compute capability', 'The nvcc version'], 1, 'It comes from the driver.', 'It can differ from nvcc --version.')
K.quiz('m', 'Driver 550 and toolkit 13.0. What happens?', ['Works', 'Fails: 13.x needs driver 580 or newer', 'Works only on Windows', 'Works only for sm_75'], 1, 'Minimum for 13.x.', 'Update the driver or use 12.x.')
K.quiz('m', 'In WSL2 you should install', ['A Linux NVIDIA driver inside WSL', 'Only the Windows driver, and the cuda-toolkit package inside WSL', 'No driver at all', 'The cuda-drivers package'], 1, 'NVIDIA\'s WSL guide.', 'The Windows driver serves WSL.')
K.quiz('m', 'NUMBA_ENABLE_CUDASIM=1 makes Numba', ['Use two GPUs', 'Run kernels on the CPU, one thread after another', 'Compile to PTX only', 'Profile kernels'], 1, 'Simulator.', 'Good for checking logic without a GPU.')
K.quiz('h', 'ncu prints ERR_NVGPUCTRPERM. The cause is', ['No GPU', 'Performance counters are limited to admin users', 'Wrong -arch', 'Out of memory'], 1, 'Permissions.', 'Run with sudo or set NVreg_RestrictProfilingToAdminUsers=0.')
K.quiz('h', 'Which GPU can CUDA 13.0 no longer compile for?', ['T4 (7.5)', 'A100 (8.0)', 'V100 (7.0)', 'H100 (9.0)'], 2, 'Volta was dropped.', 'Use CUDA 12.x for Volta, Pascal and Maxwell.')
K.quiz('h', '"no kernel image is available for execution on the device" usually means', ['The kernel has a bug', 'The binary has no SASS or PTX the GPU can use', 'The GPU is busy', 'The driver is too new'], 1, 'Wrong target.', 'Rebuild with the right -arch.')
K.quiz('x', 'Which is true of a Docker container with the NVIDIA Container Toolkit?', ['The container needs its own driver', 'The host driver is shared, the toolkit lives in the image', 'GPUs cannot be used in containers', 'Only CUDA 12 works'], 1, 'Driver on the host.', 'So images can pin different toolkits.')
K.quiz('x', 'cudaRuntimeGetVersion returns 12090. The runtime is', ['1.209', '12.9', '120.9', '12.09'], 1, '1000 × major + 10 × minor.', '12.9.')
K.quiz('x', 'Why add code=compute_90 next to code=sm_75 in -gencode?', ['It makes the T4 faster', 'It packs PTX so newer GPUs can compile the kernel on first run', 'It is required by Colab', 'It turns on tensor cores'], 1, 'PTX is forward compatible.', 'The driver compiles PTX just in time.')

K.calc('e', 'Compute capability 8.6. Which sm number do you pass to nvcc?', '86', 'Drop the dot.',
       ['8.6 → 86.', '-arch=sm_86.', eq('86')], check=86)
K.calc('e', 'cudaDriverGetVersion returns 12040. Major version?', '12', '⌊12040 ÷ 1000⌋.',
       ['12040 ÷ 1000 = 12.04.', 'Take the whole part.', eq('12')], check=12040 // 1000)
K.calc('e', 'The same 12040: minor version?', '4', '(12040 mod 1000) ÷ 10.',
       ['12040 mod 1000 = 40.', '40 ÷ 10 = 4.', eq('CUDA 12.4')], check=(12040 % 1000) // 10)
K.calc('e', 'hello<<<2, 4>>>() prints one line per thread. How many lines?', '8', 'Blocks × threads.',
       ['2 blocks.', '4 threads each.', eq('8')], check=8)
K.calc('m', 'nvidia-smi shows 15360MiB on a T4. In GiB?', '15', '1024 MiB per GiB.',
       ['15360 ÷ 1024.', '= 15.', eq('15 GiB')], check=15360 / 1024)
K.calc('m', 'Three float32 arrays of 200 million elements. GiB needed? (two decimals)', '2.24', 'n × 4 × 3 ÷ 2³⁰.',
       ['200,000,000 × 4 = 800,000,000 bytes per array.', '× 3 = 2,400,000,000 bytes.', eq('÷ 1,073,741,824 = 2.24 GiB')], check=200_000_000 * 4 * 3 / 2**30, tol=0.01)
K.calc('m', 'Your driver is 570. How many versions below the CUDA 13 minimum is it?', '10', '580 − 570.',
       ['13.x needs 580.', '580 − 570.', eq('10, so a 12.x toolkit is the choice until you update')], check=10)
K.calc('m', 'deviceQuery: 40 SMs, max 1024 threads per block. Blocks of 1024 for 1,000,000 threads?', '977', '⌈10⁶ ÷ 1024⌉.',
       ['1,000,000 ÷ 1024 = 976.56.', 'Round up.', eq('977 blocks')], check=-(-1_000_000 // 1024))
K.calc('h', 'A T4 has 40 SMs of 64 FP32 cores. Total FP32 cores?', '2560', '40 × 64.',
       ['40 SMs.', '64 each.', eq('2560')], check=2560)
K.calc('h', 'A program prints the T4 power cap 70 W while nvidia-smi shows 9 W in use. Share of the cap, percent? (one decimal)', '12.9', '9 ÷ 70.',
       ['9 ÷ 70 = 0.1286.', '× 100.', eq('12.9 percent: the GPU is idle (P8)')], check=100 * 9 / 70, tol=0.05)
K.calc('h', 'An L2 of 4194304 bytes. In KiB as deviceQuery prints it?', '4096', '÷ 1024.',
       ['4,194,304 ÷ 1024.', '= 4096.', eq('4096 KiB = 4 MiB')], check=4194304 // 1024)
K.calc('x', 'A fat binary packs SASS for sm_75, sm_80, sm_86 and sm_90 plus one PTX. How many device code images?', '5', '4 SASS + 1 PTX.',
       ['One SASS per -gencode code=sm_XY.', 'Plus code=compute_90.', eq('5')], check=5)
K.calc('x', 'A rented H100 bills by the second. 37 minutes of runtime is what share of an hour, percent? (one decimal)', '61.7', '37 ÷ 60.',
       ['37 ÷ 60 = 0.6167.', '× 100.', eq('61.7 percent of the hourly price')], check=100 * 37 / 60, tol=0.05)

K.assign('arch', 'e', 'The nvcc flag for a compute capability',
         '<p>Write <code>arch_flag(cc)</code> that turns a compute capability string such as <code>"7.5"</code> into the nvcc flag <code>"-arch=sm_75"</code>.</p>',
         '''
def arch_flag(cc):
    # your code here
    pass
''', [("arch_flag('7.5')", '-arch=sm_75'), ("arch_flag('9.0')", '-arch=sm_90'), ("arch_flag('12.0')", '-arch=sm_120'), ("arch_flag('10.0')", '-arch=sm_100')],
         '''
def arch_flag(cc):
    major, minor = cc.split('.')
    return '-arch=sm_' + major + minor
''', 'Split on the dot and join the two parts.', '<p>12.0 becomes sm_120 and 10.0 becomes sm_100, not sm_12 or sm_10.</p>')
K.assign('compat', 'm', 'Can this driver run this toolkit?',
         '<p>Write <code>can_run(driver, toolkit)</code>. driver is a number such as 550.54, toolkit a string such as "13.0". Use minor version compatibility: 12.x needs driver 525 or newer, 13.x needs 580 or newer. Return True or False, and False for any other major version.</p>',
         '''
def can_run(driver, toolkit):
    # your code here
    pass
''', [("can_run(550.54, '13.0')", False), ("can_run(580.65, '13.0')", True), ("can_run(525.6, '12.1')", True), ("can_run(520.0, '12.0')", False), ("can_run(600, '11.8')", False)],
         '''
def can_run(driver, toolkit):
    need = {12: 525, 13: 580}.get(int(toolkit.split('.')[0]))
    return need is not None and driver >= need
''', 'Look up the minimum by the major version.', '<p>Inside one major family a newer minor toolkit runs on the family minimum driver, though some new features may need the newer driver.</p>')
K.assign('version', 'm', 'Decode a CUDA version number',
         '<p>Write <code>decode(v)</code> for the integer that cudaRuntimeGetVersion returns (1000 × major + 10 × minor). Return a string like <code>"12.4"</code>.</p>',
         '''
def decode(v):
    # your code here
    pass
''', [("decode(12040)", '12.4'), ("decode(13000)", '13.0'), ("decode(12090)", '12.9'), ("decode(11080)", '11.8')],
         '''
def decode(v):
    return f"{v // 1000}.{(v % 1000) // 10}"
''', 'Integer division and remainder.', '<p>The last digit is kept for patch numbers and is 0 in these values.</p>')

K.must('The stack', 'GPU, then driver (nvidia-smi), then toolkit (nvcc --version), then your program built for sm_XY.')
K.must('Driver rule', 'CUDA 12.x needs driver 525 or newer, CUDA 13.x needs 580 or newer. CUDA 13 builds for Turing (7.5) and later only.')
K.must('Colab', 'Runtime, Change runtime type, T4. %%writefile file.cu, then !nvcc -arch=sm_75 file.cu -o app and !./app.')
K.must('WSL2', 'Windows driver only, then the cuda-toolkit-X-Y package inside Ubuntu. Never a Linux driver inside WSL.')
K.must('Profiler permission', 'ERR_NVGPUCTRPERM: run ncu with sudo or set options nvidia NVreg_RestrictProfilingToAdminUsers=0 and reboot.')
K.must('No GPU', 'NUMBA_ENABLE_CUDASIM=1 runs Numba kernels on the CPU. godbolt.org shows nvcc PTX in the browser.')

T = K.topic(
    slug='gpu-lab', topic='gpu-lab', step=(2, 'The CUDA programming model', 'gpu-model', 'Write and launch kernels, index threads in 1, 2 and 3 dimensions, and see how warps and SMs run them and how many fit.', 'College'),
    title='Set up your GPU lab', short='GPU lab setup', badge='2.1', minutes=45, added='2026-12-24',
    lead='Get a GPU in Colab in one minute, read nvidia-smi and nvcc --version, install CUDA on Linux, WSL2 or Windows, fix the profiler permission error, use Docker, and learn with no GPU at all.',
    desc='Colab T4 runtime, %%writefile and !nvcc -arch=sm_75, reading nvidia-smi, driver against toolkit versions (CUDA 12.x and 13.x as of December 2026), Linux, WSL2 and Windows installs, deviceQuery, Nsight install, ERR_NVGPUCTRPERM, Docker with the NVIDIA Container Toolkit, the Numba simulator and Compiler Explorer.',
    summary='Colab, nvidia-smi, driver and toolkit compatibility, local installs, profilers, containers and learning without a GPU.',
    keywords=['setup', 'install', 'Colab', 'nvidia-smi', 'nvcc', 'WSL2', 'driver', 'CUDA 13', 'simulator', 'Docker'],
    recap='<p>Start in Colab with a T4, check nvidia-smi and nvcc --version, keep the driver new enough for the toolkit, build with the right -arch, and use the simulator when no GPU is near.</p>')
